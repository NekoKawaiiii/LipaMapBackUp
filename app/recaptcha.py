"""Server-side Google reCAPTCHA v2 verification.

The browser submits a token in the `g-recaptcha-response` form field. This
module exchanges that token with Google's `siteverify` endpoint and returns
a small dataclass describing the outcome.

References:
- https://developers.google.com/recaptcha/docs/verify
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Optional

import requests
from flask import current_app, request

logger = logging.getLogger(__name__)


# Public, user-facing message. The same text is reused in templates so the
# user sees a consistent error.
USER_FACING_ERROR = "Please verify that you are not a robot."


@dataclass(frozen=True)
class RecaptchaResult:
    """Outcome of a reCAPTCHA verification attempt."""

    success: bool
    # Human-readable reason intended for the end user. Empty when success.
    error_message: str = ""
    # Raw error codes returned by Google (e.g. "missing-input-response",
    # "timeout-or-duplicate"). Useful for logs / metrics.
    error_codes: tuple[str, ...] = ()


def _get_token_from_request() -> str:
    """Extract the reCAPTCHA token from the current request.

    Supports both standard form posts (the default with the v2 widget) and
    JSON bodies, in case the frontend evolves into a SPA later.
    """
    if request.is_json:
        data = request.get_json(silent=True) or {}
        return (data.get("g-recaptcha-response") or data.get("recaptcha_token") or "").strip()
    return (request.form.get("g-recaptcha-response") or "").strip()


def verify_recaptcha(token: Optional[str] = None) -> RecaptchaResult:
    """Verify a reCAPTCHA v2 token against Google's siteverify endpoint.

    Behaviour:
    - If `RECAPTCHA_DISABLED` is True (e.g. in tests), short-circuits to
      success without making a network call.
    - If the secret key is missing, refuses to verify (fail-closed) so we
      don't accidentally accept unverified submissions in production.
    - On HTTP/timeout failure we log the issue and fail-closed with a
      friendly message; this is the safe default. (You can swap to
      fail-open by changing the return value below if availability matters
      more than abuse prevention for your use case.)
    """
    cfg = current_app.config

    # 1. Test/dev override -------------------------------------------------
    if cfg.get("RECAPTCHA_DISABLED"):
        logger.debug("reCAPTCHA disabled via config; auto-passing.")
        return RecaptchaResult(success=True)

    secret = cfg.get("RECAPTCHA_SECRET_KEY", "")
    if not secret:
        # Misconfiguration is an operator problem, not a user problem;
        # log loudly so it's caught quickly.
        logger.error("RECAPTCHA_SECRET_KEY is not set; rejecting submission.")
        return RecaptchaResult(
            success=False,
            error_message=USER_FACING_ERROR,
            error_codes=("server-misconfigured",),
        )

    # 2. Pull the token from the request if the caller didn't pass one. ----
    if token is None:
        token = _get_token_from_request()

    if not token:
        # The user didn't tick the checkbox / didn't solve the challenge.
        return RecaptchaResult(
            success=False,
            error_message=USER_FACING_ERROR,
            error_codes=("missing-input-response",),
        )

    # 3. Call Google's siteverify endpoint. -------------------------------
    payload = {
        "secret": secret,
        "response": token,
        # Helps Google score requests by source IP. `request.remote_addr`
        # respects ProxyFix if you've configured it.
        "remoteip": request.remote_addr or "",
    }
    try:
        resp = requests.post(
            cfg["RECAPTCHA_VERIFY_URL"],
            data=payload,
            timeout=cfg.get("RECAPTCHA_TIMEOUT_SECONDS", 5),
        )
        resp.raise_for_status()
        data = resp.json()
    except requests.Timeout:
        # Fallback path: Google didn't answer in time. Fail-closed by
        # default to avoid letting bots through during an outage.
        logger.warning("reCAPTCHA verification timed out.")
        return RecaptchaResult(
            success=False,
            error_message=(
                "Could not reach the verification service. "
                "Please try again in a moment."
            ),
            error_codes=("verify-timeout",),
        )
    except (requests.RequestException, ValueError) as exc:
        # Network error or invalid JSON.
        logger.warning("reCAPTCHA verification failed: %s", exc)
        return RecaptchaResult(
            success=False,
            error_message=(
                "Could not reach the verification service. "
                "Please try again in a moment."
            ),
            error_codes=("verify-unavailable",),
        )

    # 4. Interpret Google's response. -------------------------------------
    if data.get("success") is True:
        return RecaptchaResult(success=True)

    error_codes = tuple(data.get("error-codes", []) or ())
    logger.info("reCAPTCHA rejected submission: %s", error_codes)
    return RecaptchaResult(
        success=False,
        error_message=USER_FACING_ERROR,
        error_codes=error_codes,
    )

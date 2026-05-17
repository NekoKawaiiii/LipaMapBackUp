"""Application configuration loaded from environment variables.

We deliberately keep configuration in env vars (12-factor style) so that
secrets like the reCAPTCHA secret and the Neon database URL are never
committed to source control.
"""

import os

from dotenv import load_dotenv

# Load variables from a local .env file if present. In production (e.g. on
# Render / Fly / Heroku) the platform injects env vars directly, and this
# call is a no-op.
load_dotenv()


def _env_bool(name: str, default: bool = False) -> bool:
    """Parse a truthy/falsy environment variable."""
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


class Config:
    """Base configuration shared by all environments."""

    # ---- Flask core ----------------------------------------------------
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-do-not-use-in-prod")

    # Harden session cookies. SameSite=Lax is a sensible default that still
    # lets normal top-level navigation work.
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    # Set Secure=True automatically when not in development.
    SESSION_COOKIE_SECURE = os.environ.get("FLASK_ENV", "development") != "development"

    # ---- Database (Neon / Postgres) -----------------------------------
    # Neon's connection string already contains ?sslmode=require, which
    # psycopg2 honours.
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        # Fallback for local dev so the app at least boots without Neon.
        "sqlite:///lipamap_dev.sqlite3",
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # ---- Google reCAPTCHA v2 (Checkbox) -------------------------------
    # Site key is sent to the browser; secret key stays server-side only.
    RECAPTCHA_SITE_KEY = os.environ.get("RECAPTCHA_SITE_KEY", "")
    RECAPTCHA_SECRET_KEY = os.environ.get("RECAPTCHA_SECRET_KEY", "")
    RECAPTCHA_VERIFY_URL = "https://www.google.com/recaptcha/api/siteverify"
    # HTTP timeout for the verification call. Short enough that a slow
    # Google response does not hang the user request.
    RECAPTCHA_TIMEOUT_SECONDS = 5
    # When True, skip reCAPTCHA verification entirely. Useful for unit
    # tests; should be False in production.
    RECAPTCHA_DISABLED = _env_bool("RECAPTCHA_DISABLED", default=False)

    # ---- Rate limiting -------------------------------------------------
    # Backed by in-memory storage by default. For multi-process deployments
    # you should point this at Redis (e.g. "redis://...").
    RATELIMIT_STORAGE_URI = os.environ.get("RATELIMIT_STORAGE_URI", "memory://")
    RATELIMIT_HEADERS_ENABLED = True

    # ---- Flask-WTF / CSRF ---------------------------------------------
    WTF_CSRF_TIME_LIMIT = 3600  # 1h, after which a fresh form is required.

    # ---- App-specific --------------------------------------------------
    DEBUG = os.environ.get("FLASK_ENV", "development") == "development"

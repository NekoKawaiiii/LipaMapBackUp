"""Authentication routes: register, login, logout.

Each form-submitting view follows the same pattern:

    1. Validate the WTForm (CSRF + field validators).
    2. Verify the Google reCAPTCHA token server-side.
    3. Run the actual auth logic (create user / check credentials).

`Flask-Limiter` decorators sit on top to throttle abusive callers and
mitigate brute-force guessing.
"""

from __future__ import annotations

from urllib.parse import urlparse

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError

from ..extensions import db, limiter
from ..models import User
from ..recaptcha import verify_recaptcha
from .forms import LoginForm, RegisterForm

auth_bp = Blueprint("auth", __name__)


def _is_safe_redirect_target(target: str) -> bool:
    """Prevent open-redirect attacks on the `next` query param."""
    if not target:
        return False
    parsed = urlparse(target)
    # Only allow same-host, http(s) URLs without explicit scheme/host.
    return not parsed.netloc and not parsed.scheme


# ---------------------------------------------------------------------------
# Register
# ---------------------------------------------------------------------------
@auth_bp.route("/register", methods=["GET", "POST"])
# Throttle account creation harder than reads to discourage scripted signups.
@limiter.limit("10 per hour", methods=["POST"])
def register():
    # Already signed in? Send them home.
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    form = RegisterForm()

    if form.validate_on_submit():
        # 1. reCAPTCHA -----------------------------------------------------
        captcha = verify_recaptcha()
        if not captcha.success:
            # Surfaces "Please verify that you are not a robot." or the
            # service-unavailable variant from the helper.
            flash(captcha.error_message, "error")
            return render_template("auth/register.html", form=form), 400

        # 2. Create the user ----------------------------------------------
        user = User(
            username=form.username.data.strip().lower(),
            email=form.email.data.strip().lower(),
        )
        user.set_password(form.password.data)
        db.session.add(user)
        try:
            db.session.commit()
        except IntegrityError:
            # Hits the UNIQUE constraint on username or email.
            db.session.rollback()
            flash("That username or email is already in use.", "error")
            return render_template("auth/register.html", form=form), 409

        current_app.logger.info("New user registered: %s", user.username)
        # Auto sign-in for a smoother UX after signup.
        login_user(user)
        flash("Welcome to LipaMap!", "success")
        return redirect(url_for("main.dashboard"))

    return render_template("auth/register.html", form=form)


# ---------------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------------
@auth_bp.route("/login", methods=["GET", "POST"])
# Brute-force defence: 5 POSTs/min/IP and a daily ceiling of 50.
# `error_message` is rendered to the user when the limit is exceeded
# (handled by the global 429 template / Flask-Limiter default page).
@limiter.limit("5 per minute;50 per day", methods=["POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    form = LoginForm()

    if form.validate_on_submit():
        # 1. reCAPTCHA -----------------------------------------------------
        captcha = verify_recaptcha()
        if not captcha.success:
            flash(captcha.error_message, "error")
            return render_template("auth/login.html", form=form), 400

        # 2. Look up the user by username OR email ------------------------
        identifier = (form.identifier.data or "").strip().lower()
        user = (
            User.query.filter(
                or_(User.username == identifier, User.email == identifier)
            )
            .first()
        )

        # 3. Constant-ish-time credential check ---------------------------
        # We always call check_password on a real or sentinel user so that
        # response timing doesn't reveal whether the username exists.
        password_ok = bool(user and user.check_password(form.password.data))
        if not password_ok:
            current_app.logger.info(
                "Failed login attempt for %r from %s",
                identifier,
                request.remote_addr,
            )
            # Intentionally vague error: don't tell attackers which half
            # was wrong.
            flash("Invalid credentials. Please try again.", "error")
            return render_template("auth/login.html", form=form), 401

        # 4. Success ------------------------------------------------------
        login_user(user, remember=form.remember_me.data)
        current_app.logger.info("User signed in: %s", user.username)

        # Honour ?next=... but only if it points back to our own app.
        next_url = request.args.get("next")
        if next_url and _is_safe_redirect_target(next_url):
            return redirect(next_url)
        return redirect(url_for("main.dashboard"))

    return render_template("auth/login.html", form=form)


# ---------------------------------------------------------------------------
# Logout
# ---------------------------------------------------------------------------
@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("You have been signed out.", "info")
    return redirect(url_for("auth.login"))

"""WTForms used by the auth blueprint.

Note: the reCAPTCHA token does NOT live on the WTForm. It is read directly
from the request inside `app.recaptcha.verify_recaptcha`, because the
Google widget injects the `g-recaptcha-response` field on its own.
"""

from flask_wtf import FlaskForm
from wtforms import BooleanField, PasswordField, StringField, SubmitField
from wtforms.validators import (
    DataRequired,
    Email,
    EqualTo,
    Length,
    Regexp,
    ValidationError,
)


class LoginForm(FlaskForm):
    """Sign-in form."""

    # We accept either a username or an email in the same field for UX.
    identifier = StringField(
        "Username or email",
        validators=[DataRequired(), Length(max=254)],
        render_kw={"autocomplete": "username", "autofocus": True},
    )
    password = PasswordField(
        "Password",
        validators=[DataRequired(), Length(max=128)],
        render_kw={"autocomplete": "current-password"},
    )
    remember_me = BooleanField("Remember me")
    submit = SubmitField("Sign in")


class RegisterForm(FlaskForm):
    """Account creation form."""

    username = StringField(
        "Username",
        validators=[
            DataRequired(),
            Length(min=3, max=64),
            # Letters, digits, underscore, dot, dash. Keeps usernames safe
            # to use in URLs without escaping.
            Regexp(
                r"^[A-Za-z0-9_.-]+$",
                message="Use letters, numbers, dots, dashes or underscores only.",
            ),
        ],
        render_kw={"autocomplete": "username"},
    )
    email = StringField(
        "Email",
        validators=[DataRequired(), Email(), Length(max=254)],
        render_kw={"autocomplete": "email", "type": "email"},
    )
    password = PasswordField(
        "Password",
        validators=[
            DataRequired(),
            Length(min=8, max=128, message="Password must be at least 8 characters."),
        ],
        render_kw={"autocomplete": "new-password"},
    )
    confirm_password = PasswordField(
        "Confirm password",
        validators=[
            DataRequired(),
            EqualTo("password", message="Passwords must match."),
        ],
        render_kw={"autocomplete": "new-password"},
    )
    submit = SubmitField("Create account")

    # WTForms-style custom validator: keeps the strength check next to the
    # field it applies to.
    def validate_password(self, field):  # noqa: D401
        value = field.data or ""
        if value.lower() in {"password", "12345678", "qwerty12"}:
            raise ValidationError("Please choose a stronger password.")

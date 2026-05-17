"""Flask extension singletons.

We instantiate extensions here (without an app) so that other modules can
import them without creating circular imports. They are bound to the actual
Flask application inside `create_app`.
"""

from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect

# SQLAlchemy ORM, used for the User model.
db = SQLAlchemy()

# Manages the logged-in session for each user.
login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message = "Please sign in to continue."
login_manager.login_message_category = "info"

# CSRF protection for every POST form (registration, login, logout).
csrf = CSRFProtect()

# Rate limiter. We key by the client's IP so that one abusive IP cannot
# exhaust login attempts for everyone. Defaults are intentionally generous;
# the strict limits are applied per-route via decorators.
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["200 per hour"],
)

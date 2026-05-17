"""Flask application factory.

Using a factory keeps the app composable and testable: tests can build a
fresh app with a custom config without touching globals.
"""

import logging

from flask import Flask

from .config import Config
from .extensions import csrf, db, limiter, login_manager


def create_app(config_class: type = Config) -> Flask:
    """Create and configure a Flask application instance."""
    app = Flask(__name__, instance_relative_config=False)
    app.config.from_object(config_class)

    # ---- Wire extensions ----------------------------------------------
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)

    # ---- Logging ------------------------------------------------------
    # Surface auth-related events (failed reCAPTCHA, brute-force lockouts)
    # at INFO level so ops can monitor abuse.
    if not app.debug:
        logging.basicConfig(level=logging.INFO)

    # ---- Register blueprints ------------------------------------------
    # Imported here (inside the factory) to avoid circular imports.
    from .auth.routes import auth_bp
    from .main.routes import main_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)

    # ---- User loader for Flask-Login ----------------------------------
    # Imported lazily so models see the initialised `db`.
    from .models import User

    @login_manager.user_loader
    def load_user(user_id: str):  # noqa: D401 - Flask-Login signature
        """Return the User row for the given session id, or None."""
        try:
            return db.session.get(User, int(user_id))
        except (TypeError, ValueError):
            return None

    # ---- Create tables on first boot ----------------------------------
    # In a real deployment you'd use Alembic migrations instead.
    with app.app_context():
        db.create_all()

    # Expose the reCAPTCHA site key + a helper flag to all templates so we
    # don't have to pass them manually from every view.
    @app.context_processor
    def inject_recaptcha_context():
        return {
            "recaptcha_site_key": app.config.get("RECAPTCHA_SITE_KEY", ""),
            "recaptcha_disabled": app.config.get("RECAPTCHA_DISABLED", False),
        }

    return app

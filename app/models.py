"""Database models.

Only the User model is needed for the authentication flow. Extend this
module as the rest of the LipaMap backend grows (e.g. Map, Marker, etc.).
"""

from datetime import datetime

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db


class User(UserMixin, db.Model):
    """Application user.

    Inheriting `UserMixin` gives us the four properties Flask-Login expects
    (`is_authenticated`, `is_active`, `is_anonymous`, `get_id`) for free.
    """

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    # Usernames are stored case-insensitively (we lowercase on write).
    username = db.Column(db.String(64), unique=True, nullable=False, index=True)
    email = db.Column(db.String(254), unique=True, nullable=False, index=True)
    # PBKDF2-SHA256 hash from werkzeug; never store plaintext passwords.
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    # ---- Password helpers ---------------------------------------------
    def set_password(self, raw_password: str) -> None:
        """Hash and store the password using a salted PBKDF2 scheme."""
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        """Constant-time check against the stored hash."""
        if not self.password_hash:
            return False
        return check_password_hash(self.password_hash, raw_password)

    def __repr__(self) -> str:  # pragma: no cover - debug helper
        return f"<User {self.username}>"

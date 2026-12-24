"""Administrator model — authentication principal."""
from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db, login_manager


class Administrator(UserMixin, db.Model):
    __tablename__ = "administrators"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(100), nullable=False)
    is_active_flag = db.Column(
        "is_active", db.Boolean, nullable=False, default=True
    )
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    last_login = db.Column(db.DateTime(timezone=True), nullable=True)

    def set_password(self, password: str) -> None:
        """Hash and store the password (PBKDF2-SHA256)."""
        self.password_hash = generate_password_hash(password, method="pbkdf2:sha256")

    def check_password(self, password: str) -> bool:
        """Verify a plaintext password against the stored hash."""
        return check_password_hash(self.password_hash, password)

    @property
    def is_active(self) -> bool:
        """Flask-Login uses this to block inactive accounts."""
        return bool(self.is_active_flag)

    def __repr__(self) -> str:
        return f"<Administrator {self.username}>"


@login_manager.user_loader
def load_user(user_id: str):
    """Flask-Login callback to reload the user from the session."""
    return db.session.get(Administrator, int(user_id))
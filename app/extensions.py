"""Flask extension instances (initialised in app factory)."""
from flask import redirect, request, url_for
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect

db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()
csrf = CSRFProtect()

login_manager.login_view = "auth.login"
login_manager.login_message = "Please log in to access this page."
login_manager.login_message_category = "warning"


@login_manager.unauthorized_handler
def unauthorized():
    """Redirect unauthenticated users, preserving only safe relative `next`."""
    if request.method in ("GET", "HEAD"):
        next_url = request.full_path if request.query_string else request.path
    else:
        # For POSTs, do not preserve a body-carrying URL as `next`
        next_url = None

    if next_url and next_url.startswith("/") and not next_url.startswith("//"):
        return redirect(url_for("auth.login", next=next_url))
    return redirect(url_for("auth.login"))

"""Application factory."""
import os

from flask import Flask, render_template, request

from app.config import config_map
from app.extensions import csrf, db, login_manager, migrate


def _validate_production_config(app: Flask) -> None:
    """Require a deploy-time database and strong secret in production."""
    database_url = app.config.get("SQLALCHEMY_DATABASE_URI")
    if not database_url:
        raise RuntimeError("DATABASE_URL must be set in production")

    secret_key = os.environ.get("SECRET_KEY", "")
    if secret_key in ("dev-insecure-key-change-me", ""):
        raise RuntimeError(
            "SECRET_KEY must be set to a strong random value in production"
        )
    if len(secret_key) < 32:
        raise RuntimeError("SECRET_KEY must be at least 32 characters in production")
    app.config["SECRET_KEY"] = secret_key


def create_app(config_name: str | None = None) -> Flask:
    """Create and configure the Flask application."""
    if config_name is None:
        config_name = os.environ.get("FLASK_ENV", "development")

    app = Flask(__name__)
    if config_name not in config_map:
        raise RuntimeError(
            "Unknown Flask environment {!r}. "
            "Use one of: development, production, testing".format(config_name)
        )
    app.config.from_object(config_map[config_name])
    if config_name == "production":
        _validate_production_config(app)

    # ── Optional ProxyFix (behind Nginx) ─────────────────────────
    proxy_count = app.config.get("PROXY_COUNT", 0)
    if proxy_count:
        from werkzeug.middleware.proxy_fix import ProxyFix

        app.wsgi_app = ProxyFix(
            app.wsgi_app, x_for=proxy_count, x_proto=proxy_count, x_host=proxy_count
        )

    # ── Extensions ───────────────────────────────────────────────
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)

    # Import models so Alembic/ORM sees them
    from app.models import (  # noqa: F401
        administrator,
        course,
        enrollment,
        student,
    )

    # ── Blueprints ───────────────────────────────────────────────
    _register_blueprints(app)

    # ── Security headers ─────────────────────────────────────────
    _register_security_headers(app)

    # ── Error handlers ───────────────────────────────────────────
    _register_error_handlers(app)

    # ── CLI commands ─────────────────────────────────────────────
    _register_cli(app)

    return app


def _register_blueprints(app: Flask) -> None:
    """Register all blueprints. Fails loudly if any is missing."""
    from app.blueprints.auth import auth_bp
    from app.blueprints.courses import courses_bp
    from app.blueprints.dashboard import dashboard_bp
    from app.blueprints.students import students_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(students_bp, url_prefix="/students")
    app.register_blueprint(courses_bp, url_prefix="/courses")


def _register_security_headers(app: Flask) -> None:
    """Attach baseline security headers to every response."""

    @app.after_request
    def set_security_headers(response):
        # Block MIME sniffing
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        # Disallow framing entirely (clickjacking)
        response.headers.setdefault("X-Frame-Options", "DENY")
        # Limit referrer leakage
        response.headers.setdefault(
            "Referrer-Policy", "strict-origin-when-cross-origin"
        )
        # Disable unnecessary browser features
        response.headers.setdefault(
            "Permissions-Policy",
            "geolocation=(), microphone=(), camera=(), payment=()",
        )
        # Conservative CSP that allows the CDN assets we actually use
        # Note: 'unsafe-inline' for styles is required by some Bootstrap utilities;
        # scripts are constrained to self + jsDelivr. Adjust if you self-host.
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; "
            "img-src 'self' data:; "
            "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
            "font-src 'self' https://cdn.jsdelivr.net; "
            "script-src 'self' https://cdn.jsdelivr.net; "
            "frame-ancestors 'none'; "
            "base-uri 'self'; "
            "form-action 'self'",
        )
        # Only emit HSTS if the request came in over HTTPS.
        if request.is_secure:
            response.headers.setdefault(
                "Strict-Transport-Security",
                "max-age=31536000; includeSubDomains",
            )
        return response


def _register_error_handlers(app: Flask) -> None:
    """Render friendly error pages and roll back the session on 500s."""

    @app.errorhandler(400)
    def bad_request(error):
        return render_template("errors/400.html", error=error), 400

    @app.errorhandler(403)
    def forbidden(error):
        return render_template("errors/403.html", error=error), 403

    @app.errorhandler(404)
    def not_found(error):
        return render_template("errors/404.html", error=error), 404

    @app.errorhandler(500)
    def server_error(error):
        try:
            db.session.rollback()
        except Exception:  # pragma: no cover — never fail inside an error handler
            pass
        return render_template("errors/500.html", error=error), 500


def _register_cli(app: Flask) -> None:
    """Register custom CLI commands."""

    @app.cli.command("create-admin")
    def create_admin_command():
        """Interactive creation of an administrator account."""
        import click

        from app.models.administrator import Administrator

        username = click.prompt("Username")
        email = click.prompt("Email")
        full_name = click.prompt("Full name")
        password = click.prompt(
            "Password", hide_input=True, confirmation_prompt=True
        )

        if Administrator.query.filter(
            (Administrator.username == username) | (Administrator.email == email)
        ).first():
            click.echo("Error: username or email already exists.")
            return

        admin = Administrator(
            username=username, email=email, full_name=full_name
        )
        admin.set_password(password)
        db.session.add(admin)
        db.session.commit()
        click.echo(f"Administrator '{username}' created successfully.")

    @app.cli.command("init-db")
    def init_db_command():
        """Create all tables (dev convenience; use migrations in prod)."""
        import click

        db.create_all()
        click.echo("Database tables created.")

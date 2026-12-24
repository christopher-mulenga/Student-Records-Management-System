"""Authentication routes: register, login, logout."""
from datetime import datetime, timezone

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

from app.blueprints.auth.forms import LoginForm, RegisterForm
from app.extensions import db
from app.models.administrator import Administrator

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Register a new administrator (requires ADMIN_REGISTRATION_KEY)."""
    if request.method == "GET" and current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    form = RegisterForm()
    if form.is_submitted():
        expected_key = current_app.config.get("ADMIN_REGISTRATION_KEY", "")
        if not expected_key:
            flash(
                "Registration is disabled: ADMIN_REGISTRATION_KEY is not configured.",
                "danger",
            )
            return render_template("auth/register.html", form=form)

        if form.registration_key.data != expected_key:
            flash("Invalid registration key.", "danger")
            return render_template("auth/register.html", form=form)

    if form.validate_on_submit():
        admin = Administrator(
            username=form.username.data.strip(),
            email=form.email.data.strip().lower(),
            full_name=form.full_name.data.strip(),
        )
        admin.set_password(form.password.data)
        db.session.add(admin)
        db.session.commit()

        flash("Account created successfully. Please sign in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html", form=form)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Authenticate an administrator and start a session."""
    if request.method == "GET" and current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    form = LoginForm()
    if form.validate_on_submit():
        identifier = form.username.data.strip()
        admin = Administrator.query.filter(
            (db.func.lower(Administrator.username) == identifier.lower())
            | (db.func.lower(Administrator.email) == identifier.lower())
        ).first()

        if admin is None or not admin.check_password(form.password.data):
            flash("Invalid username or password.", "danger")
            return render_template("auth/login.html", form=form)

        if not admin.is_active:
            flash(
                "This account is disabled. Contact the system administrator.",
                "warning",
            )
            return render_template("auth/login.html", form=form)

        admin.last_login = datetime.now(timezone.utc)
        db.session.commit()

        login_user(admin, remember=form.remember_me.data)

        # Safe redirect: only allow same-origin relative "next" URLs
        next_url = request.args.get("next")
        if next_url and next_url.startswith("/") and not next_url.startswith("//"):
            return redirect(next_url)
        return redirect(url_for("dashboard.index"))

    return render_template("auth/login.html", form=form)


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    """End the session. POST-only to prevent CSRF-style logout via link prefetch."""
    logout_user()
    flash("You have been signed out.", "info")
    return redirect(url_for("auth.login"))

"""WTForms for authentication."""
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

from app.extensions import db
from app.models.administrator import Administrator


class RegisterForm(FlaskForm):
    """Administrator registration form."""

    full_name = StringField(
        "Full name",
        validators=[
            DataRequired(message="Full name is required."),
            Length(min=2, max=100, message="Full name must be 2–100 characters."),
        ],
    )
    username = StringField(
        "Username",
        validators=[
            DataRequired(message="Username is required."),
            Length(min=3, max=50, message="Username must be 3–50 characters."),
            Regexp(
                r"^[A-Za-z0-9_.-]+$",
                message="Username may contain letters, digits, '_', '.', '-' only.",
            ),
        ],
    )
    email = StringField(
        "Email",
        validators=[
            DataRequired(message="Email is required."),
            Email(message="Enter a valid email address."),
            Length(max=120),
        ],
    )
    password = PasswordField(
        "Password",
        validators=[
            DataRequired(message="Password is required."),
            Length(min=8, max=128, message="Password must be at least 8 characters."),
        ],
    )
    confirm_password = PasswordField(
        "Confirm password",
        validators=[
            DataRequired(message="Please confirm your password."),
            EqualTo("password", message="Passwords must match."),
        ],
    )
    registration_key = PasswordField(
        "Registration key",
        validators=[
            DataRequired(message="Registration key is required."),
        ],
        description="Provided by the system administrator.",
    )
    submit = SubmitField("Create account")

    def validate_username(self, field):
        existing = Administrator.query.filter(
            db.func.lower(Administrator.username) == field.data.lower()
        ).first()
        if existing:
            raise ValidationError("That username is already taken.")

    def validate_email(self, field):
        existing = Administrator.query.filter(
            db.func.lower(Administrator.email) == field.data.lower()
        ).first()
        if existing:
            raise ValidationError("That email is already registered.")

    def validate_password(self, field):
        # Basic strength check beyond length
        pwd = field.data or ""
        if not any(c.isupper() for c in pwd):
            raise ValidationError(
                "Password must contain at least one uppercase letter."
            )
        if not any(c.isdigit() for c in pwd):
            raise ValidationError("Password must contain at least one digit.")


class LoginForm(FlaskForm):
    """Administrator login form."""

    username = StringField(
        "Username or email",
        validators=[DataRequired(message="Username or email is required.")],
    )
    password = PasswordField(
        "Password",
        validators=[DataRequired(message="Password is required.")],
    )
    remember_me = BooleanField("Remember me")
    submit = SubmitField("Sign in")

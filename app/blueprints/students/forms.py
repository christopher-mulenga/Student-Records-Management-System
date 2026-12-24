"""WTForms for student create/edit."""
from datetime import date

from flask_wtf import FlaskForm
from wtforms import (
    DateField,
    SelectField,
    StringField,
    SubmitField,
    TextAreaField,
)
from wtforms.validators import (
    DataRequired,
    Email,
    Length,
    Optional,
    Regexp,
    ValidationError,
)

from app.extensions import db
from app.models.student import Student
from app.services.student_service import GENDERS, STATUSES


class StudentForm(FlaskForm):
    """Create/edit form. Set `student` on the instance to exclude self from uniqueness checks."""

    registration_number = StringField(
        "Registration number",
        validators=[
            DataRequired(message="Registration number is required."),
            Length(
                min=4,
                max=20,
                message="Registration number must be 4–20 characters.",
            ),
            Regexp(
                r"^[A-Za-z0-9\-]+$",
                message="Registration number may contain letters, digits and '-' only.",
            ),
        ],
    )
    first_name = StringField(
        "First name",
        validators=[
            DataRequired(message="First name is required."),
            Length(min=1, max=60),
        ],
    )
    last_name = StringField(
        "Last name",
        validators=[
            DataRequired(message="Last name is required."),
            Length(min=1, max=60),
        ],
    )
    gender = SelectField(
        "Gender",
        choices=[(g, g) for g in GENDERS],
        validators=[DataRequired(message="Select a gender.")],
    )
    date_of_birth = DateField(
        "Date of birth",
        validators=[DataRequired(message="Date of birth is required.")],
        format="%Y-%m-%d",
    )
    email = StringField(
        "Email",
        validators=[
            Optional(),
            Email(message="Enter a valid email address."),
            Length(max=120),
        ],
    )
    phone = StringField(
        "Phone",
        validators=[
            Optional(),
            Length(max=20),
            Regexp(
                r"^[0-9+\-()\s]*$",
                message="Phone may contain digits, spaces, '+', '-', '(', ')' only.",
            ),
        ],
    )
    address = TextAreaField(
        "Address",
        validators=[Optional(), Length(max=500)],
    )
    city = StringField("City", validators=[Optional(), Length(max=60)])
    country = StringField("Country", validators=[Optional(), Length(max=60)])
    registration_date = DateField(
        "Registration date",
        validators=[DataRequired(message="Registration date is required.")],
        format="%Y-%m-%d",
        default=date.today,
    )
    status = SelectField(
        "Status",
        choices=[(s, s) for s in STATUSES],
        validators=[DataRequired(message="Select a status.")],
    )
    submit = SubmitField("Save student")

    # ── Custom validators ───────────────────────────────────────
    def __init__(self, *args, student: Student | None = None, **kwargs):
        super().__init__(*args, **kwargs)
        self._student = student  # None when creating, existing object when editing

    def validate_registration_number(self, field):
        value = (field.data or "").strip()
        q = Student.query.filter(
            db.func.lower(Student.registration_number) == value.lower()
        )
        if self._student is not None:
            q = q.filter(Student.id != self._student.id)
        if q.first():
            raise ValidationError("That registration number is already in use.")

    def validate_email(self, field):
        value = (field.data or "").strip().lower()
        if not value:
            return
        q = Student.query.filter(db.func.lower(Student.email) == value)
        if self._student is not None:
            q = q.filter(Student.id != self._student.id)
        if q.first():
            raise ValidationError(
                "That email is already registered to another student."
            )

    def validate_date_of_birth(self, field):
        if field.data and field.data >= date.today():
            raise ValidationError("Date of birth must be in the past.")

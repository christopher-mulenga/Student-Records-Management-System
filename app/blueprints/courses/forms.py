"""WTForms for course CRUD and enrollment."""
from flask_wtf import FlaskForm
from wtforms import (
    IntegerField,
    SelectField,
    StringField,
    SubmitField,
    TextAreaField,
)
from wtforms.validators import DataRequired, Length, Optional, Regexp, ValidationError

from app.extensions import db
from app.models.course import Course
from app.services.course_service import GRADES


class CourseForm(FlaskForm):
    course_code = StringField(
        "Course code",
        validators=[
            DataRequired(message="Course code is required."),
            Length(min=2, max=15),
            Regexp(
                r"^[A-Za-z0-9\-]+$",
                message="Course code may contain letters, digits and '-' only.",
            ),
        ],
    )
    course_name = StringField(
        "Course name",
        validators=[
            DataRequired(message="Course name is required."),
            Length(max=120),
        ],
    )
    description = TextAreaField(
        "Description", validators=[Optional(), Length(max=1000)]
    )
    credits = IntegerField(
        "Credits",
        validators=[],
        default=3,
    )
    department = StringField(
        "Department", validators=[Optional(), Length(max=80)]
    )
    submit = SubmitField("Save course")

    def __init__(self, *args, course: Course | None = None, **kwargs):
        super().__init__(*args, **kwargs)
        self._course = course

    def validate_course_code(self, field):
        value = (field.data or "").strip().upper()
        q = Course.query.filter(db.func.upper(Course.course_code) == value)
        if self._course is not None:
            q = q.filter(Course.id != self._course.id)
        if q.first():
            raise ValidationError("That course code is already in use.")

    def validate_credits(self, field):
        if field.data is None:
            raise ValidationError("Credits are required.")
        if not 1 <= field.data <= 12:
            raise ValidationError("Credits must be between 1 and 12.")


class EnrollForm(FlaskForm):
    """Course picker for the student detail page."""

    course_id = SelectField(
        "Course",
        coerce=int,
        validators=[DataRequired(message="Choose a course.")],
    )
    submit = SubmitField("Enroll")

    def __init__(self, *args, courses=None, **kwargs):
        super().__init__(*args, **kwargs)
        courses = courses or []
        self.course_id.choices = [
            (c.id, f"{c.course_code} — {c.course_name}") for c in courses
        ]


class GradeForm(FlaskForm):
    grade = SelectField(
        "Grade",
        choices=[("", "—")] + [(g, g) for g in GRADES],
        validators=[Optional()],
    )
    submit = SubmitField("Update")

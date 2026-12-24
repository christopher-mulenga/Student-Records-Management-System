"""Student business logic: queries, search, pagination, CRUD."""
from __future__ import annotations

from datetime import date

from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models.student import Student

GENDERS = ("Male", "Female", "Other")
STATUSES = ("Active", "Inactive", "Graduated", "Suspended")


def _validate_dob(dob: date) -> None:
    if dob is None:
        raise ValueError("Date of birth is required.")
    if dob >= date.today():
        raise ValueError("Date of birth must be in the past.")


def generate_registration_number() -> str:
    """Return the next sequential registration number: STU-YYYY-####.

    Sequence resets each calendar year. Uses MAX suffix within the year's prefix
    to keep numbers monotonic.
    """
    year = date.today().year
    prefix = f"STU-{year}-"

    last = (
        db.session.query(Student.registration_number)
        .filter(Student.registration_number.like(f"{prefix}%"))
        .order_by(Student.registration_number.desc())
        .first()
    )

    if last and last[0]:
        try:
            suffix = int(last[0].rsplit("-", 1)[-1])
        except (ValueError, IndexError):
            suffix = 0
    else:
        suffix = 0

    return f"{prefix}{suffix + 1:04d}"


def list_students(
    *,
    search: str | None = None,
    gender: str | None = None,
    status: str | None = None,
    page: int = 1,
    per_page: int = 10,
):
    """Return a SQLAlchemy Pagination object for the filtered student list."""
    query = Student.query

    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Student.registration_number.ilike(term),
                Student.first_name.ilike(term),
                Student.last_name.ilike(term),
                Student.email.ilike(term),
            )
        )

    if gender in GENDERS:
        query = query.filter(Student.gender == gender)

    if status in STATUSES:
        query = query.filter(Student.status == status)

    query = query.order_by(Student.registration_number.asc())

    # Clamp page to valid range
    page = max(1, int(page or 1))
    per_page = max(1, min(int(per_page or 10), 100))

    return query.paginate(page=page, per_page=per_page, error_out=False)


def get_student_or_none(student_id: int) -> Student | None:
    return db.session.get(Student, student_id)


def create_student(data: dict) -> Student:
    """Create a new student. Raises IntegrityError on unique conflicts."""
    _validate_dob(data["date_of_birth"])

    student = Student(
        registration_number=data["registration_number"].strip(),
        first_name=data["first_name"].strip(),
        last_name=data["last_name"].strip(),
        gender=data["gender"],
        date_of_birth=data["date_of_birth"],
        email=(data.get("email") or "").strip().lower() or None,
        phone=(data.get("phone") or "").strip() or None,
        address=(data.get("address") or "").strip() or None,
        city=(data.get("city") or "").strip() or None,
        country=(data.get("country") or "").strip() or None,
        registration_date=data.get("registration_date") or date.today(),
        status=data.get("status", "Active"),
    )
    db.session.add(student)
    db.session.commit()
    return student


def update_student(student: Student, data: dict) -> Student:
    """Apply form data to an existing student and commit."""
    _validate_dob(data["date_of_birth"])

    student.registration_number = data["registration_number"].strip()
    student.first_name = data["first_name"].strip()
    student.last_name = data["last_name"].strip()
    student.gender = data["gender"]
    student.date_of_birth = data["date_of_birth"]
    student.email = (data.get("email") or "").strip().lower() or None
    student.phone = (data.get("phone") or "").strip() or None
    student.address = (data.get("address") or "").strip() or None
    student.city = (data.get("city") or "").strip() or None
    student.country = (data.get("country") or "").strip() or None
    student.registration_date = (
        data.get("registration_date") or student.registration_date
    )
    student.status = data.get("status", student.status)
    db.session.commit()
    return student


def delete_student(student: Student) -> None:
    """Delete a student and cascade-delete their enrollments."""
    db.session.delete(student)
    db.session.commit()

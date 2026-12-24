"""Course and enrollment business logic."""
from __future__ import annotations

from sqlalchemy import or_

from app.extensions import db
from app.models.course import Course
from app.models.enrollment import Enrollment
from app.models.student import Student

GRADES = ("A", "B", "C", "D", "E", "F")


def list_courses(
    *,
    search: str | None = None,
    department: str | None = None,
    page: int = 1,
    per_page: int = 10,
):
    """Return a Pagination object of filtered courses."""
    query = Course.query

    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Course.course_code.ilike(term),
                Course.course_name.ilike(term),
                Course.department.ilike(term),
            )
        )

    if department:
        query = query.filter(Course.department == department)

    query = query.order_by(Course.course_code.asc())
    page = max(1, int(page or 1))
    per_page = max(1, min(int(per_page or 10), 100))
    return query.paginate(page=page, per_page=per_page, error_out=False)


def departments() -> list[str]:
    """Distinct non-null department names, sorted."""
    rows = (
        db.session.query(Course.department)
        .filter(Course.department.isnot(None), Course.department != "")
        .distinct()
        .order_by(Course.department.asc())
        .all()
    )
    return [r[0] for r in rows]


def get_course_or_none(course_id: int) -> Course | None:
    return db.session.get(Course, course_id)


def create_course(data: dict) -> Course:
    course = Course(
        course_code=data["course_code"].strip().upper(),
        course_name=data["course_name"].strip(),
        description=(data.get("description") or "").strip() or None,
        credits=int(data["credits"]),
        department=(data.get("department") or "").strip() or None,
    )
    db.session.add(course)
    db.session.commit()
    return course


def update_course(course: Course, data: dict) -> Course:
    course.course_code = data["course_code"].strip().upper()
    course.course_name = data["course_name"].strip()
    course.description = (data.get("description") or "").strip() or None
    course.credits = int(data["credits"])
    course.department = (data.get("department") or "").strip() or None
    db.session.commit()
    return course


def delete_course(course: Course) -> None:
    db.session.delete(course)
    db.session.commit()


# ── Enrollment operations ───────────────────────────────────────
def enroll_student(student: Student, course: Course) -> Enrollment:
    """Create an enrollment. Raises ValueError if already enrolled."""
    existing = Enrollment.query.filter_by(
        student_id=student.id, course_id=course.id
    ).first()
    if existing:
        raise ValueError("Student is already enrolled in this course.")

    enrollment = Enrollment(student_id=student.id, course_id=course.id)
    db.session.add(enrollment)
    db.session.commit()
    return enrollment


def get_enrollment_or_none(enrollment_id: int) -> Enrollment | None:
    return db.session.get(Enrollment, enrollment_id)


def unenroll(enrollment: Enrollment) -> None:
    db.session.delete(enrollment)
    db.session.commit()


def set_grade(enrollment: Enrollment, grade: str | None) -> Enrollment:
    """Set or clear a grade. `grade` must be one of GRADES or None/''."""
    if grade in ("", None):
        enrollment.grade = None
    elif grade in GRADES:
        enrollment.grade = grade
    else:
        raise ValueError("Invalid grade.")
    db.session.commit()
    return enrollment


def available_courses_for(student: Student) -> list[Course]:
    """Courses the student is NOT yet enrolled in, sorted by code."""
    enrolled_ids = {e.course_id for e in student.enrollments}
    q = Course.query
    if enrolled_ids:
        q = q.filter(~Course.id.in_(enrolled_ids))
    return q.order_by(Course.course_code.asc()).all()

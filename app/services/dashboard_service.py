"""Aggregate queries for the dashboard."""
from __future__ import annotations

from sqlalchemy import func

from app.extensions import db
from app.models.course import Course
from app.models.enrollment import Enrollment
from app.models.student import Student

RECENT_LIMIT = 5
TOP_COURSES_LIMIT = 5


def get_stats() -> dict:
    """Return a dict of dashboard statistics.

    All figures are computed fresh from the DB on each call.
    """
    # ── Headline counts ─────────────────────────────────────────
    total_students = db.session.query(func.count(Student.id)).scalar() or 0
    active_students = (
        db.session.query(func.count(Student.id))
        .filter(Student.status == "Active")
        .scalar()
        or 0
    )
    total_courses = db.session.query(func.count(Course.id)).scalar() or 0
    total_enrollments = db.session.query(func.count(Enrollment.id)).scalar() or 0

    # ── Gender breakdown ────────────────────────────────────────
    gender_rows = (
        db.session.query(Student.gender, func.count(Student.id))
        .group_by(Student.gender)
        .all()
    )
    gender_breakdown = {g: 0 for g in ("Male", "Female", "Other")}
    for gender, count in gender_rows:
        gender_breakdown[gender] = count

    # ── Status breakdown ────────────────────────────────────────
    status_rows = (
        db.session.query(Student.status, func.count(Student.id))
        .group_by(Student.status)
        .all()
    )
    status_breakdown = {
        s: 0 for s in ("Active", "Inactive", "Graduated", "Suspended")
    }
    for status, count in status_rows:
        status_breakdown[status] = count

    # ── Recent registrations ────────────────────────────────────
    recent_students = (
        Student.query.order_by(Student.created_at.desc())
        .limit(RECENT_LIMIT)
        .all()
    )

    # ── Top courses by enrollment count ─────────────────────────
    top_courses_rows = (
        db.session.query(
            Course,
            func.count(Enrollment.id).label("enrollment_count"),
        )
        .outerjoin(Enrollment, Enrollment.course_id == Course.id)
        .group_by(Course.id)
        .order_by(func.count(Enrollment.id).desc(), Course.course_code.asc())
        .limit(TOP_COURSES_LIMIT)
        .all()
    )
    top_courses = [
        {"course": course, "enrollment_count": count}
        for course, count in top_courses_rows
    ]

    return {
        "total_students": total_students,
        "active_students": active_students,
        "total_courses": total_courses,
        "total_enrollments": total_enrollments,
        "gender_breakdown": gender_breakdown,
        "status_breakdown": status_breakdown,
        "recent_students": recent_students,
        "top_courses": top_courses,
    }

"""Course model."""
from datetime import datetime, timezone

from app.extensions import db


class Course(db.Model):
    __tablename__ = "courses"

    id = db.Column(db.Integer, primary_key=True)
    course_code = db.Column(
        db.String(15), unique=True, nullable=False, index=True
    )
    course_name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, nullable=True)
    credits = db.Column(db.Integer, nullable=False, default=3)
    department = db.Column(db.String(80), nullable=True)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    enrollments = db.relationship(
        "Enrollment",
        back_populates="course",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        db.CheckConstraint(
            "credits BETWEEN 1 AND 12", name="ck_courses_credits"
        ),
    )

    def __repr__(self) -> str:
        return f"<Course {self.course_code} {self.course_name}>"
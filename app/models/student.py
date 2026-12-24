"""Student model."""
from datetime import date, datetime, timezone

from app.extensions import db


class Student(db.Model):
    __tablename__ = "students"

    id = db.Column(db.Integer, primary_key=True)
    registration_number = db.Column(
        db.String(20), unique=True, nullable=False, index=True
    )
    first_name = db.Column(db.String(60), nullable=False, index=True)
    last_name = db.Column(db.String(60), nullable=False, index=True)
    gender = db.Column(db.String(10), nullable=False)
    date_of_birth = db.Column(db.Date, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=True)
    phone = db.Column(db.String(20), nullable=True)
    address = db.Column(db.Text, nullable=True)
    city = db.Column(db.String(60), nullable=True)
    country = db.Column(db.String(60), nullable=True)
    registration_date = db.Column(db.Date, nullable=False, default=date.today)
    status = db.Column(db.String(15), nullable=False, default="Active")
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    enrollments = db.relationship(
        "Enrollment",
        back_populates="student",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        db.CheckConstraint(
            "gender IN ('Male','Female','Other')", name="ck_students_gender"
        ),
        db.CheckConstraint(
            "status IN ('Active','Inactive','Graduated','Suspended')",
            name="ck_students_status",
        ),
        db.CheckConstraint(
            "date_of_birth < CURRENT_DATE", name="ck_students_dob_past"
        ),
    )

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"

    def __repr__(self) -> str:
        return f"<Student {self.registration_number} {self.full_name}>"
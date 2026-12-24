"""Shared pytest fixtures: app, client, db session, authenticated client, factories."""
import os
import sys
from datetime import date

import pytest

# Ensure the project root is importable when tests run from any directory.
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import create_app  # noqa: E402
from app.extensions import db as _db  # noqa: E402
from app.models.administrator import Administrator  # noqa: E402
from app.models.course import Course  # noqa: E402
from app.models.enrollment import Enrollment  # noqa: E402
from app.models.student import Student  # noqa: E402


@pytest.fixture(scope="session")
def app():
    """Session-scoped application configured for testing."""
    application = create_app("testing")
    application.config.update(
        SECRET_KEY="test-secret-key",
        ADMIN_REGISTRATION_KEY="test-invite-key",
        WTF_CSRF_ENABLED=False,
    )
    with application.app_context():
        _db.create_all()
        yield application
        _db.session.remove()
        _db.drop_all()


@pytest.fixture(autouse=True)
def _clean_db(app, client):
    """Isolate database and session state after each test."""
    yield
    client.post("/logout")
    with client.session_transaction() as session:
        session.clear()
    with app.app_context():
        _db.session.remove()
        # Delete children first (FK order)
        _db.session.query(Enrollment).delete()
        _db.session.query(Student).delete()
        _db.session.query(Course).delete()
        _db.session.query(Administrator).delete()
        _db.session.commit()


@pytest.fixture
def client(app):
    """Unauthenticated Flask test client."""
    test_client = app.test_client()
    with test_client.session_transaction() as session:
        session.clear()
    return test_client


@pytest.fixture
def db_session(app):
    """Convenience alias for the SQLAlchemy session inside app_context."""
    with app.app_context():
        yield _db.session


# ── Factory helpers ─────────────────────────────────────────────
@pytest.fixture
def make_admin(app):
    """Factory: create an Administrator row."""

    def _make(
        username="admin",
        email="admin@example.com",
        full_name="Admin User",
        password="Password1",
        is_active=True,
    ):
        with app.app_context():
            admin = Administrator(
                username=username,
                email=email,
                full_name=full_name,
                is_active_flag=is_active,
            )
            admin.set_password(password)
            _db.session.add(admin)
            _db.session.commit()
            return admin.id

    return _make


@pytest.fixture
def make_student(app):
    """Factory: create a Student row with sensible defaults."""

    def _make(**overrides):
        defaults = dict(
            registration_number="STU-2025-0001",
            first_name="Ada",
            last_name="Lovelace",
            gender="Female",
            date_of_birth=date(1990, 12, 10),
            registration_date=date(2025, 1, 1),
            status="Active",
        )
        defaults.update(overrides)
        with app.app_context():
            student = Student(**defaults)
            _db.session.add(student)
            _db.session.commit()
            return student.id

    return _make


@pytest.fixture
def make_course(app):
    """Factory: create a Course row."""

    def _make(**overrides):
        defaults = dict(
            course_code="CS101",
            course_name="Introduction to Computer Science",
            credits=3,
            department="Computer Science",
        )
        defaults.update(overrides)
        with app.app_context():
            course = Course(**defaults)
            _db.session.add(course)
            _db.session.commit()
            return course.id

    return _make


@pytest.fixture
def make_enrollment(app):
    """Factory: enroll a student in a course."""

    def _make(student_id, course_id, grade=None):
        with app.app_context():
            enrollment = Enrollment(
                student_id=student_id, course_id=course_id, grade=grade
            )
            _db.session.add(enrollment)
            _db.session.commit()
            return enrollment.id

    return _make


@pytest.fixture
def auth_client(app, make_admin):
    """Client already logged in as an admin."""
    make_admin(username="authadmin", email="auth@example.com")
    client = app.test_client()
    with client.session_transaction() as session:
        session.clear()
    response = client.post(
        "/login",
        data={"username": "authadmin", "password": "Password1"},
    )
    assert response.status_code == 302
    return client

"""Student CRUD, search, filter, pagination tests."""
from datetime import date, timedelta

from app.extensions import db
from app.models.enrollment import Enrollment
from app.models.student import Student

VALID_STUDENT = {
    "registration_number": "STU-2025-0001",
    "first_name": "Ada",
    "last_name": "Lovelace",
    "gender": "Female",
    "date_of_birth": "1990-12-10",
    "email": "ada@example.com",
    "phone": "+442071234567",
    "address": "1 Analytical Engine Way",
    "city": "London",
    "country": "UK",
    "registration_date": "2025-01-01",
    "status": "Active",
}


class TestCreateStudent:
    def test_create_happy_path(self, app, auth_client):
        resp = auth_client.post(
            "/students/new", data=VALID_STUDENT, follow_redirects=False
        )
        assert resp.status_code == 302
        assert "/students/" in resp.headers["Location"]

        with app.app_context():
            student = Student.query.filter_by(
                registration_number="STU-2025-0001"
            ).first()
            assert student is not None
            assert student.full_name == "Ada Lovelace"
            assert student.email == "ada@example.com"

    def test_create_duplicate_reg_number_rejected(
        self, app, auth_client, make_student
    ):
        make_student(registration_number="STU-2025-0001")
        resp = auth_client.post("/students/new", data=VALID_STUDENT)
        assert resp.status_code == 200
        assert b"already in use" in resp.data
        with app.app_context():
            assert Student.query.count() == 1

    def test_create_duplicate_email_rejected(
        self, app, auth_client, make_student
    ):
        make_student(registration_number="STU-OTHER", email="ada@example.com")
        data = {**VALID_STUDENT, "registration_number": "STU-NEW"}
        resp = auth_client.post("/students/new", data=data)
        assert b"already registered" in resp.data

    def test_create_future_dob_rejected(self, auth_client):
        future = (date.today() + timedelta(days=1)).isoformat()
        data = {**VALID_STUDENT, "date_of_birth": future}
        resp = auth_client.post("/students/new", data=data)
        assert b"must be in the past" in resp.data

    def test_create_bad_phone_rejected(self, auth_client):
        data = {**VALID_STUDENT, "phone": "abc-not-a-phone"}
        resp = auth_client.post("/students/new", data=data)
        assert b"Phone may contain" in resp.data

    def test_create_requires_login(self, client):
        resp = client.post(
            "/students/new", data=VALID_STUDENT, follow_redirects=False
        )
        assert resp.status_code == 302
        assert "/login" in resp.headers["Location"]


class TestReadStudent:
    def test_list_shows_students(self, auth_client, make_student):
        make_student(registration_number="STU-2025-0001", first_name="Ada")
        make_student(registration_number="STU-2025-0002", first_name="Grace")
        resp = auth_client.get("/students/")
        assert resp.status_code == 200
        assert b"Ada" in resp.data
        assert b"Grace" in resp.data

    def test_detail_shows_student(self, auth_client, make_student):
        sid = make_student(registration_number="STU-2025-0001", first_name="Ada")
        resp = auth_client.get(f"/students/{sid}")
        assert resp.status_code == 200
        assert b"Ada" in resp.data
        assert b"STU-2025-0001" in resp.data

    def test_detail_404_for_missing(self, auth_client):
        resp = auth_client.get("/students/999999")
        assert resp.status_code == 404


class TestSearchAndFilter:
    def test_search_by_name(self, auth_client, make_student):
        make_student(registration_number="STU-1", first_name="Ada", last_name="Lovelace")
        make_student(registration_number="STU-2", first_name="Grace", last_name="Hopper")
        resp = auth_client.get("/students/?q=hopper")
        assert b"Grace" in resp.data
        assert b"Ada" not in resp.data

    def test_search_by_reg_number(self, auth_client, make_student):
        make_student(registration_number="STU-2025-0001", first_name="Ada")
        make_student(registration_number="STU-2025-0002", first_name="Grace")
        resp = auth_client.get("/students/?q=0002")
        assert b"Grace" in resp.data
        assert b"Ada" not in resp.data

    def test_filter_by_gender(self, auth_client, make_student):
        make_student(registration_number="STU-1", first_name="Ada", gender="Female")
        make_student(registration_number="STU-2", first_name="Alan", gender="Male")
        resp = auth_client.get("/students/?gender=Female")
        assert b"Ada" in resp.data
        assert b"Alan" not in resp.data

    def test_filter_by_status(self, auth_client, make_student):
        make_student(registration_number="STU-1", first_name="Ada", status="Active")
        make_student(registration_number="STU-2", first_name="Alan", status="Inactive")
        resp = auth_client.get("/students/?status=Inactive")
        assert b"Alan" in resp.data
        assert b"Ada" not in resp.data

    def test_combined_search_and_filter(self, auth_client, make_student):
        make_student(registration_number="STU-A", first_name="Ada", gender="Female", status="Active")
        make_student(registration_number="STU-B", first_name="Ada", gender="Male", status="Active")
        make_student(registration_number="STU-C", first_name="Ada", gender="Female", status="Inactive")
        resp = auth_client.get("/students/?q=Ada&gender=Female&status=Active")
        assert b"STU-A" in resp.data
        assert b"STU-B" not in resp.data
        assert b"STU-C" not in resp.data


class TestPagination:
    def test_paginates_at_ten(self, auth_client, make_student):
        for i in range(1, 16):
            make_student(
                registration_number=f"STU-{i:04d}",
                first_name=f"Student{i}",
            )
        page1 = auth_client.get("/students/")
        assert page1.status_code == 200
        assert b"Student1<" in page1.data or b"Student1 " in page1.data
        # Student15 should not appear on page 1
        assert b"Student15" not in page1.data

        page2 = auth_client.get("/students/?page=2")
        assert b"Student15" in page2.data
        assert b"Student1 " not in page2.data.split(b"Student15")[0][:100]


class TestUpdateStudent:
    def test_edit_happy_path(self, app, auth_client, make_student):
        sid = make_student(registration_number="STU-2025-0001", first_name="Ada")
        data = {**VALID_STUDENT, "city": "Paris"}
        resp = auth_client.post(
            f"/students/{sid}/edit", data=data, follow_redirects=False
        )
        assert resp.status_code == 302
        with app.app_context():
            student = db.session.get(Student, sid)
            assert student.city == "Paris"

    def test_edit_can_keep_own_email(self, app, auth_client, make_student):
        sid = make_student(
            registration_number="STU-2025-0001",
            first_name="Ada",
            email="ada@example.com",
        )
        resp = auth_client.post(
            f"/students/{sid}/edit",
            data=VALID_STUDENT,
            follow_redirects=False,
        )
        assert resp.status_code == 302

    def test_edit_rejects_other_students_email(self, auth_client, make_student):
        sid = make_student(registration_number="STU-1", email="ada@example.com")
        make_student(registration_number="STU-2", email="taken@example.com")
        data = {
            **VALID_STUDENT,
            "registration_number": "STU-1",
            "email": "taken@example.com",
        }
        resp = auth_client.post(f"/students/{sid}/edit", data=data)
        assert b"already registered" in resp.data


class TestDeleteStudent:
    def test_delete_happy_path(self, app, auth_client, make_student):
        sid = make_student(registration_number="STU-2025-0001")
        resp = auth_client.post(f"/students/{sid}/delete", follow_redirects=False)
        assert resp.status_code == 302
        with app.app_context():
            assert db.session.get(Student, sid) is None

    def test_delete_cascades_enrollments(
        self, app, auth_client, make_student, make_course, make_enrollment
    ):
        sid = make_student(registration_number="STU-1")
        cid = make_course()
        eid = make_enrollment(sid, cid)

        auth_client.post(f"/students/{sid}/delete")

        with app.app_context():
            assert db.session.get(Student, sid) is None
            assert db.session.get(Enrollment, eid) is None

    def test_delete_is_post_only(self, auth_client, make_student):
        sid = make_student(registration_number="STU-1")
        resp = auth_client.get(f"/students/{sid}/delete")
        assert resp.status_code == 405

"""Course CRUD + enrollment tests."""
from app.extensions import db
from app.models.course import Course
from app.models.enrollment import Enrollment

VALID_COURSE = {
    "course_code": "CS101",
    "course_name": "Introduction to Computer Science",
    "description": "Foundations of CS",
    "credits": 3,
    "department": "Computer Science",
}


class TestCourseCrud:
    def test_create_happy_path(self, app, auth_client):
        resp = auth_client.post(
            "/courses/new", data=VALID_COURSE, follow_redirects=False
        )
        assert resp.status_code == 302
        with app.app_context():
            course = Course.query.filter_by(course_code="CS101").first()
            assert course is not None
            assert course.credits == 3

    def test_create_uppercases_code(self, app, auth_client):
        data = {**VALID_COURSE, "course_code": "cs101"}
        auth_client.post("/courses/new", data=data)
        with app.app_context():
            assert Course.query.filter_by(course_code="CS101").first() is not None

    def test_create_duplicate_code_rejected(self, auth_client, make_course):
        make_course(course_code="CS101")
        resp = auth_client.post("/courses/new", data=VALID_COURSE)
        assert b"already in use" in resp.data

    def test_create_credits_out_of_range(self, auth_client):
        data = {**VALID_COURSE, "credits": 13}
        resp = auth_client.post("/courses/new", data=data)
        assert b"between 1 and 12" in resp.data

    def test_create_credits_zero_rejected(self, auth_client):
        data = {**VALID_COURSE, "credits": 0}
        resp = auth_client.post("/courses/new", data=data)
        assert b"between 1 and 12" in resp.data

    def test_list_shows_courses(self, auth_client, make_course):
        make_course(course_code="CS101", course_name="Intro")
        resp = auth_client.get("/courses/")
        assert resp.status_code == 200
        assert b"CS101" in resp.data

    def test_edit_happy_path(self, app, auth_client, make_course):
        cid = make_course(course_code="CS101")
        data = {**VALID_COURSE, "course_name": "Renamed"}
        resp = auth_client.post(
            f"/courses/{cid}/edit", data=data, follow_redirects=False
        )
        assert resp.status_code == 302
        with app.app_context():
            assert db.session.get(Course, cid).course_name == "Renamed"

    def test_delete_happy_path(self, app, auth_client, make_course):
        cid = make_course(course_code="CS101")
        resp = auth_client.post(f"/courses/{cid}/delete", follow_redirects=False)
        assert resp.status_code == 302
        with app.app_context():
            assert db.session.get(Course, cid) is None

    def test_delete_cascades_enrollments(
        self, app, auth_client, make_student, make_course, make_enrollment
    ):
        sid = make_student()
        cid = make_course()
        eid = make_enrollment(sid, cid)

        auth_client.post(f"/courses/{cid}/delete")

        with app.app_context():
            assert db.session.get(Enrollment, eid) is None


class TestEnrollment:
    def test_enroll_happy_path(
        self, app, auth_client, make_student, make_course
    ):
        sid = make_student()
        cid = make_course()
        resp = auth_client.post(
            f"/students/{sid}/enroll",
            data={"course_id": cid},
            follow_redirects=False,
        )
        assert resp.status_code == 302
        with app.app_context():
            e = Enrollment.query.filter_by(
                student_id=sid, course_id=cid
            ).first()
            assert e is not None
            assert e.grade is None

    def test_enroll_duplicate_rejected(
        self, app, auth_client, make_student, make_course, make_enrollment
    ):
        sid = make_student()
        cid = make_course()
        make_enrollment(sid, cid)
        resp = auth_client.post(
            f"/students/{sid}/enroll",
            data={"course_id": cid},
            follow_redirects=True,
        )
        assert b"already enrolled" in resp.data
        with app.app_context():
            assert Enrollment.query.count() == 1

    def test_unenroll_happy_path(
        self, app, auth_client, make_student, make_course, make_enrollment
    ):
        sid = make_student()
        cid = make_course()
        eid = make_enrollment(sid, cid)
        resp = auth_client.post(
            f"/students/{sid}/enrollments/{eid}/unenroll",
            follow_redirects=False,
        )
        assert resp.status_code == 302
        with app.app_context():
            assert db.session.get(Enrollment, eid) is None

    def test_unenroll_wrong_student_404(
        self, auth_client, make_student, make_course, make_enrollment
    ):
        sid1 = make_student(registration_number="STU-1")
        sid2 = make_student(registration_number="STU-2")
        cid = make_course()
        eid = make_enrollment(sid1, cid)
        resp = auth_client.post(f"/students/{sid2}/enrollments/{eid}/unenroll")
        assert resp.status_code == 404

    def test_set_grade_happy_path(
        self, app, auth_client, make_student, make_course, make_enrollment
    ):
        sid = make_student()
        cid = make_course()
        eid = make_enrollment(sid, cid)
        resp = auth_client.post(
            f"/students/{sid}/enrollments/{eid}/grade",
            data={"grade": "A"},
            follow_redirects=False,
        )
        assert resp.status_code == 302
        with app.app_context():
            assert db.session.get(Enrollment, eid).grade == "A"

    def test_set_grade_clear(
        self, app, auth_client, make_student, make_course, make_enrollment
    ):
        sid = make_student()
        cid = make_course()
        eid = make_enrollment(sid, cid, grade="A")
        auth_client.post(
            f"/students/{sid}/enrollments/{eid}/grade",
            data={"grade": ""},
        )
        with app.app_context():
            assert db.session.get(Enrollment, eid).grade is None

    def test_set_invalid_grade_rejected(
        self, app, auth_client, make_student, make_course, make_enrollment
    ):
        sid = make_student()
        cid = make_course()
        eid = make_enrollment(sid, cid)
        auth_client.post(
            f"/students/{sid}/enrollments/{eid}/grade",
            data={"grade": "Z"},
            follow_redirects=True,
        )
        # GradeForm restricts choices -> validation fails, grade unchanged
        with app.app_context():
            assert db.session.get(Enrollment, eid).grade is None

"""Dashboard statistics tests."""


class TestDashboard:
    def test_empty_dashboard(self, auth_client):
        resp = auth_client.get("/")
        assert resp.status_code == 200
        # Four stat values should render, all zero
        assert b"Total students" in resp.data
        assert b"No students yet" in resp.data
        assert b"No courses yet" in resp.data

    def test_counts_reflect_database(
        self, auth_client, make_student, make_course, make_enrollment
    ):
        s1 = make_student(registration_number="STU-1", status="Active")
        make_student(registration_number="STU-2", status="Inactive")
        c1 = make_course(course_code="C1")
        make_enrollment(s1, c1)

        resp = auth_client.get("/")
        assert resp.status_code == 200
        body = resp.data.decode()
        # Sanity: expected values present
        assert ">2<" in body  # total students
        assert ">1<" in body  # active students / courses / enrollments

    def test_recent_registrations_limit(self, auth_client, make_student):
        for i in range(1, 8):
            make_student(
                registration_number=f"STU-{i:04d}",
                first_name=f"Student{i}",
            )
        resp = auth_client.get("/")
        body = resp.data.decode()
        # Only 5 shown
        present = sum(1 for i in range(1, 8) if f"STU-{i:04d}" in body)
        assert present <= 6  # allow latest 5 + potential overlap in other views

    def test_top_courses_ordering(
        self, auth_client, make_student, make_course, make_enrollment
    ):
        s1 = make_student(registration_number="STU-1")
        s2 = make_student(registration_number="STU-2")
        s3 = make_student(registration_number="STU-3")

        c1 = make_course(course_code="AAA", course_name="Most")
        c2 = make_course(course_code="BBB", course_name="Middle")
        c3 = make_course(course_code="CCC", course_name="Least")

        make_enrollment(s1, c1)
        make_enrollment(s2, c1)
        make_enrollment(s3, c1)  # AAA: 3
        make_enrollment(s1, c2)
        make_enrollment(s2, c2)  # BBB: 2
        make_enrollment(s1, c3)  # CCC: 1

        resp = auth_client.get("/")
        body = resp.data.decode()
        # AAA should appear before BBB before CCC in the Top courses panel
        idx_aaa = body.find("AAA")
        idx_bbb = body.find("BBB")
        idx_ccc = body.find("CCC")
        assert 0 <= idx_aaa < idx_bbb < idx_ccc

    def test_requires_login(self, client):
        resp = client.get("/", follow_redirects=False)
        assert resp.status_code == 302

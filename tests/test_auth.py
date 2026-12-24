"""Auth flow tests."""
from app.models.administrator import Administrator


class TestRegister:
    def test_register_happy_path(self, app, client):
        resp = client.post(
            "/register",
            data={
                "full_name": "Jane Doe",
                "username": "jane.doe",
                "email": "jane@example.com",
                "password": "Password1",
                "confirm_password": "Password1",
                "registration_key": "test-invite-key",
            },
            follow_redirects=False,
        )
        assert resp.status_code == 302
        assert "/login" in resp.headers["Location"]

        with app.app_context():
            admin = Administrator.query.filter_by(username="jane.doe").first()
            assert admin is not None
            # Password is hashed, not stored plaintext
            assert admin.password_hash != "Password1"
            assert admin.password_hash.startswith("pbkdf2:sha256")
            assert admin.check_password("Password1") is True

    def test_register_wrong_key(self, app, client):
        resp = client.post(
            "/register",
            data={
                "full_name": "X",
                "username": "x1",
                "email": "x1@example.com",
                "password": "Password1",
                "confirm_password": "Password1",
                "registration_key": "wrong",
            },
        )
        assert resp.status_code == 200
        assert b"Invalid registration key" in resp.data
        with app.app_context():
            assert Administrator.query.count() == 0

    def test_register_disabled_when_key_missing(self, app, client):
        original = app.config["ADMIN_REGISTRATION_KEY"]
        app.config["ADMIN_REGISTRATION_KEY"] = ""
        try:
            resp = client.post(
                "/register",
                data={
                    "full_name": "X",
                    "username": "x1",
                    "email": "x1@example.com",
                    "password": "Password1",
                    "confirm_password": "Password1",
                    "registration_key": "anything",
                },
            )
            assert b"Registration is disabled" in resp.data
        finally:
            app.config["ADMIN_REGISTRATION_KEY"] = original

    def test_register_duplicate_username(self, app, client, make_admin):
        make_admin(username="dupuser", email="dup@example.com")
        resp = client.post(
            "/register",
            data={
                "full_name": "X",
                "username": "dupuser",
                "email": "new@example.com",
                "password": "Password1",
                "confirm_password": "Password1",
                "registration_key": "test-invite-key",
            },
        )
        assert b"already taken" in resp.data

    def test_register_duplicate_email(self, app, client, make_admin):
        make_admin(username="other", email="dup@example.com")
        resp = client.post(
            "/register",
            data={
                "full_name": "X",
                "username": "newuser",
                "email": "dup@example.com",
                "password": "Password1",
                "confirm_password": "Password1",
                "registration_key": "test-invite-key",
            },
        )
        assert b"already registered" in resp.data

    def test_register_weak_password(self, client):
        resp = client.post(
            "/register",
            data={
                "full_name": "X",
                "username": "x1",
                "email": "x1@example.com",
                "password": "password",
                "confirm_password": "password",
                "registration_key": "test-invite-key",
            },
        )
        assert b"uppercase" in resp.data

    def test_register_password_mismatch(self, client):
        resp = client.post(
            "/register",
            data={
                "full_name": "X",
                "username": "x1",
                "email": "x1@example.com",
                "password": "Password1",
                "confirm_password": "Password2",
                "registration_key": "test-invite-key",
            },
        )
        assert b"must match" in resp.data


class TestLogin:
    def test_login_happy_path(self, app, client, make_admin):
        make_admin(username="jane", email="jane@example.com", password="Password1")
        resp = client.post(
            "/login",
            data={"username": "jane", "password": "Password1"},
            follow_redirects=False,
        )
        assert resp.status_code == 302
        assert resp.headers["Location"].endswith("/")

        with app.app_context():
            admin = Administrator.query.filter_by(username="jane").first()
            assert admin.last_login is not None

    def test_login_with_email(self, app, client, make_admin):
        make_admin(username="jane", email="jane@example.com", password="Password1")
        resp = client.post(
            "/login",
            data={"username": "jane@example.com", "password": "Password1"},
            follow_redirects=False,
        )
        assert resp.status_code == 302

    def test_login_wrong_password(self, client, make_admin):
        make_admin(username="jane", email="jane@example.com", password="Password1")
        resp = client.post(
            "/login",
            data={"username": "jane", "password": "wrong"},
        )
        assert resp.status_code == 200
        assert b"Invalid username or password" in resp.data

    def test_login_unknown_user(self, client):
        resp = client.post(
            "/login",
            data={"username": "ghost", "password": "Password1"},
        )
        assert b"Invalid username or password" in resp.data

    def test_login_inactive_account_blocked(self, client, make_admin):
        make_admin(
            username="jane",
            email="jane@example.com",
            password="Password1",
            is_active=False,
        )
        resp = client.post(
            "/login",
            data={"username": "jane", "password": "Password1"},
        )
        assert b"disabled" in resp.data

    def test_login_preserves_safe_next(self, client, make_admin):
        make_admin(username="jane", email="jane@example.com", password="Password1")
        resp = client.post(
            "/login?next=/students/",
            data={"username": "jane", "password": "Password1"},
            follow_redirects=False,
        )
        assert resp.headers["Location"].endswith("/students/")

    def test_login_rejects_external_next(self, client, make_admin):
        make_admin(username="jane", email="jane@example.com", password="Password1")
        resp = client.post(
            "/login?next=https://evil.example",
            data={"username": "jane", "password": "Password1"},
            follow_redirects=False,
        )
        # Falls back to dashboard, not evil.example
        assert "evil.example" not in resp.headers["Location"]
        assert resp.headers["Location"].endswith("/")


class TestLogout:
    def test_logout_requires_post(self, auth_client):
        resp = auth_client.get("/logout")
        assert resp.status_code == 405

    def test_logout_works_via_post(self, auth_client):
        resp = auth_client.post("/logout", follow_redirects=False)
        assert resp.status_code == 302
        assert "/login" in resp.headers["Location"]


class TestAuthGuards:
    def test_dashboard_requires_login(self, client):
        resp = client.get("/", follow_redirects=False)
        assert resp.status_code == 302
        assert "/login" in resp.headers["Location"]

    def test_students_list_requires_login(self, client):
        resp = client.get("/students/", follow_redirects=False)
        assert resp.status_code == 302

    def test_courses_list_requires_login(self, client):
        resp = client.get("/courses/", follow_redirects=False)
        assert resp.status_code == 302

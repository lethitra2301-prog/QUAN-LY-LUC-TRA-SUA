"""
Bộ test cho module member1_auth.
Phủ: auth_service, permissions, decorators, và luồng HTTP của routes.

conftest.py dùng blueprint 'auth' (auth.py gốc) nên chạy song song không xung đột.
Fixture app_m1 xây app riêng, đăng ký blueprint member1_auth.
"""

import pytest
from flask import Flask, g, session

from extensions import db
from models import User
from member1_auth.routes import auth_bp
from member1_auth.auth_service import (
    authenticate_user,
    AccountLockedError,
    InvalidCredentialsError,
)
from member1_auth.permissions import has_role
from member1_auth.models import User as M1User
from member1_auth.decorators import login_required, admin_required, staff_required


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def app_m1():
    app = Flask(__name__, template_folder="../templates", static_folder="../static")
    app.config.update(
        TESTING=True,
        SECRET_KEY="m1-test",
        SQLALCHEMY_DATABASE_URI="sqlite://",
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
    )

    db.init_app(app)
    app.register_blueprint(auth_bp)

    @app.route("/", endpoint="index")
    def dashboard():
        return "dashboard"

    with app.app_context():
        db.create_all()

        admin = User(username="admin", full_name="Admin", role="admin")
        admin.set_password("Admin@123")

        staff = User(username="staff", full_name="Staff", role="staff")
        staff.set_password("Staff@123")

        locked = User(username="locked", full_name="Locked", role="staff", active=False)
        locked.set_password("Locked@123")

        db.session.add_all([admin, staff, locked])
        db.session.commit()

        yield app

        db.session.remove()
        db.drop_all()


@pytest.fixture
def client_m1(app_m1):
    return app_m1.test_client()


# ---------------------------------------------------------------------------
# auth_service
# ---------------------------------------------------------------------------

class TestAuthService:
    def test_login_success_returns_user(self, app_m1):
        with app_m1.app_context():
            user = authenticate_user("admin", "Admin@123")
            assert user.username == "admin"
            assert user.role == "admin"

    def test_login_wrong_password_raises(self, app_m1):
        with app_m1.app_context():
            with pytest.raises(InvalidCredentialsError):
                authenticate_user("admin", "wrong")

    def test_login_unknown_user_raises(self, app_m1):
        with app_m1.app_context():
            with pytest.raises(InvalidCredentialsError):
                authenticate_user("nobody", "Admin@123")

    def test_login_empty_username_raises(self, app_m1):
        with app_m1.app_context():
            with pytest.raises(InvalidCredentialsError):
                authenticate_user("", "Admin@123")

    def test_login_empty_password_raises(self, app_m1):
        with app_m1.app_context():
            with pytest.raises(InvalidCredentialsError):
                authenticate_user("admin", "")

    def test_locked_account_raises(self, app_m1):
        with app_m1.app_context():
            with pytest.raises(AccountLockedError):
                authenticate_user("locked", "Locked@123")

    def test_trimmed_username_works(self, app_m1):
        with app_m1.app_context():
            user = authenticate_user("  admin  ", "Admin@123")
            assert user.username == "admin"


# ---------------------------------------------------------------------------
# permissions.has_role
# ---------------------------------------------------------------------------

class TestPermissions:
    def _make_user(self, role, is_active=True):
        return M1User(
            id=1, username="u", password_hash="x",
            full_name="U", role=role, is_active=is_active
        )

    def test_admin_has_admin_role(self):
        assert has_role(self._make_user("admin"), ["admin"]) is True

    def test_staff_has_staff_role(self):
        assert has_role(self._make_user("staff"), ["admin", "staff"]) is True

    def test_staff_not_admin_role(self):
        assert has_role(self._make_user("staff"), ["admin"]) is False

    def test_inactive_user_no_role(self):
        assert has_role(self._make_user("admin", is_active=False), ["admin"]) is False

    def test_none_user_no_role(self):
        assert has_role(None, ["admin"]) is False


# ---------------------------------------------------------------------------
# HTTP routes (login / logout)
# ---------------------------------------------------------------------------

class TestRoutes:
    def test_register_then_login_with_new_account(self, client_m1):
        register_response = client_m1.post(
            "/register",
            data={
                "full_name": "Người dùng mới",
                "username": "newuser",
                "password": "Password123",
                "confirm_password": "Password123",
            },
        )
        assert register_response.status_code == 302
        assert register_response.headers["Location"] == "/login"

        login_response = client_m1.post(
            "/login",
            data={"username": "newuser", "password": "Password123"},
            follow_redirects=False,
        )
        assert login_response.status_code == 302
        assert login_response.headers["Location"] == "/"

        with client_m1.session_transaction() as s:
            assert s.get("username") == "newuser"

    def test_username_availability_reports_existing_username(self, client_m1):
        response = client_m1.get(
            "/register/username-availability",
            query_string={"username": " admin "}
        )

        assert response.status_code == 200
        assert response.get_json() == {"available": False}

    def test_username_availability_reports_new_username(self, client_m1):
        response = client_m1.get(
            "/register/username-availability",
            query_string={"username": "newuser"}
        )

        assert response.status_code == 200
        assert response.get_json() == {"available": True}

    def test_username_availability_requires_username(self, client_m1):
        response = client_m1.get("/register/username-availability")

        assert response.status_code == 400
        assert response.get_json() == {
            "error": "Vui lòng nhập tên đăng nhập."
        }

    def test_register_page_includes_username_availability_controls(self, client_m1):
        response = client_m1.get("/register")

        assert response.status_code == 200
        assert b'id="register-submit"' in response.data
        assert b"/static/js/register.js" in response.data

    def test_login_page_loads(self, client_m1):
        r = client_m1.get("/login")
        assert r.status_code == 200
        assert "Tên đăng nhập".encode() in r.data

    def test_login_redirects_when_authenticated(self, client_m1):
        with client_m1.session_transaction() as s:
            s["user_id"] = 1
        r = client_m1.get("/login", follow_redirects=False)
        assert r.status_code == 302
        assert r.headers["Location"] == "/"

    def test_login_success_sets_session(self, client_m1):
        client_m1.post("/login", data={"username": "admin", "password": "Admin@123"})
        with client_m1.session_transaction() as s:
            assert s.get("user_id") is not None
            assert s.get("username") == "admin"
            assert s.get("full_name") == "Admin"
            assert s.get("role") == "admin"

    def test_login_wrong_password_shows_inline_error(self, client_m1):
        r = client_m1.post("/login", data={"username": "admin", "password": "wrong"})
        assert r.status_code == 200
        assert "Tên đăng nhập hoặc mật khẩu không đúng!".encode() in r.data

    def test_login_locked_account_shows_inline_error(self, client_m1):
        r = client_m1.post("/login", data={"username": "locked", "password": "Locked@123"})
        assert r.status_code == 200
        assert "Tài khoản đã bị khóa!".encode() in r.data

    def test_login_empty_fields_shows_inline_error(self, client_m1):
        r = client_m1.post("/login", data={"username": "", "password": ""})
        assert r.status_code == 200
        assert "Vui lòng nhập đầy đủ thông tin!".encode() in r.data

    def test_login_trimmed_username(self, client_m1):
        client_m1.post("/login", data={"username": " admin ", "password": "Admin@123"})
        with client_m1.session_transaction() as s:
            assert s.get("username") == "admin"

    def test_logout_post_clears_session(self, client_m1):
        client_m1.post("/login", data={"username": "admin", "password": "Admin@123"})
        client_m1.post("/logout")
        with client_m1.session_transaction() as s:
            assert "user_id" not in s
            assert "username" not in s

    def test_logout_get_also_works(self, client_m1):
        client_m1.post("/login", data={"username": "admin", "password": "Admin@123"})
        r = client_m1.get("/logout", follow_redirects=False)
        assert r.status_code == 302
        with client_m1.session_transaction() as s:
            assert "user_id" not in s

    def test_logout_without_login_redirects(self, client_m1):
        r = client_m1.get("/logout", follow_redirects=False)
        assert r.status_code == 302


# ---------------------------------------------------------------------------
# decorators
# ---------------------------------------------------------------------------

class TestDecorators:
    def test_login_required_blocks_anonymous(self, app_m1):
        @app_m1.route("/protected-test")
        @login_required
        def protected():
            return "ok"

        c = app_m1.test_client()
        r = c.get("/protected-test")
        assert r.status_code == 401

    def test_admin_required_allows_admin(self, app_m1):
        @app_m1.route("/admin-test")
        @admin_required
        def admin_view():
            return "admin ok"

        c = app_m1.test_client()
        c.post("/login", data={"username": "admin", "password": "Admin@123"})
        r = c.get("/admin-test")
        assert r.status_code == 200

    def test_admin_required_blocks_staff(self, app_m1):
        @app_m1.route("/admin-only-test")
        @admin_required
        def admin_only():
            return "no"

        c = app_m1.test_client()
        c.post("/login", data={"username": "staff", "password": "Staff@123"})
        r = c.get("/admin-only-test")
        assert r.status_code == 403

    def test_staff_required_allows_staff(self, app_m1):
        @app_m1.route("/staff-test")
        @staff_required
        def staff_view():
            return "staff ok"

        c = app_m1.test_client()
        c.post("/login", data={"username": "staff", "password": "Staff@123"})
        r = c.get("/staff-test")
        assert r.status_code == 200

    def test_staff_required_allows_admin(self, app_m1):
        @app_m1.route("/staff-also-admin-test")
        @staff_required
        def staff_also():
            return "ok"

        c = app_m1.test_client()
        c.post("/login", data={"username": "admin", "password": "Admin@123"})
        r = c.get("/staff-also-admin-test")
        assert r.status_code == 200

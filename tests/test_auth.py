
from models import User
from extensions import db


def test_login_success(client):
    response = client.post(
        "/login",
        data={"username": "admin", "password": "Admin@123"},
        follow_redirects=True
    )

    assert response.status_code == 200
    assert "Tổng quan cửa hàng".encode("utf-8") in response.data

    with client.session_transaction() as session:
        assert session.get("username") == "admin"


def test_login_wrong_password(client):
    response = client.post(
        "/login",
        data={"username": "admin", "password": "wrong"}
    )

    assert response.status_code == 200
    assert "Tên đăng nhập hoặc mật khẩu không đúng!".encode("utf-8") in response.data


def test_login_wrong_username(client):
    response = client.post(
        "/login",
        data={"username": "unknown", "password": "Admin@123"}
    )

    assert response.status_code == 200
    assert "Tên đăng nhập hoặc mật khẩu không đúng!".encode("utf-8") in response.data


def test_login_empty_username(client):
    response = client.post(
        "/login",
        data={"username": "", "password": "Admin@123"}
    )

    assert response.status_code == 200
    assert "Vui lòng nhập đầy đủ thông tin!".encode("utf-8") in response.data


def test_login_empty_password(client):
    response = client.post(
        "/login",
        data={"username": "admin", "password": ""}
    )

    assert response.status_code == 200
    assert "Vui lòng nhập đầy đủ thông tin!".encode("utf-8") in response.data


def test_login_inactive_account(client):
    user = User(
        username="locked",
        full_name="Locked User",
        role="admin",
        active=False
    )
    user.set_password("Password@123")

    db.session.add(user)
    db.session.commit()

    response = client.post(
        "/login",
        data={"username": "locked", "password": "Password@123"}
    )

    assert response.status_code == 200
    assert "Tài khoản đã bị khóa!".encode("utf-8") in response.data


def test_logout(client):
    client.post(
        "/login",
        data={"username": "admin", "password": "Admin@123"}
    )

    response = client.get("/logout", follow_redirects=True)

    assert response.status_code == 200

    with client.session_transaction() as session:
        assert "user_id" not in session

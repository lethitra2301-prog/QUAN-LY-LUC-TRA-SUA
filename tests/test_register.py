
def test_register_page_loads(client):
    response = client.get("/register")
    assert response.status_code == 200


def test_register_missing_information(client):
    response = client.post(
        "/register",
        data={
            "full_name": "",
            "username": "newuser",
            "password": "Password123",
            "confirm_password": "Password123"
        }
    )

    assert response.status_code == 200
    assert "Vui lòng nhập đầy đủ thông tin!".encode("utf-8") in response.data


def test_register_password_confirmation_mismatch(client):
    response = client.post(
        "/register",
        data={
            "full_name": "New User",
            "username": "newuser",
            "password": "Password123",
            "confirm_password": "Different123"
        }
    )

    assert response.status_code == 200
    assert "Mật khẩu xác nhận không khớp!".encode("utf-8") in response.data


def test_register_password_too_short(client):
    response = client.post(
        "/register",
        data={
            "full_name": "New User",
            "username": "newuser",
            "password": "12345",
            "confirm_password": "12345"
        }
    )

    assert response.status_code == 200
    assert "Mật khẩu phải có ít nhất 6 ký tự!".encode("utf-8") in response.data


def test_register_duplicate_username(client):
    response = client.post(
        "/register",
        data={
            "full_name": "Another Admin",
            "username": "admin",
            "password": "Password123",
            "confirm_password": "Password123"
        }
    )

    assert response.status_code == 200
    assert "Tên đăng nhập đã tồn tại!".encode("utf-8") in response.data


def test_register_success(client):
    response = client.post(
        "/register",
        data={
            "full_name": "New User",
            "username": "newuser",
            "password": "Password123",
            "confirm_password": "Password123"
        }
    )

    assert response.status_code == 302
    assert response.location == "/login"

def test_login_success(client):
    response = client.post(
        "/login",
        data={"username": "admin", "password": "Admin@123"},
        follow_redirects=True
    )
    assert response.status_code == 200
    assert "Tổng quan cửa hàng".encode("utf-8") in response.data


def test_login_wrong_password(client):
    response = client.post(
        "/login",
        data={"username": "admin", "password": "wrong"}
    )
    assert response.status_code == 200
    assert "Tên đăng nhập hoặc mật khẩu không đúng!".encode("utf-8") in response.data
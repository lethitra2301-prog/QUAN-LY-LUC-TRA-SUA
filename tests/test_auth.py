def test_login_success(client):
    response = client.post("/login", data={"username": "admin", "password": "Admin@123"}, follow_redirects=True)
    assert response.status_code == 200
    assert "Tổng quan cửa hàng".encode() in response.data

def test_login_wrong_password(client):
    response = client.post("/login", data={"username": "admin", "password": "wrong"})
    assert response.status_code == 200
    assert "không đúng".encode() in response.data

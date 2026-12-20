def test_login_page_loads(client):
    response = client.get("/login")

    assert response.status_code == 200
    assert "Tên đăng nhập".encode("utf-8") in response.data


def test_authenticated_user_redirected_from_login(client):
    with client.session_transaction() as session:
        session["user_id"] = 1

    response = client.get("/login")

    assert response.status_code == 302
    assert response.location == "/"


def test_login_username_with_surrounding_spaces(client):
    response = client.post(
        "/login",
        data={
            "username": " admin ",
            "password": "Admin@123"
        },
        follow_redirects=True
    )

    assert response.status_code == 200

    with client.session_transaction() as session:
        assert session.get("username") == "admin"


def test_logout_without_login(client):
    response = client.get("/logout")

    assert response.status_code == 302
    assert response.location == "/login"

    with client.session_transaction() as session:
        assert "user_id" not in session

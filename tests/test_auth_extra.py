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


def test_login_session_contains_user_information(client):
    client.post(
        "/login",
        data={
            "username": "admin",
            "password": "Admin@123"
        }
    )

    with client.session_transaction() as session:
        assert session.get("user_id") is not None
        assert session.get("username") == "admin"
        assert session.get("full_name") == "Admin"
        assert session.get("role") == "admin"


def test_logout_clears_all_session_data(client):
    client.post(
        "/login",
        data={
            "username": "admin",
            "password": "Admin@123"
        }
    )

    client.get("/logout")

    with client.session_transaction() as session:
        assert "user_id" not in session
        assert "username" not in session
        assert "full_name" not in session
        assert "role" not in session


def test_authenticated_user_redirected_from_register(client):
    with client.session_transaction() as session:
        session["user_id"] = 1

    response = client.get("/register")

    assert response.status_code == 302
    assert response.location == "/"

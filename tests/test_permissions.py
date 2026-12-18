from utils import admin_required


def test_admin_can_access_admin_page(app, client):
    @admin_required
    def admin_page():
        return "Admin page"

    app.add_url_rule(
        "/test-admin-only",
        view_func=admin_page
    )

    with client.session_transaction() as session:
        session["user_id"] = 1
        session["role"] = "admin"

    response = client.get("/test-admin-only")

    assert response.status_code == 200
    assert b"Admin page" in response.data


def test_staff_cannot_access_admin_page(app, client):
    @admin_required
    def admin_page():
        return "Admin page"

    app.add_url_rule(
        "/test-admin-only",
        view_func=admin_page
    )

    with client.session_transaction() as session:
        session["user_id"] = 2
        session["role"] = "staff"

    response = client.get("/test-admin-only")

    assert response.status_code == 302
    assert response.location == "/"


def test_unauthenticated_user_cannot_access_admin_page(app, client):
    @admin_required
    def admin_page():
        return "Admin page"

    app.add_url_rule(
        "/test-admin-only",
        view_func=admin_page
    )

    response = client.get("/test-admin-only")

    assert response.status_code == 302
    assert response.location == "/login"
from flask import render_template


def test_logged_in_navigation_is_single_and_accessible(app, client):
    @app.route("/test-navigation")
    def test_navigation():
        return render_template("base.html")

    with client.session_transaction() as session:
        session["user_id"] = 1
        session["role"] = "admin"
        session["full_name"] = "Admin"

    response = client.get("/test-navigation")

    assert response.status_code == 200
    assert b'aria-controls="primary-navigation"' in response.data
    assert b'aria-label="M\xe1\xbb\x9f menu \xc4\x91i\xe1\xbb\x81u h\xc6\xb0\xe1\xbb\x9bng"' in response.data
    assert response.data.count(b'href="/">') == 1
    assert b"> fix <" not in response.data
    assert b"mobile-nav.js" in response.data


def test_logged_out_page_does_not_render_sidebar_controls(client):
    response = client.get("/login")

    assert response.status_code == 200
    assert b"sidebar-toggle" not in response.data

ADMIN_ONLY_PAGES = [
    "/employees/",
    "/inventory/",
    "/reports/",
]

STAFF_ALLOWED_PAGES = [
    "/",
    "/products/",
    "/customers/",
    "/orders/",
]


def test_staff_cannot_open_admin_pages(client, login_staff):
    login_staff()

    for path in ADMIN_ONLY_PAGES:
        response = client.get(path)
        assert response.status_code == 302, path
        assert response.headers["Location"].endswith("/")


def test_staff_cannot_add_product(client, login_staff):
    login_staff()

    response = client.post(
        "/products/add",
        data={"name": "X", "price": "1"}
    )

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/")


def test_staff_can_use_sales_pages(client, login_staff):
    login_staff()

    for path in STAFF_ALLOWED_PAGES:
        response = client.get(path)
        assert response.status_code == 200, path


def test_staff_menu_hides_admin_links(client, login_staff):
    login_staff()

    response = client.get("/products/")

    assert response.status_code == 200

    sidebar = response.data.split(b"<main", 1)[0]
    assert b"/employees/" not in sidebar
    assert b"/inventory/" not in sidebar
    assert b"/reports/" not in sidebar


def test_admin_sees_admin_menu(client, login_admin):
    login_admin()

    response = client.get("/products/")

    assert response.status_code == 200

    sidebar = response.data.split(b"<main", 1)[0]
    assert b"/employees/" in sidebar
    assert b"/inventory/" in sidebar
    assert b"/reports/" in sidebar


def test_admin_can_open_admin_pages(client, login_admin):
    login_admin()

    for path in ADMIN_ONLY_PAGES:
        response = client.get(path)
        assert response.status_code == 200, path

from extensions import db
from models import Product


def test_products_page_requires_login(client):
    response = client.get("/products/")
    assert response.status_code == 302


def test_products_page_after_login(client, app):
    client.post(
        "/login",
        data={"username": "admin", "password": "Admin@123"}
    )

    with app.app_context():
        db.session.add(
            Product(name="Lục Trà", category="Trà", price=25000)
        )
        db.session.commit()

    response = client.get("/products/")
    assert response.status_code == 200
    assert "Lục Trà".encode("utf-8") in response.data
from extensions import db
from models import Product


def login(client):
    return client.post(
        "/login",
        data={
            "username": "admin",
            "password": "Admin@123"
        },
        follow_redirects=True
    )


def test_products_page_requires_login(client):
    response = client.get("/products/")
    assert response.status_code in (302, 401)


def test_products_page_after_login(client):
    login(client)
    response = client.get("/products/")
    assert response.status_code == 200


def test_search_product(client, app):
    login(client)

    with app.app_context():
        product = Product(
            name="Tra sua test",
            category="Tra sua",
            price=20000,
            description="San pham kiem thu"
        )
        db_session = Product.query.session
        db_session.add(product)
        db_session.commit()

    response = client.get("/products/?q=Tra sua")
    assert response.status_code == 200
    assert b"Tra sua test" in response.data


def test_add_product(client, app):
    login(client)

    response = client.post(
        "/products/add",
        data={
            "name": "Tra dao test",
            "category": "Tra trai cay",
            "price": "25000",
            "description": "San pham moi"
        }
    )

    assert response.status_code == 302

    with app.app_context():
        product = Product.query.filter_by(name="Tra dao test").first()
        assert product is not None
        assert product.price == 25000


def test_add_product_invalid_data(client, app):
    login(client)

    response = client.post(
        "/products/add",
        data={
            "name": "",
            "price": "20000"
        }
    )

    assert response.status_code == 200

    with app.app_context():
        product = Product.query.filter_by(name="").first()
        assert product is None


def test_edit_product(client, app):
    login(client)

    with app.app_context():
        product = Product(
            name="Tra sua cu",
            category="Tra sua",
            price=20000
        )
        db.session.add(product)
        db.session.commit()
        product_id = product.id

    response = client.post(
        f"/products/{product_id}/edit",
        data={
            "name": "Tra sua moi",
            "category": "Tra sua",
            "price": "30000",
            "description": "Da cap nhat"
        }
    )

    assert response.status_code == 302

    with app.app_context():
        updated = db.session.get(Product, product_id)
        assert updated.name == "Tra sua moi"
        assert updated.price == 30000


def test_delete_product(client, app):
    login(client)

    with app.app_context():
        product = Product(
            name="San pham can xoa",
            category="Tra sua",
            price=15000
        )
        db.session.add(product)
        db.session.commit()
        product_id = product.id

    response = client.post(f"/products/{product_id}/delete")

    assert response.status_code == 302

    with app.app_context():
        deleted = db.session.get(Product, product_id)
        assert deleted is None

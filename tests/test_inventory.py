from extensions import db
from models import Ingredient, StockMovement


def login(client):
    return client.post(
        "/login",
        data={
            "username": "admin",
            "password": "Admin@123"
        },
        follow_redirects=True
    )


def create_ingredient(app, name="Tra sua test", quantity=10):
    with app.app_context():
        ingredient = Ingredient(
            name=name,
            unit="kg",
            quantity=quantity,
            min_quantity=2
        )
        db.session.add(ingredient)
        db.session.commit()
        return ingredient.id


def test_inventory_requires_login(client):
    response = client.get("/inventory/")
    assert response.status_code in (302, 401)


def test_inventory_page_after_login(client):
    login(client)

    response = client.get("/inventory/")

    assert response.status_code == 200


def test_add_ingredient(client, app):
    login(client)

    response = client.post(
        "/inventory/ingredient",
        data={
            "name": "Tran chau test",
            "unit": "kg",
            "quantity": "10",
            "min_quantity": "2"
        }
    )

    assert response.status_code == 302

    with app.app_context():
        ingredient = Ingredient.query.filter_by(
            name="Tran chau test"
        ).first()

        assert ingredient is not None
        assert ingredient.quantity == 10
        assert ingredient.min_quantity == 2


def test_add_ingredient_invalid_quantity(client, app):
    login(client)

    response = client.post(
        "/inventory/ingredient",
        data={
            "name": "Sua tuoi test",
            "unit": "lit",
            "quantity": "-5",
            "min_quantity": "2"
        }
    )

    assert response.status_code == 302

    with app.app_context():
        ingredient = Ingredient.query.filter_by(
            name="Sua tuoi test"
        ).first()

        assert ingredient is None


def test_stock_in(client, app):
    login(client)
    ingredient_id = create_ingredient(app)

    response = client.post(
        "/inventory/movement",
        data={
            "ingredient_id": str(ingredient_id),
            "movement_type": "IN",
            "quantity": "5",
            "note": "Nhap kho test"
        }
    )

    assert response.status_code == 302

    with app.app_context():
        ingredient = db.session.get(Ingredient, ingredient_id)

        assert ingredient.quantity == 15

        movement = StockMovement.query.filter_by(
            ingredient_id=ingredient_id,
            movement_type="IN"
        ).first()

        assert movement is not None
        assert movement.quantity == 5


def test_stock_out(client, app):
    login(client)
    ingredient_id = create_ingredient(app)

    response = client.post(
        "/inventory/movement",
        data={
            "ingredient_id": str(ingredient_id),
            "movement_type": "OUT",
            "quantity": "3",
            "note": "Xuat kho test"
        }
    )

    assert response.status_code == 302

    with app.app_context():
        ingredient = db.session.get(Ingredient, ingredient_id)

        assert ingredient.quantity == 7


def test_stock_out_exceeding_quantity(client, app):
    login(client)
    ingredient_id = create_ingredient(app)

    response = client.post(
        "/inventory/movement",
        data={
            "ingredient_id": str(ingredient_id),
            "movement_type": "OUT",
            "quantity": "20",
            "note": "Xuat qua so luong"
        }
    )

    assert response.status_code == 302

    with app.app_context():
        ingredient = db.session.get(Ingredient, ingredient_id)

        assert ingredient.quantity == 10
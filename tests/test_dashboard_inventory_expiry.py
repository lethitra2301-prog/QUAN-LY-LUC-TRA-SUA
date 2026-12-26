from datetime import date, timedelta

import pytest

from app import create_app
from extensions import db
from models import Ingredient, IngredientBatch


@pytest.fixture
def dashboard_client():
    app = create_app({
        "TESTING": True,
        "SECRET_KEY": "test",
        "SQLALCHEMY_DATABASE_URI": "sqlite://",
        "SQLALCHEMY_TRACK_MODIFICATIONS": False,
    })

    with app.app_context():
        db.create_all()

        expiring_ingredient = Ingredient(
            name="Trà sắp hết hạn",
            unit="kg",
            quantity=3,
            min_quantity=0
        )
        expired_ingredient = Ingredient(
            name="Sữa đã hết hạn",
            unit="lít",
            quantity=2,
            min_quantity=0
        )
        db.session.add_all([expiring_ingredient, expired_ingredient])
        db.session.flush()

        db.session.add_all([
            IngredientBatch(
                batch_code="DASHBOARD-EXPIRING",
                ingredient_id=expiring_ingredient.id,
                received_quantity=3,
                remaining_quantity=3,
                expiry_date=date.today() + timedelta(days=2)
            ),
            IngredientBatch(
                batch_code="DASHBOARD-EXPIRED",
                ingredient_id=expired_ingredient.id,
                received_quantity=2,
                remaining_quantity=2,
                expiry_date=date.today() - timedelta(days=1)
            )
        ])
        db.session.commit()

    client = app.test_client()
    with client.session_transaction() as session:
        session["user_id"] = 1
        session["full_name"] = "Admin"
        session["role"] = "admin"

    yield client

    with app.app_context():
        db.session.remove()
        db.drop_all()


def test_dashboard_lists_expired_and_upcoming_batches(dashboard_client):
    response = dashboard_client.get("/")
    page = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "DASHBOARD-EXPIRING" in page
    assert "DASHBOARD-EXPIRED" in page
    assert "Trà sắp hết hạn" in page
    assert "Sữa đã hết hạn" in page
    assert "Sắp hết hạn" in page
    assert "Đã hết hạn" in page
    assert 'aria-label="2 thông báo chưa đọc"' in page
    assert 'class="db-logo-sticker"' in page
    assert page.index("Hạn sử dụng theo lô nguyên liệu") > page.index(
        "Nguyên liệu sắp hết"
    )

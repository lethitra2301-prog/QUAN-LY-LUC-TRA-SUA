
import io
from decimal import Decimal

import inventory as inventory_routes
from models import Supplier
from extensions import db
from models import (
    Ingredient,
    IngredientPriceHistory,
    ImportSlip,
    ImportSlipDetail,
    IngredientBatch,
    Product,
    ProductIngredient,
    StockMovement,
)
from models import ExportSlip, ExportSlipDetail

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
    page = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "Định mức nguyên liệu theo sản phẩm" in page
    assert '<span class="nav-icon" aria-hidden="true">🏠</span>' in page
    assert '<span class="nav-icon" aria-hidden="true">🧋</span>' in page
    assert '<span class="nav-icon" aria-hidden="true">👥</span>' in page
    assert '<span class="nav-icon" aria-hidden="true">👩‍🍳</span>' in page
    assert '<span class="nav-icon" aria-hidden="true">🛒</span>' in page
    assert '<span class="nav-icon" aria-hidden="true">🧾</span>' in page
    assert '<span class="nav-icon" aria-hidden="true">📦</span>' in page
    assert '<span class="nav-icon" aria-hidden="true">📊</span>' in page


def test_inventory_page_shows_import_supplier_and_hides_movement_form(
    client, app
):
    login(client)
    create_ingredient(app)

    with app.app_context():
        supplier = Supplier(
            name="Nha cung cap trang kho",
            phone="0901234567",
            address="Hue"
        )
        db.session.add(supplier)
        db.session.commit()

    response = client.get("/inventory/")
    page = response.get_data(as_text=True)

    assert response.status_code == 200
    assert 'name="supplier_id"' in page
    assert 'action="/inventory/movement"' not in page
    assert "Lịch sử phiếu nhập kho" in page
    assert "Lịch sử phiếu xuất kho" in page
    assert "Lịch sử kiểm kho" in page


def test_inventory_slip_tabs_group_each_create_form_with_its_history(client):
    login(client)

    response = client.get("/inventory/")
    page = response.get_data(as_text=True)

    assert response.status_code == 200
    assert 'data-inventory-tab="import" tabindex="0"' in page
    assert 'data-inventory-tab="export" tabindex="-1"' in page
    assert 'data-inventory-tab="stocktake" tabindex="-1"' in page
    assert 'data-inventory-panel="import" tabindex="0"' in page
    assert 'data-inventory-panel="export" tabindex="0" hidden' in page
    assert 'data-inventory-panel="stocktake" tabindex="0" hidden' in page


def test_adding_supplier_unlocks_import_slip_form(client, app):
    login(client)
    create_ingredient(app)

    response = client.get("/inventory/")
    page = response.get_data(as_text=True)

    assert 'action="/inventory/supplier"' in page
    assert 'details class="inv-edit" open' in page
    assert 'name="supplier_id"' not in page

    response = client.post(
        "/inventory/supplier",
        data={
            "name": "Nha cung cap moi",
            "phone": "0901234567",
            "address": "Hue"
        },
        follow_redirects=True
    )
    page = response.get_data(as_text=True)

    assert response.status_code == 200
    assert 'name="supplier_id"' in page
    assert "Chưa có nhà cung cấp đang hoạt động." not in page

    with app.app_context():
        supplier = Supplier.query.filter_by(
            name="Nha cung cap moi",
            active=True
        ).first()
        assert supplier is not None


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


def test_add_ingredient_uploads_and_displays_image(
    client, app, monkeypatch
):
    login(client)
    image_url = "https://images.example/tra-xanh.png"

    def save_image(image, folder):
        assert image.filename == "tra-xanh.png"
        assert folder == "ingredients"
        return image_url, "ingredients/tra-xanh"

    monkeypatch.setattr(
        inventory_routes,
        "save_image_to_cloudinary",
        save_image
    )

    response = client.post(
        "/inventory/ingredient",
        data={
            "name": "Tra xanh co anh",
            "unit": "kg",
            "quantity": "10",
            "min_quantity": "2",
            "image": (io.BytesIO(b"test image"), "tra-xanh.png")
        },
        content_type="multipart/form-data"
    )

    assert response.status_code == 302

    with app.app_context():
        ingredient = Ingredient.query.filter_by(
            name="Tra xanh co anh"
        ).one()
        assert ingredient.image_filename == image_url

    page = client.get("/inventory/").get_data(as_text=True)
    assert image_url in page


def test_add_ingredient_rejects_unsupported_image_type(client, app):
    login(client)

    response = client.post(
        "/inventory/ingredient",
        data={
            "name": "Tra xanh anh sai",
            "unit": "kg",
            "quantity": "0",
            "min_quantity": "0",
            "image": (io.BytesIO(b"not an image"), "tra-xanh.gif")
        },
        content_type="multipart/form-data",
        follow_redirects=True
    )

    assert "Chỉ chấp nhận ảnh JPG, JPEG, PNG hoặc WEBP." in response.get_data(
        as_text=True
    )
    with app.app_context():
        assert Ingredient.query.filter_by(name="Tra xanh anh sai").first() is None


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


def test_product_recipe_can_be_created_updated_and_deleted(client, app):
    login(client)
    with app.app_context():
        product = Product(name="Trà đào", price=25000)
        ingredient = Ingredient(name="Trà đen", unit="g", quantity=500)
        db.session.add_all([product, ingredient])
        db.session.commit()
        product_id = product.id
        ingredient_id = ingredient.id

    response = client.post(
        "/inventory/recipe",
        data={
            "product_id": str(product_id),
            "ingredient_id": str(ingredient_id),
            "quantity": "12.5",
        },
    )
    assert response.status_code == 302
    with app.app_context():
        recipe = ProductIngredient.query.one()
        recipe_id = recipe.id
        assert recipe.quantity == 12.5

    response = client.post(
        f"/inventory/recipe/{recipe_id}/edit",
        data={"quantity": "15"},
    )
    assert response.status_code == 302
    with app.app_context():
        assert db.session.get(ProductIngredient, recipe_id).quantity == 15

    response = client.post(f"/inventory/recipe/{recipe_id}/delete")
    assert response.status_code == 302
    with app.app_context():
        assert db.session.get(ProductIngredient, recipe_id) is None


def test_product_recipe_rejects_non_positive_quantity(client, app):
    login(client)
    with app.app_context():
        product = Product(name="Trà đào", price=25000)
        ingredient = Ingredient(name="Trà đen", unit="g", quantity=500)
        db.session.add_all([product, ingredient])
        db.session.commit()
        product_id = product.id
        ingredient_id = ingredient.id

    response = client.post(
        "/inventory/recipe",
        data={
            "product_id": str(product_id),
            "ingredient_id": str(ingredient_id),
            "quantity": "0",
        },
    )
    assert response.status_code == 302
    with app.app_context():
        assert ProductIngredient.query.count() == 0


def test_create_import_slip_with_multiple_ingredients(client, app):
    login(client)

    first_id = create_ingredient(
        app,
        name="Tran chau phieu nhap",
        quantity=10
    )
    second_id = create_ingredient(
        app,
        name="Sua tuoi phieu nhap",
        quantity=20
    )

    with app.app_context():
        supplier = Supplier(
            name="Nha cung cap kiem thu",
            phone="0901234567",
            address="Hue"
        )
        db.session.add(supplier)
        db.session.commit()
        supplier_id = supplier.id

    response = client.post(
        "/inventory/import-slip",
        data={
            "supplier_id": str(supplier_id),
            "ingredient_id": [str(first_id), str(second_id)],
            "quantity": ["5", "3"],
            "unit_price": ["12000", "25000"],
            "expiry_date": ["2027-12-31", "2027-12-31"],
            "note": "Nhap hang kiem thu"
        }
    )

    assert response.status_code == 302

    with app.app_context():
        first = db.session.get(Ingredient, first_id)
        second = db.session.get(Ingredient, second_id)

        assert first.quantity == 15
        assert second.quantity == 23

        slip = ImportSlip.query.one()

        assert slip.total_amount == Decimal("135000.00")
        assert slip.note == "Nhap hang kiem thu"

        details = ImportSlipDetail.query.filter_by(
            import_slip_id=slip.id
        ).order_by(ImportSlipDetail.id).all()

        assert len(details) == 2

        assert details[0].quantity == 5
        assert details[0].unit_price == Decimal("12000.00")
        assert details[0].line_total == Decimal("60000.00")

        assert details[1].quantity == 3
        assert details[1].unit_price == Decimal("25000.00")
        assert details[1].line_total == Decimal("75000.00")

        histories = IngredientPriceHistory.query.filter_by(
            import_slip_id=slip.id
        ).all()

        assert len(histories) == 2

        movements = StockMovement.query.filter_by(
            movement_type="IN"
        ).all()

        assert len(movements) == 2

        batches = IngredientBatch.query.filter(
            IngredientBatch.ingredient_id.in_(
                [first_id, second_id]
            )
        ).all()

        assert len(batches) == 2
        assert all(batch.remaining_quantity > 0 for batch in batches)
        assert all(
            str(batch.expiry_date) == "2027-12-31"
            for batch in batches
        )
    

def test_create_import_slip_rejects_invalid_price(client, app):
    login(client)

    ingredient_id = create_ingredient(
        app,
        name="Nguyen lieu gia loi",
        quantity=10
    )

    response = client.post(
        "/inventory/import-slip",
        data={
            "ingredient_id": [str(ingredient_id)],
            "quantity": ["5"],
            "unit_price": ["-100"],
            "expiry_date": ["2027-12-31"],
            "note": "Kiem tra gia khong hop le"
        }
    )
    assert response.status_code == 302

    with app.app_context():
        ingredient = db.session.get(Ingredient, ingredient_id)

        assert ingredient.quantity == 10
        assert ImportSlip.query.count() == 0
        assert ImportSlipDetail.query.count() == 0
        assert IngredientPriceHistory.query.count() == 0
        assert IngredientBatch.query.count() == 0

def test_create_export_slip_with_multiple_ingredients(client, app):
    login(client)

    first_id = create_ingredient(
        app, name="Tra den phieu xuat", quantity=10
    )
    second_id = create_ingredient(
        app, name="Sua tuoi phieu xuat", quantity=20
    )

    response = client.post(
        "/inventory/export-slip",
        data={
            "reason": "Xuat nguyen lieu pha che",
            "ingredient_id": [str(first_id), str(second_id)],
            "quantity": ["3", "5"],
            "note": "Xuat ca sang"
        }
    )

    assert response.status_code == 302

    with app.app_context():
        assert db.session.get(Ingredient, first_id).quantity == 7
        assert db.session.get(Ingredient, second_id).quantity == 15

        slip = ExportSlip.query.one()

        assert slip.slip_code.startswith("PX-")
        assert slip.reason == "Xuat nguyen lieu pha che"

        details = ExportSlipDetail.query.filter_by(
            export_slip_id=slip.id
        ).all()

        assert len(details) == 2

        movements = StockMovement.query.filter_by(
            movement_type="OUT"
        ).all()

        assert len(movements) == 2


def test_export_slip_rejects_insufficient_stock_without_partial_deduction(
    client, app
):
    login(client)

    first_id = create_ingredient(
        app, name="Tra du ton", quantity=10
    )
    second_id = create_ingredient(
        app, name="Sua thieu ton", quantity=2
    )

    response = client.post(
        "/inventory/export-slip",
        data={
            "reason": "Kiem tra ton kho",
            "ingredient_id": [str(first_id), str(second_id)],
            "quantity": ["5", "10"]
        }
    )

    assert response.status_code == 302

    with app.app_context():
        assert db.session.get(Ingredient, first_id).quantity == 10
        assert db.session.get(Ingredient, second_id).quantity == 2

        assert ExportSlip.query.count() == 0
        assert ExportSlipDetail.query.count() == 0
        assert StockMovement.query.filter_by(
            movement_type="OUT"
        ).count() == 0


def test_export_slip_requires_reason(client, app):
    login(client)

    ingredient_id = create_ingredient(
        app, name="Tra thieu ly do", quantity=10
    )

    response = client.post(
        "/inventory/export-slip",
        data={
            "ingredient_id": [str(ingredient_id)],
            "quantity": ["3"]
        }
    )

    assert response.status_code == 302

    with app.app_context():
        assert db.session.get(Ingredient, ingredient_id).quantity == 10
        assert ExportSlip.query.count() == 0
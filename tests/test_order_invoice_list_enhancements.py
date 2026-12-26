from datetime import date, datetime, timedelta

import pytest
from flask import Flask

import invoices as invoice_module
from extensions import db
from invoices import invoice_bp
from models import (
    Coupon, Customer, Ingredient, Invoice, Order, OrderDetails,
    OrderIngredientMovement, OrderItem, Product, ProductIngredient,
    SalesAuditLog
)
from orders import orders_bp
from notifications import notifications_bp


@pytest.fixture
def sales_client():
    app = Flask(
        __name__,
        template_folder="../templates",
        static_folder="../static",
    )
    app.config.update(
        TESTING=True,
        SECRET_KEY="test",
        SQLALCHEMY_DATABASE_URI="sqlite://",
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
    )
    db.init_app(app)
    app.add_template_global(
        lambda image_value, folder="products": (
            f"/static/uploads/{folder}/{image_value}" if image_value else ""
        ),
        name="image_url",
    )
    app.register_blueprint(orders_bp)
    app.register_blueprint(invoice_bp)
    app.register_blueprint(notifications_bp)

    def stub():
        return ""

    for index, endpoint in enumerate((
        "index",
        "products.index",
        "customers.index",
        "employees.index",
        "accounts.index",
        "shifts.index",
        "shifts.my_attendance",
        "inventory.index",
        "reports.index",
        "auth.logout",
        "member1_auth.logout",
    )):
        app.add_url_rule(
            f"/test-stub/{index}",
            endpoint=endpoint,
            view_func=stub,
        )

    with app.app_context():
        db.create_all()
        customer = Customer(name="Khách thử", phone="0900000000")
        product = Product(
            name="Trà sữa thử",
            category="Trà sữa",
            price=30000,
            active=True,
        )
        first_order = Order(
            customer=customer,
            total=100000,
            status="Hoàn thành",
            created_at=datetime(2024, 1, 1, 10, 0),
        )
        second_order = Order(
            customer=customer,
            total=80000,
            status="Chờ xử lý",
            created_at=datetime(2024, 1, 2, 10, 0),
        )
        third_order = Order(
            customer=customer,
            total=50000,
            status="Đang chuẩn bị",
            created_at=datetime(2024, 1, 3, 10, 0),
        )
        db.session.add_all([
            customer, product, first_order, second_order, third_order
        ])
        db.session.flush()

        db.session.add_all([
            Invoice(
                invoice_code="HD000001",
                order=first_order,
                subtotal=100000,
                discount_amount=0,
                total_amount=100000,
                payment_method="cash",
                payment_status="unpaid",
                issued_at=datetime(2024, 1, 1, 23, 0),
            ),
            Invoice(
                invoice_code="HD000002",
                order=second_order,
                subtotal=80000,
                discount_amount=5000,
                total_amount=75000,
                payment_method="transfer",
                payment_status="paid",
                issued_at=datetime(2024, 1, 2, 23, 59),
            ),
        ])
        db.session.commit()

    client = app.test_client()
    with client.session_transaction() as session:
        session["user_id"] = 1
        session["role"] = "admin"

    yield client

    with app.app_context():
        db.session.remove()
        db.drop_all()


def test_order_list_shows_invoice_and_payment_status(sales_client):
    response = sales_client.get("/orders/")

    assert response.status_code == 200
    page = response.get_data(as_text=True)
    assert "Đã thanh toán" in page
    assert "Chưa thanh toán" in page
    assert "Chưa lập hóa đơn" in page


def test_order_and_invoice_pages_show_product_images(sales_client):
    with sales_client.application.app_context():
        product = Product.query.filter_by(name="Trà sữa thử").one()
        product.image_filename = "test-product.jpg"
        order = db.session.get(Order, 1)
        db.session.add(OrderItem(
            order=order,
            product=product,
            quantity=1,
            unit_price=product.price,
        ))
        db.session.commit()

    image_url = "/static/uploads/products/test-product.jpg"
    for path in ("/orders/", "/orders/1", "/invoices/", "/invoices/1"):
        response = sales_client.get(path)

        assert response.status_code == 200, path
        assert image_url in response.get_data(as_text=True), path


def test_invoice_date_filter_includes_the_entire_end_date(sales_client):
    response = sales_client.get(
        "/invoices/?from_date=2024-01-02&to_date=2024-01-02"
    )

    assert response.status_code == 200
    page = response.get_data(as_text=True)
    assert "HD000001" in page
    assert "HD000002" not in page


def test_invoice_list_shows_issued_at_in_vietnam_time(sales_client):
    response = sales_client.get("/invoices/")

    assert response.status_code == 200
    page = response.get_data(as_text=True)
    assert "02/01/2024" in page
    assert "06:00" in page
    assert "03/01/2024" in page
    assert "06:59" in page

    detail_response = sales_client.get("/invoices/1")
    assert detail_response.status_code == 200
    assert "02/01/2024 06:00" in detail_response.get_data(as_text=True)


def test_invoice_csv_export_respects_date_and_payment_filters(sales_client):
    response = sales_client.get(
        "/invoices/export?from_date=2024-01-03&to_date=2024-01-03"
        "&status=paid"
    )

    assert response.status_code == 200
    assert response.mimetype == "text/csv"
    assert "attachment; filename=danhsach_hoadon.csv" in response.headers[
        "Content-Disposition"
    ]
    csv_text = response.get_data(as_text=True)
    assert csv_text.startswith("\ufeff")
    assert "HD000002" in csv_text
    assert "03/01/2024 06:59" in csv_text
    assert "Đã thanh toán" in csv_text
    assert "HD000001" not in csv_text


def test_order_search_finds_customer_by_numeric_phone(sales_client):
    response = sales_client.get("/orders/?keyword=0900000000")

    assert response.status_code == 200
    assert "Khách thử" in response.get_data(as_text=True)


def test_order_sort_by_total_is_available(sales_client):
    response = sales_client.get("/orders/?sort=total_desc")

    assert response.status_code == 200
    page = response.get_data(as_text=True)
    assert page.index("#1") < page.index("#2") < page.index("#3")


def test_order_and_coupon_pages_render(sales_client):
    for path in (
        "/orders/add",
        "/orders/1",
        "/orders/coupons",
        "/orders/coupons/add",
    ):
        response = sales_client.get(path)
        assert response.status_code == 200, path


def test_order_detail_allows_selecting_every_status(sales_client):
    response = sales_client.get("/orders/2")

    assert response.status_code == 200
    page = response.get_data(as_text=True)
    status_select = page.split('<select name="status" id="status">', 1)[1]
    status_select = status_select.split("</select>", 1)[0]
    assert 'value="Chờ xử lý"' in status_select
    assert 'value="Đã xác nhận"' in status_select
    assert 'value="Đã hủy"' in status_select
    assert 'value="Hoàn thành"' in status_select
    assert "disabled" not in status_select
    assert "tồn kho và hóa đơn sẽ được cập nhật theo trạng thái" in page


def test_coupon_applies_to_order_and_is_copied_to_invoice(sales_client):
    client = sales_client
    with client.application.app_context():
        product = Product.query.filter_by(name="Trà sữa thử").one()
        customer = Customer.query.filter_by(name="Khách thử").one()

    response = client.post(
        "/orders/coupons/add",
        data={
            "code": "TEA10",
            "description": "Giảm 10 phần trăm",
            "discount_type": "percent",
            "discount_value": "10",
            "min_order_total": "50000",
            "starts_on": (date.today() - timedelta(days=1)).isoformat(),
            "expires_on": (date.today() + timedelta(days=7)).isoformat(),
            "usage_limit": "1",
            "active": "on",
        },
    )
    assert response.status_code == 302

    response = client.post(
        "/orders/add",
        data={
            "customer_id": str(customer.id),
            "employee_id": "",
            "delivery_address": "12 Đường Trà",
            "payment_method": "transfer",
            "coupon_code": "tea10",
            "product_id": [str(product.id)],
            f"quantity_{product.id}": "2",
        },
    )
    assert response.status_code == 302

    with client.application.app_context():
        order = Order.query.order_by(Order.id.desc()).first()
        order_id = order.id
        assert order.total == 54000
        assert order.subtotal == 60000
        assert order.discount_amount == 6000
        assert order.details.coupon_code == "TEA10"
        assert order.delivery_address == "12 Đường Trà"
        assert order.payment_method == "transfer"
        audit = SalesAuditLog.query.filter_by(
            entity_type="order",
            entity_id=order_id,
            action="created",
        ).one()
        assert audit.actor_user_id == 1
        assert '"total": 54000' in audit.details_json

    response = client.post(f"/invoices/create/{order_id}")
    assert response.status_code == 302

    with client.application.app_context():
        invoice = Invoice.query.filter_by(order_id=order_id).one()
        assert invoice.subtotal == 60000
        assert invoice.discount_amount == 6000
        assert invoice.total_amount == 54000
        assert invoice.payment_method == "transfer"
        assert SalesAuditLog.query.filter_by(
            entity_type="invoice",
            entity_id=invoice.id,
            action="created",
        ).count() == 1


def test_guest_order_contact_is_saved_searched_and_shown_on_invoice(
    sales_client,
):
    client = sales_client
    with client.application.app_context():
        product = Product.query.filter_by(name="Trà sữa thử").one()
        product_id = product.id

    response = client.post(
        "/orders/add",
        data={
            "customer_id": "",
            "guest_name": "Nguyễn Khách Lẻ",
            "guest_phone": "0901234567",
            "employee_id": "",
            "delivery_address": "12 Đường Trà",
            "payment_method": "cash",
            "coupon_code": "",
            "product_id": [str(product_id)],
            f"quantity_{product_id}": "1",
        },
    )
    assert response.status_code == 302

    with client.application.app_context():
        order = Order.query.order_by(Order.id.desc()).first()
        order_id = order.id
        assert order.details.guest_name == "Nguyễn Khách Lẻ"
        assert order.details.guest_phone == "0901234567"
        assert order.customer_display_name == "Nguyễn Khách Lẻ"
        assert order.customer_display_phone == "0901234567"

    response = client.get("/orders/?keyword=0901234567")
    assert "Nguyễn Khách Lẻ" in response.get_data(as_text=True)

    response = client.get(f"/orders/{order_id}")
    assert "0901234567" in response.get_data(as_text=True)

    response = client.post(f"/invoices/create/{order_id}")
    assert response.status_code == 302
    with client.application.app_context():
        invoice_id = Invoice.query.filter_by(order_id=order_id).one().id

    response = client.get(f"/invoices/{invoice_id}")
    page = response.get_data(as_text=True)
    assert "Nguyễn Khách Lẻ" in page
    assert "0901234567" in page

    response = client.get("/invoices/export")
    csv_text = response.get_data(as_text=True)
    assert "Nguyễn Khách Lẻ" in csv_text
    assert "0901234567" in csv_text


def test_guest_order_requires_name_and_phone(sales_client):
    client = sales_client
    with client.application.app_context():
        product = Product.query.filter_by(name="Trà sữa thử").one()
        product_id = product.id
        order_count = Order.query.count()

    response = client.post(
        "/orders/add",
        data={
            "customer_id": "",
            "guest_name": "",
            "guest_phone": "",
            "employee_id": "",
            "delivery_address": "",
            "payment_method": "cash",
            "coupon_code": "",
            "product_id": [str(product_id)],
            f"quantity_{product_id}": "1",
        },
    )
    assert response.status_code == 302
    with client.application.app_context():
        assert Order.query.count() == order_count


def test_order_item_customization_is_saved_and_rendered_in_invoice(
    sales_client,
):
    client = sales_client
    with client.application.app_context():
        product = Product.query.filter_by(name="Trà sữa thử").one()
        customer = Customer.query.filter_by(name="Khách thử").one()
        product_id = product.id
        customer_id = customer.id

    response = client.post(
        "/orders/add",
        data={
            "customer_id": str(customer_id),
            "employee_id": "",
            "delivery_address": "",
            "payment_method": "cash",
            "coupon_code": "",
            "product_id": [str(product_id)],
            f"quantity_{product_id}": "2",
            f"customization_{product_id}": "Ít đường, 50% đá, thêm trân châu",
        },
    )
    assert response.status_code == 302
    with client.application.app_context():
        order = Order.query.order_by(Order.id.desc()).first()
        order_id = order.id
        assert order.items[0].customization == (
            "Ít đường, 50% đá, thêm trân châu"
        )

    response = client.get(f"/orders/{order_id}")
    assert "Ít đường, 50% đá, thêm trân châu" in (
        response.get_data(as_text=True)
    )

    response = client.post(f"/invoices/create/{order_id}")
    assert response.status_code == 302
    with client.application.app_context():
        invoice_id = Invoice.query.filter_by(order_id=order_id).one().id

    response = client.get(f"/invoices/{invoice_id}")
    assert "Ít đường, 50% đá, thêm trân châu" in (
        response.get_data(as_text=True)
    )
    response = client.get(f"/invoices/{invoice_id}/pdf")
    assert response.status_code == 200
    assert response.mimetype == "application/pdf"


def test_order_item_customization_rejects_text_over_limit(sales_client):
    client = sales_client
    with client.application.app_context():
        product = Product.query.filter_by(name="Trà sữa thử").one()
        customer = Customer.query.filter_by(name="Khách thử").one()
        product_id = product.id
        customer_id = customer.id
        order_count = Order.query.count()

    response = client.post(
        "/orders/add",
        data={
            "customer_id": str(customer_id),
            "employee_id": "",
            "delivery_address": "",
            "payment_method": "cash",
            "coupon_code": "",
            "product_id": [str(product_id)],
            f"quantity_{product_id}": "1",
            f"customization_{product_id}": "x" * 256,
        },
    )
    assert response.status_code == 302
    with client.application.app_context():
        assert Order.query.count() == order_count


def test_pending_order_can_be_edited_and_processed_order_cannot(sales_client):
    client = sales_client
    with client.application.app_context():
        customer = Customer.query.filter_by(name="Khách thử").one()
        product = Product.query.filter_by(name="Trà sữa thử").one()
        order = Order(
            customer=customer,
            total=30000,
            status="Chờ xác nhận",
            details=OrderDetails(subtotal=30000),
        )
        db.session.add(order)
        db.session.flush()
        order_id = order.id
        product_id = product.id
        db.session.commit()

    response = client.post(
        f"/orders/{order_id}/edit",
        data={
            "customer_id": "",
            "guest_name": "Khách sửa",
            "guest_phone": "0900000001",
            "employee_id": "",
            "delivery_address": "Địa chỉ mới",
            "payment_method": "cash",
            "coupon_code": "",
            "product_id": [str(product_id)],
            f"quantity_{product_id}": "2",
            f"customization_{product_id}": "ít đá",
        },
    )
    assert response.status_code == 302
    with client.application.app_context():
        order = db.session.get(Order, order_id)
        assert order.total == 60000
        assert order.delivery_address == "Địa chỉ mới"
        assert order.items[0].customization == "ít đá"

        order.status = "Đã xác nhận"
        db.session.commit()

    response = client.get(f"/orders/{order_id}/edit")
    assert response.status_code == 302


def test_order_status_rejects_unknown_status_and_requires_cancel_reason(
    sales_client,
):
    client = sales_client
    with client.application.app_context():
        order = Order.query.filter_by(status="Đang chuẩn bị").one()
        order_id = order.id

    response = client.post(
        f"/orders/{order_id}/status",
        data={"status": "Trạng thái không hợp lệ"},
    )
    assert response.status_code == 302
    with client.application.app_context():
        order = db.session.get(Order, order_id)
        assert order.status == "Đang chuẩn bị"

    response = client.post(
        f"/orders/{order_id}/status",
        data={"status": "Đã hủy", "cancel_reason": "Khách đổi ý"},
    )
    assert response.status_code == 302
    with client.application.app_context():
        order = db.session.get(Order, order_id)
        assert order.status == "Đã hủy"
        assert order.details.cancel_reason == "Khách đổi ý"
        assert SalesAuditLog.query.filter_by(
            entity_type="order",
            entity_id=order_id,
            action="status_changed",
        ).count() == 1


def test_staff_can_process_but_cannot_edit_or_cancel_orders(sales_client):
    client = sales_client
    with client.application.app_context():
        order = Order.query.filter_by(status="Chờ xử lý").one()
        order_id = order.id

    with client.session_transaction() as session:
        session["role"] = "staff"

    response = client.get(f"/orders/{order_id}/edit")
    assert response.status_code == 302

    response = client.post(
        f"/orders/{order_id}/status",
        data={"status": "Đã xác nhận"},
    )
    assert response.status_code == 302
    with client.application.app_context():
        assert db.session.get(Order, order_id).status == "Đã xác nhận"

    response = client.post(
        f"/orders/{order_id}/status",
        data={"status": "Đã hủy", "cancel_reason": "Khách đổi ý"},
    )
    assert response.status_code == 302
    with client.application.app_context():
        assert db.session.get(Order, order_id).status == "Đã xác nhận"


def test_staff_cannot_reopen_cancelled_order(sales_client):
    client = sales_client
    with client.application.app_context():
        order = Order(
            total=30000,
            status="Đã hủy",
            details=OrderDetails(
                subtotal=30000,
                cancel_reason="Khách đổi ý",
            ),
        )
        db.session.add(order)
        db.session.commit()
        order_id = order.id

    with client.session_transaction() as session:
        session["role"] = "staff"

    response = client.get(f"/orders/{order_id}")
    assert response.status_code == 200
    assert "Chỉ quản trị viên mới được mở lại đơn hàng đã hủy." in (
        response.get_data(as_text=True)
    )

    response = client.post(
        f"/orders/{order_id}/status",
        data={"status": "Chờ xác nhận"},
    )
    assert response.status_code == 302
    with client.application.app_context():
        assert db.session.get(Order, order_id).status == "Đã hủy"


def _create_order_for_stock_test(client, stock_quantity, recipe_quantity=None):
    with client.application.app_context():
        customer = Customer.query.filter_by(name="Khách thử").one()
        product = Product.query.filter_by(name="Trà sữa thử").one()
        ingredient = Ingredient(
            name="Trà đen kiểm thử",
            unit="g",
            quantity=stock_quantity,
        )
        order = Order(
            customer=customer,
            total=30000,
            status="Đã xác nhận",
            details=OrderDetails(subtotal=30000),
        )
        db.session.add_all([ingredient, order])
        db.session.flush()
        db.session.add(OrderItem(
            order_id=order.id,
            product_id=product.id,
            quantity=2,
            unit_price=15000,
        ))
        if recipe_quantity is not None:
            db.session.add(ProductIngredient(
                product_id=product.id,
                ingredient_id=ingredient.id,
                quantity=recipe_quantity,
            ))
        db.session.commit()
        return order.id, ingredient.id


def test_status_change_can_skip_stages_and_reconciles_inventory(sales_client):
    order_id, ingredient_id = _create_order_for_stock_test(
        sales_client,
        stock_quantity=10,
        recipe_quantity=0.25,
    )

    response = sales_client.post(
        f"/orders/{order_id}/status",
        data={"status": "Hoàn thành"},
    )
    assert response.status_code == 302
    with sales_client.application.app_context():
        assert db.session.get(Order, order_id).status == "Hoàn thành"
        assert db.session.get(Ingredient, ingredient_id).quantity == 9.5
        assert OrderIngredientMovement.query.filter_by(
            order_id=order_id,
            movement_type="OUT",
        ).one().quantity == 0.5

    response = sales_client.post(
        f"/orders/{order_id}/status",
        data={"status": "Chờ xác nhận"},
    )
    assert response.status_code == 302
    with sales_client.application.app_context():
        assert db.session.get(Order, order_id).status == "Chờ xác nhận"
        assert db.session.get(Ingredient, ingredient_id).quantity == 10

    response = sales_client.post(
        f"/orders/{order_id}/status",
        data={"status": "Đang giao hàng"},
    )
    assert response.status_code == 302
    with sales_client.application.app_context():
        assert db.session.get(Order, order_id).status == "Đang giao hàng"
        assert db.session.get(Ingredient, ingredient_id).quantity == 9.5
        assert OrderIngredientMovement.query.filter_by(
            order_id=order_id,
            movement_type="OUT",
        ).count() == 2


def test_reopening_cancelled_order_reopens_invoice_and_deducts_stock(
    sales_client,
):
    order_id, ingredient_id = _create_order_for_stock_test(
        sales_client,
        stock_quantity=10,
        recipe_quantity=0.25,
    )
    with sales_client.application.app_context():
        order = db.session.get(Order, order_id)
        db.session.add(Invoice(
            invoice_code="HD-REOPEN",
            order=order,
            subtotal=30000,
            total_amount=30000,
            payment_method="cash",
            payment_status="unpaid",
        ))
        db.session.commit()

    response = sales_client.post(
        f"/orders/{order_id}/status",
        data={"status": "Đã hủy", "cancel_reason": "Khách đổi ý"},
    )
    assert response.status_code == 302

    response = sales_client.post(
        f"/orders/{order_id}/status",
        data={"status": "Hoàn thành"},
    )
    assert response.status_code == 302
    with sales_client.application.app_context():
        order = db.session.get(Order, order_id)
        assert order.status == "Hoàn thành"
        assert order.details.cancel_reason is None
        assert order.invoice.payment_status == "unpaid"
        assert any(
            transaction.transaction_type == "cancellation"
            for transaction in order.invoice.transactions
        )
        assert db.session.get(Ingredient, ingredient_id).quantity == 9.5


def test_processing_order_requires_product_recipe(sales_client):
    order_id, ingredient_id = _create_order_for_stock_test(
        sales_client,
        stock_quantity=10,
    )

    response = sales_client.post(
        f"/orders/{order_id}/status",
        data={"status": "Đang xử lý"},
        follow_redirects=True,
    )

    assert "chưa được cấu hình định mức" in response.get_data(as_text=True)
    with sales_client.application.app_context():
        assert db.session.get(Order, order_id).status == "Đã xác nhận"
        assert db.session.get(Ingredient, ingredient_id).quantity == 10
        assert OrderIngredientMovement.query.filter_by(
            order_id=order_id
        ).count() == 0


def test_processing_order_checks_stock_before_deducting(sales_client):
    order_id, ingredient_id = _create_order_for_stock_test(
        sales_client,
        stock_quantity=1,
        recipe_quantity=1,
    )

    response = sales_client.post(
        f"/orders/{order_id}/status",
        data={"status": "Đang xử lý"},
        follow_redirects=True,
    )

    assert "Không đủ Trà đen kiểm thử" in response.get_data(as_text=True)
    with sales_client.application.app_context():
        assert db.session.get(Order, order_id).status == "Đã xác nhận"
        assert db.session.get(Ingredient, ingredient_id).quantity == 1
        assert OrderIngredientMovement.query.filter_by(
            order_id=order_id
        ).count() == 0


def test_processing_order_deducts_stock_and_cancellation_restores_it(
    sales_client,
):
    order_id, ingredient_id = _create_order_for_stock_test(
        sales_client,
        stock_quantity=10,
        recipe_quantity=0.25,
    )

    response = sales_client.post(
        f"/orders/{order_id}/status",
        data={"status": "Đang xử lý"},
    )
    assert response.status_code == 302
    with sales_client.application.app_context():
        assert db.session.get(Ingredient, ingredient_id).quantity == 9.5
        deduction = OrderIngredientMovement.query.filter_by(
            order_id=order_id,
            movement_type="OUT",
        ).one()
        assert deduction.quantity == 0.5

    response = sales_client.post(
        f"/orders/{order_id}/status",
        data={"status": "Đã hủy", "cancel_reason": "Khách đổi ý"},
    )
    assert response.status_code == 302
    with sales_client.application.app_context():
        assert db.session.get(Order, order_id).status == "Đã hủy"
        assert db.session.get(Ingredient, ingredient_id).quantity == 10
        assert OrderIngredientMovement.query.filter_by(
            order_id=order_id,
            movement_type="IN",
        ).one().quantity == 0.5


def test_partial_payment_and_refund_update_invoice_balance(sales_client):
    client = sales_client

    response = client.post(
        "/invoices/1/pay",
        data={"amount": "30000", "payment_method": "card"},
    )
    assert response.status_code == 302
    with client.application.app_context():
        invoice = db.session.get(Invoice, 1)
        assert invoice.payment_status == "partial"
        assert invoice.net_paid == 30000
        assert invoice.balance_due == 70000
        assert SalesAuditLog.query.filter_by(
            entity_type="invoice",
            entity_id=1,
            action="payment_recorded",
        ).count() == 1

    response = client.post(
        "/invoices/1/pay",
        data={"amount": "70000", "payment_method": "card"},
    )
    assert response.status_code == 302
    with client.application.app_context():
        invoice = db.session.get(Invoice, 1)
        assert invoice.payment_status == "paid"
        assert invoice.balance_due == 0

    response = client.post(
        "/invoices/1/refund",
        data={"amount": "10000", "reason": "Hoàn một phần"},
    )
    assert response.status_code == 302
    with client.application.app_context():
        invoice = db.session.get(Invoice, 1)
        assert invoice.payment_status == "partial"
        assert invoice.net_paid == 90000
        assert invoice.balance_due == 10000


def test_payment_cannot_exceed_invoice_balance(sales_client):
    response = sales_client.post(
        "/invoices/1/pay",
        data={"amount": "100001", "payment_method": "cash"},
    )

    assert response.status_code == 302
    with sales_client.application.app_context():
        invoice = db.session.get(Invoice, 1)
        assert invoice.payment_status == "unpaid"
        assert invoice.transactions == []


def test_refunding_legacy_paid_invoice_preserves_payment_balance(sales_client):
    client = sales_client

    response = client.post(
        "/invoices/2/refund",
        data={"amount": "5000", "reason": "Hoàn một phần"},
    )
    assert response.status_code == 302
    with client.application.app_context():
        invoice = db.session.get(Invoice, 2)
        assert invoice.payment_status == "partial"
        assert invoice.amount_paid == 75000
        assert invoice.net_paid == 70000
        assert invoice.balance_due == 5000

    response = client.post(
        "/invoices/2/pay",
        data={"amount": "5000", "payment_method": "cash"},
    )
    assert response.status_code == 302
    with client.application.app_context():
        invoice = db.session.get(Invoice, 2)
        assert invoice.payment_status == "paid"
        assert invoice.amount_paid == 80000
        assert invoice.net_paid == 75000
        assert invoice.balance_due == 0


def test_invoice_can_be_downloaded_as_pdf(sales_client):
    response = sales_client.get("/invoices/1/pdf")

    assert response.status_code == 200
    assert response.mimetype == "application/pdf"
    assert response.data.startswith(b"%PDF-")


def test_invoice_email_attaches_pdf_and_records_audit(
    sales_client,
    monkeypatch,
):
    with sales_client.application.app_context():
        customer = Customer.query.filter_by(name="Khách thử").one()
        customer.email = "customer@example.test"
        db.session.commit()

    monkeypatch.setenv("SMTP_HOST", "smtp.example.test")
    monkeypatch.setenv("SMTP_PORT", "587")
    monkeypatch.setenv("SMTP_FROM", "shop@example.test")
    monkeypatch.setenv("SMTP_USERNAME", "shop")
    monkeypatch.setenv("SMTP_PASSWORD", "test-password")
    monkeypatch.setenv("SMTP_USE_TLS", "true")
    sent_messages = []

    class FakeSMTP:
        def __init__(self, host, port, timeout):
            assert host == "smtp.example.test"
            assert port == 587
            assert timeout == 20

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            return False

        def starttls(self, context):
            assert context is not None

        def login(self, username, password):
            assert username == "shop"
            assert password == "test-password"

        def send_message(self, message):
            sent_messages.append(message)

    monkeypatch.setattr(invoice_module.smtplib, "SMTP", FakeSMTP)
    response = sales_client.post("/invoices/1/email")

    assert response.status_code == 302
    assert len(sent_messages) == 1
    message = sent_messages[0]
    assert message["To"] == "customer@example.test"
    attachments = list(message.iter_attachments())
    assert len(attachments) == 1
    assert attachments[0].get_filename() == "HD000001.pdf"
    assert attachments[0].get_content().startswith(b"%PDF-")
    with sales_client.application.app_context():
        assert SalesAuditLog.query.filter_by(
            entity_type="invoice",
            entity_id=1,
            action="emailed",
        ).count() == 1


def test_invoice_email_requires_customer_email(sales_client):
    response = sales_client.post("/invoices/1/email")

    assert response.status_code == 302
    with sales_client.application.app_context():
        assert SalesAuditLog.query.filter_by(
            entity_type="invoice",
            entity_id=1,
            action="emailed",
        ).count() == 0


def test_invoice_email_reports_missing_smtp_configuration(
    sales_client,
    monkeypatch,
):
    with sales_client.application.app_context():
        customer = Customer.query.filter_by(name="Khách thử").one()
        customer.email = "customer@example.test"
        db.session.commit()
    monkeypatch.delenv("SMTP_HOST", raising=False)
    monkeypatch.delenv("SMTP_FROM", raising=False)

    response = sales_client.post(
        "/invoices/1/email",
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert "Chưa cấu hình SMTP_HOST và SMTP_FROM" in response.get_data(
        as_text=True
    )
    with sales_client.application.app_context():
        assert SalesAuditLog.query.filter_by(
            entity_type="invoice",
            entity_id=1,
            action="emailed",
        ).count() == 0


def test_invoice_detail_renders_payment_controls(sales_client):
    response = sales_client.get("/invoices/1")

    assert response.status_code == 200
    page = response.get_data(as_text=True)
    assert "Lịch sử thanh toán" in page
    assert "Ghi nhận thanh toán" in page


def test_cancelling_zero_value_order_cancels_its_invoice(sales_client):
    with sales_client.application.app_context():
        customer = Customer.query.filter_by(name="Khách thử").one()
        order = Order(
            customer=customer,
            total=0,
            status="Chờ xác nhận",
            details=OrderDetails(subtotal=0),
        )
        invoice = Invoice(
            invoice_code="HD000003",
            order=order,
            total_amount=0,
            payment_status="paid",
        )
        db.session.add_all([order, invoice])
        db.session.commit()
        order_id = order.id
        invoice_id = invoice.id

    response = sales_client.post(
        f"/orders/{order_id}/status",
        data={"status": "Đã hủy", "cancel_reason": "Đơn thử"},
    )
    assert response.status_code == 302
    with sales_client.application.app_context():
        invoice = db.session.get(Invoice, invoice_id)
        assert invoice.payment_status == "cancelled"
        assert invoice.transactions[0].transaction_type == "cancellation"


def test_expired_coupon_is_rejected_when_creating_order(sales_client):
    with sales_client.application.app_context():
        coupon = Coupon(
            code="EXPIRED",
            discount_type="fixed",
            discount_value=5000,
            expires_on=date.today() - timedelta(days=1),
        )
        db.session.add(coupon)
        db.session.commit()
        customer = Customer.query.filter_by(name="Khách thử").one()
        product = Product.query.filter_by(name="Trà sữa thử").one()
        original_order_count = Order.query.count()

    response = sales_client.post(
        "/orders/add",
        data={
            "customer_id": str(customer.id),
            "delivery_address": "",
            "payment_method": "cash",
            "coupon_code": "EXPIRED",
            "product_id": [str(product.id)],
            f"quantity_{product.id}": "1",
        },
    )

    assert response.status_code == 302
    with sales_client.application.app_context():
        assert Order.query.count() == original_order_count

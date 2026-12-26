from datetime import date, timedelta

from extensions import db
from models import (
    Ingredient,
    IngredientBatch,
    Invoice,
    InvoiceTransaction,
    Order,
    UserNotificationState,
)


def login_as(client, user_id=1, role="admin"):
    with client.session_transaction() as session:
        session["user_id"] = user_id
        session["full_name"] = "Người dùng kiểm thử"
        session["role"] = role


def test_notifications_show_stock_expiry_and_unpaid_invoices(client, app):
    with app.app_context():
        ingredient = Ingredient(
            name="Trà thông báo",
            unit="kg",
            quantity=2,
            min_quantity=3,
        )
        db.session.add(ingredient)
        db.session.flush()
        db.session.add(IngredientBatch(
            batch_code="NOTIFY-EXPIRING",
            ingredient_id=ingredient.id,
            received_quantity=2,
            remaining_quantity=2,
            expiry_date=date.today() + timedelta(days=2),
        ))

        unpaid_order = Order(total=12000)
        partial_order = Order(total=6000)
        paid_order = Order(total=8000)
        unpaid_invoice = Invoice(
            invoice_code="NOTIFY-UNPAID",
            order=unpaid_order,
            subtotal=12000,
            total_amount=12000,
            payment_status="unpaid",
        )
        partial_invoice = Invoice(
            invoice_code="NOTIFY-PARTIAL",
            order=partial_order,
            subtotal=6000,
            total_amount=6000,
            payment_status="partial",
        )
        paid_invoice = Invoice(
            invoice_code="NOTIFY-PAID",
            order=paid_order,
            subtotal=8000,
            total_amount=8000,
            payment_status="paid",
        )
        db.session.add_all([
            unpaid_invoice,
            partial_invoice,
            paid_invoice,
        ])
        db.session.flush()
        db.session.add(InvoiceTransaction(
            invoice_id=partial_invoice.id,
            transaction_type="payment",
            amount=4000,
        ))
        ingredient_id = ingredient.id
        unpaid_invoice_id = unpaid_invoice.id
        db.session.commit()

    login_as(client)
    response = client.get("/notifications/")
    page = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "Nguyên liệu sắp hết: Trà thông báo" in page
    assert "NOTIFY-EXPIRING" in page
    assert "NOTIFY-UNPAID" in page
    assert "NOTIFY-PARTIAL" in page
    assert "NOTIFY-PAID" not in page
    assert "Còn phải thu 2,000 đ." in page

    response = client.post(
        "/notifications/state",
        data={
            "key": f"invoice:unpaid:{unpaid_invoice_id}",
            "action": "read",
        },
    )
    assert response.status_code == 302
    page = client.get("/notifications/").get_data(as_text=True)
    assert "3 thông báo chưa đọc" in page

    response = client.post(
        "/notifications/state",
        data={
            "key": f"stock:ingredient:{ingredient_id}",
            "action": "dismiss",
        },
    )
    assert response.status_code == 302
    admin_page = client.get("/notifications/").get_data(as_text=True)
    assert "Nguyên liệu sắp hết: Trà thông báo" not in admin_page

    login_as(client, user_id=2, role="staff")
    staff_page = client.get("/notifications/").get_data(as_text=True)
    assert "Nguyên liệu sắp hết: Trà thông báo" in staff_page

    with app.app_context():
        assert UserNotificationState.query.filter_by(
            user_id=1,
            notification_key=f"stock:ingredient:{ingredient_id}",
        ).one().dismissed_at is not None
        assert UserNotificationState.query.filter_by(
            user_id=2,
            notification_key=f"stock:ingredient:{ingredient_id}",
        ).first() is None


def test_notifications_require_login(client):
    response = client.get("/notifications/")

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]

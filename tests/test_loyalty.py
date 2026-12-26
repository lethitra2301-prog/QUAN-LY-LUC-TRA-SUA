from extensions import db
from models import (
    Customer,
    CustomerPointTransaction,
    Invoice,
    Order,
    OrderDetails,
    Product,
)


def _create_customer_with_points(app, points=300):
    with app.app_context():
        customer = Customer(name="Khách tích điểm", phone="0911111111")
        product = Product(
            name="Trà sữa tích điểm",
            category="Trà sữa",
            price=50000,
        )
        previous_order = Order(
            customer=customer,
            total=50000,
            status="Hoàn thành",
        )
        db.session.add_all([customer, product, previous_order])
        db.session.flush()
        db.session.add(CustomerPointTransaction(
            customer=customer,
            order=previous_order,
            transaction_type="earn",
            points=points,
            note="Điểm ban đầu cho kiểm thử.",
        ))
        db.session.commit()
        return customer.id, product.id, previous_order.id


def _order_form(customer_id, product_id, points):
    return {
        "customer_id": str(customer_id),
        "employee_id": "",
        "payment_method": "cash",
        "delivery_address": "",
        "coupon_code": "",
        "loyalty_points": str(points),
        "guest_name": "",
        "guest_phone": "",
        "product_id": [str(product_id)],
        f"quantity_{product_id}": "1",
        f"customization_{product_id}": "",
    }


def _latest_order(app):
    with app.app_context():
        return Order.query.order_by(Order.id.desc()).first()


def test_order_redeems_points_and_recalculates_balances(
    app, client, login_admin
):
    customer_id, product_id, _ = _create_customer_with_points(app)
    login_admin()

    response = client.post(
        "/orders/add",
        data=_order_form(customer_id, product_id, 200),
    )

    assert response.status_code == 302
    with app.app_context():
        order = Order.query.order_by(Order.id.desc()).first()
        customer = db.session.get(Customer, customer_id)
        assert order.total == 30000
        assert order.details.loyalty_points_redeemed == 200
        assert order.details.loyalty_discount_amount == 20000
        assert order.details.discount_amount == 20000
        assert customer.points_balance == 100


def test_order_rejects_points_exceeding_balance_or_discount_cap(
    app, client, login_admin
):
    customer_id, product_id, _ = _create_customer_with_points(app)
    login_admin()

    insufficient_response = client.post(
        "/orders/add",
        data=_order_form(customer_id, product_id, 301),
    )
    capped_response = client.post(
        "/orders/add",
        data=_order_form(customer_id, product_id, 251),
    )

    assert insufficient_response.status_code == 302
    assert capped_response.status_code == 302
    with app.app_context():
        assert Order.query.count() == 1
        assert db.session.get(Customer, customer_id).points_balance == 300


def test_editing_order_reconciles_previous_point_redemption(
    app, client, login_admin
):
    customer_id, product_id, _ = _create_customer_with_points(app)
    login_admin()
    client.post(
        "/orders/add",
        data=_order_form(customer_id, product_id, 200),
    )
    order_id = _latest_order(app).id

    response = client.post(
        f"/orders/{order_id}/edit",
        data=_order_form(customer_id, product_id, 50),
    )

    assert response.status_code == 302
    with app.app_context():
        order = db.session.get(Order, order_id)
        customer = db.session.get(Customer, customer_id)
        assert order.details.loyalty_points_redeemed == 50
        assert customer.points_balance == 250
        assert sum(
            transaction.points
            for transaction in CustomerPointTransaction.query.filter_by(
                order_id=order_id
            ).filter(
                CustomerPointTransaction.transaction_type.in_(
                    ["redemption", "redemption_restore"]
                )
            )
        ) == -50


def test_cancel_and_reopen_order_restore_then_reserve_points(
    app, client, login_admin
):
    customer_id, product_id, _ = _create_customer_with_points(app)
    login_admin()
    client.post(
        "/orders/add",
        data=_order_form(customer_id, product_id, 100),
    )
    order_id = _latest_order(app).id

    cancel_response = client.post(
        f"/orders/{order_id}/status",
        data={"status": "Đã hủy", "cancel_reason": "Khách đổi ý"},
    )
    assert cancel_response.status_code == 302
    with app.app_context():
        assert db.session.get(Customer, customer_id).points_balance == 300

    reopen_response = client.post(
        f"/orders/{order_id}/status",
        data={"status": "Chờ xác nhận"},
    )
    assert reopen_response.status_code == 302
    with app.app_context():
        assert db.session.get(Customer, customer_id).points_balance == 200


def test_full_payment_awards_points_once_and_full_refund_reverses_them(
    app, client, login_admin
):
    customer_id, _, _ = _create_customer_with_points(app, points=0)
    login_admin()
    with app.app_context():
        customer = db.session.get(Customer, customer_id)
        order = Order(
            customer=customer,
            total=25000,
            status="Hoàn thành",
        )
        order.details = OrderDetails(
            subtotal=25000,
            discount_amount=0,
        )
        invoice = Invoice(
            invoice_code="HD-LOYALTY",
            order=order,
            subtotal=25000,
            discount_amount=0,
            total_amount=25000,
            payment_method="cash",
            payment_status="unpaid",
        )
        db.session.add_all([order, invoice])
        db.session.commit()
        invoice_id = invoice.id

    response = client.post(f"/invoices/{invoice_id}/pay", data={})
    assert response.status_code == 302
    client.post(f"/invoices/{invoice_id}/pay", data={})

    with app.app_context():
        assert db.session.get(Customer, customer_id).points_balance == 2

    refund_response = client.post(
        f"/invoices/{invoice_id}/refund",
        data={"amount": "25000", "reason": "Hoàn đơn kiểm thử"},
    )

    assert refund_response.status_code == 302
    with app.app_context():
        assert db.session.get(Customer, customer_id).points_balance == 0
        assert CustomerPointTransaction.query.filter_by(
            invoice_id=invoice_id,
            transaction_type="earn",
        ).count() == 1
        assert CustomerPointTransaction.query.filter_by(
            invoice_id=invoice_id,
            transaction_type="earn_reversal",
        ).one().points == -2

from extensions import db
from models import Order, OrderDetails, OrderItem, Product


def test_kitchen_ticket_renders_items_and_customizations(
    app, client, login_admin
):
    login_admin()
    with app.app_context():
        product = Product(
            name="Trà đào",
            category="Trà",
            price=35000,
        )
        order = Order(total=70000, status="Đang chuẩn bị")
        order.details = OrderDetails(
            subtotal=70000,
            discount_amount=0,
            guest_name="Khách thử",
            guest_phone="0900000000",
        )
        db.session.add_all([product, order])
        db.session.flush()
        db.session.add(OrderItem(
            order=order,
            product=product,
            quantity=2,
            unit_price=35000,
            customization="ít đường, 50% đá",
        ))
        db.session.commit()
        order_id = order.id

    response = client.get(f"/orders/{order_id}/ticket")
    page = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "PHIẾU PHA CHẾ" in page
    assert "Trà đào" in page
    assert "× 2" in page
    assert "ít đường, 50% đá" in page
    assert "window.print()" in page


def test_kitchen_ticket_requires_login(client):
    response = client.get("/orders/1/ticket")

    assert response.status_code == 302
    assert response.headers["Location"] == "/login"

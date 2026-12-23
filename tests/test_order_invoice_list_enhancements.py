from datetime import datetime

import pytest
from flask import Flask

from extensions import db
from invoices import invoice_bp
from models import Customer, Invoice, Order
from orders import orders_bp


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
    app.register_blueprint(orders_bp)
    app.register_blueprint(invoice_bp)

    def stub():
        return ""

    for index, endpoint in enumerate((
        "index",
        "products.index",
        "customers.index",
        "employees.index",
        "inventory.index",
        "reports.index",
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
        db.session.add_all([first_order, second_order, third_order])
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


def test_invoice_date_filter_includes_the_entire_end_date(sales_client):
    response = sales_client.get(
        "/invoices/?from_date=2024-01-02&to_date=2024-01-02"
    )

    assert response.status_code == 200
    page = response.get_data(as_text=True)
    assert "HD000002" in page
    assert "HD000001" not in page


def test_invoice_csv_export_respects_date_and_payment_filters(sales_client):
    response = sales_client.get(
        "/invoices/export?from_date=2024-01-02&to_date=2024-01-02"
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
    assert "Đã thanh toán" in csv_text
    assert "HD000001" not in csv_text

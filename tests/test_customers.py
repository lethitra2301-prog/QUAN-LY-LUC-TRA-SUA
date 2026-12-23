from extensions import db
from models import Customer


def login_admin(client):
    return client.post(
        "/login",
        data={"username": "admin", "password": "Admin@123"}
    )


def test_customers_page_requires_login(client):
    response = client.get("/customers/")
    assert response.status_code in (302, 401)


def test_add_customer(client, app):
    login_admin(client)

    response = client.post(
        "/customers/add",
        data={
            "name": "Nguyễn Văn Test",
            "phone": "0934567890",
            "email": "test@example.com",
            "address": "123 Đường ABC"
        }
    )

    assert response.status_code == 302

    with app.app_context():
        customer = Customer.query.filter_by(
            phone="0934567890"
        ).first()

        assert customer is not None
        assert customer.name == "Nguyễn Văn Test"
        assert customer.email == "test@example.com"


def test_add_customer_missing_name(client, app):
    login_admin(client)

    response = client.post(
        "/customers/add",
        data={"name": "", "phone": "0934567891"},
        follow_redirects=True
    )

    assert response.status_code == 200
    assert "Vui lòng nhập tên khách hàng!".encode("utf-8") in response.data

    with app.app_context():
        assert Customer.query.filter_by(phone="0934567891").first() is None


def test_add_customer_invalid_email(client, app):
    login_admin(client)

    response = client.post(
        "/customers/add",
        data={
            "name": "Email sai",
            "phone": "0934567892",
            "email": "khong-phai-email"
        },
        follow_redirects=True
    )

    assert response.status_code == 200
    assert "Email không đúng định dạng!".encode("utf-8") in response.data


def test_add_customer_duplicate_phone(client, app):
    login_admin(client)

    with app.app_context():
        db.session.add(Customer(name="Đã có sẵn", phone="0934567890"))
        db.session.commit()

    response = client.post(
        "/customers/add",
        data={"name": "Trùng số", "phone": "0934567890"},
        follow_redirects=True
    )

    assert response.status_code == 200
    assert "Số điện thoại này đã được sử dụng!".encode("utf-8") in response.data


def test_edit_customer(client, app):
    login_admin(client)

    with app.app_context():
        customer = Customer(name="Cũ", phone="0934567893")
        db.session.add(customer)
        db.session.commit()
        customer_id = customer.id

    response = client.post(
        f"/customers/{customer_id}/edit",
        data={"name": "Mới", "phone": "0934567893"}
    )

    assert response.status_code == 302

    with app.app_context():
        updated = db.session.get(Customer, customer_id)
        assert updated.name == "Mới"


def test_delete_customer(client, app):
    login_admin(client)

    with app.app_context():
        customer = Customer(name="Sẽ xóa", phone="0934567894")
        db.session.add(customer)
        db.session.commit()
        customer_id = customer.id

    response = client.post(f"/customers/{customer_id}/delete")

    assert response.status_code == 302

    with app.app_context():
        assert db.session.get(Customer, customer_id) is None

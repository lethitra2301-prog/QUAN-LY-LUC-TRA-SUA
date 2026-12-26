from extensions import db
from models import Employee


def login_admin(client):
    return client.post(
        "/login",
        data={"username": "admin", "password": "Admin@123"}
    )


def test_employees_page_requires_login(client):
    response = client.get("/employees/")
    assert response.status_code in (302, 401)


def test_add_employee(client, app):
    login_admin(client)

    response = client.post(
        "/employees/add",
        data={
            "name": "Lê Thị Test",
            "phone": "0944556677",
            "position": "Pha chế",
            "salary": "7000000",
            "active": "on"
        }
    )

    assert response.status_code == 302

    with app.app_context():
        employee = Employee.query.filter_by(
            phone="0944556677"
        ).first()

        assert employee is not None
        assert employee.name == "Lê Thị Test"
        assert employee.position == "Pha chế"
        assert employee.salary == 7000000


def test_add_employee_invalid_phone(client, app):
    login_admin(client)

    response = client.post(
        "/employees/add",
        data={"name": "Sai số", "phone": "123", "salary": "5000000"},
        follow_redirects=True
    )

    assert response.status_code == 200
    assert "Số điện thoại".encode("utf-8") in response.data

    with app.app_context():
        assert Employee.query.filter_by(phone="123").first() is None


def test_add_employee_duplicate_phone(client, app):
    login_admin(client)

    with app.app_context():
        db.session.add(Employee(name="Đã có sẵn", phone="0944556677"))
        db.session.commit()

    response = client.post(
        "/employees/add",
        data={"name": "Trùng số", "phone": "0944556677", "salary": "1"},
        follow_redirects=True
    )

    assert response.status_code == 200
    assert "được sử dụng bởi nhân viên khác!".encode("utf-8") in response.data


def test_add_employee_negative_salary(client, app):
    login_admin(client)

    response = client.post(
        "/employees/add",
        data={"name": "Lương âm", "phone": "0944556688", "salary": "-1"},
        follow_redirects=True
    )

    assert response.status_code == 200
    assert "Lương phải là số nguyên không âm!".encode("utf-8") in response.data


def test_delete_employee(client, app):
    login_admin(client)

    with app.app_context():
        employee = Employee(name="Sẽ xóa", phone="0944556699")
        db.session.add(employee)
        db.session.commit()
        employee_id = employee.id

    response = client.post(f"/employees/{employee_id}/delete")

    assert response.status_code == 302

    with app.app_context():
        assert db.session.get(Employee, employee_id) is None

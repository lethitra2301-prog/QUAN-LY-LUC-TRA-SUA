from extensions import db
from models import Employee, User


def _add_employee(app, name="Nhân viên A"):
    with app.app_context():
        employee = Employee(name=name, active=True)
        db.session.add(employee)
        db.session.commit()
        return employee.id


def test_admin_can_create_employee_linked_account_and_login(
    app, client, login_admin
):
    employee_id = _add_employee(app)
    login_admin()

    response = client.post(
        "/accounts/add",
        data={
            "username": "trainee",
            "full_name": "Nhân viên thử nghiệm",
            "password": "test1234",
            "role": "staff",
            "employee_id": employee_id,
        },
    )
    assert response.status_code == 302

    with app.app_context():
        user = User.query.filter_by(username="trainee").one()
        assert user.employee_id == employee_id
        assert user.check_password("test1234")
        user_id = user.id

    with client.session_transaction() as session:
        session.clear()
    login_response = client.post(
        "/login",
        data={"username": "trainee", "password": "test1234"},
    )
    assert login_response.status_code == 302
    with client.session_transaction() as session:
        assert session["user_id"] == user_id
        assert session["employee_id"] == employee_id


def test_employee_cannot_be_linked_to_two_accounts(app, client, login_admin):
    employee_id = _add_employee(app)
    login_admin()

    client.post(
        "/accounts/add",
        data={
            "username": "first",
            "full_name": "Nhân viên một",
            "password": "test1234",
            "role": "staff",
            "employee_id": employee_id,
        },
    )
    response = client.post(
        "/accounts/add",
        data={
            "username": "second",
            "full_name": "Nhân viên hai",
            "password": "test1234",
            "role": "staff",
            "employee_id": employee_id,
        },
    )

    assert response.status_code == 302
    with app.app_context():
        assert User.query.filter_by(employee_id=employee_id).count() == 1
        assert User.query.filter_by(username="second").count() == 0


def test_staff_cannot_manage_accounts(client, login_staff):
    login_staff()
    response = client.get("/accounts/")

    assert response.status_code == 302
    assert response.headers["Location"] == "/"


def test_admin_cannot_disable_own_account(app, client, login_admin):
    login_admin()
    with app.app_context():
        admin_id = User.query.filter_by(username="admin").one().id

    response = client.post(f"/accounts/{admin_id}/toggle-active")

    assert response.status_code == 302
    with app.app_context():
        assert db.session.get(User, admin_id).active is True


def test_staff_cannot_disable_last_active_admin(app, client, login_staff):
    login_staff()
    with app.app_context():
        admin_id = User.query.filter_by(username="admin").one().id

    response = client.post(f"/accounts/{admin_id}/toggle-active")

    assert response.status_code == 302
    with app.app_context():
        assert db.session.get(User, admin_id).active is True


def test_admin_can_reset_password(app, client, login_admin):
    login_admin()
    with app.app_context():
        staff_id = User.query.filter_by(username="staff").one().id

    response = client.post(
        f"/accounts/{staff_id}/reset-password",
        data={"password": "newpass123"},
    )

    assert response.status_code == 302
    with app.app_context():
        assert db.session.get(User, staff_id).check_password("newpass123")

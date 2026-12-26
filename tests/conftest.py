import pytest
from flask import Flask

from extensions import db
from models import User
from auth import auth_bp as old_auth_bp
from member1_auth.routes import auth_bp as member1_auth_bp
from products import products_bp
from customers import customers_bp
from employees import employees_bp
from orders import orders_bp
from inventory import inventory_bp
from reports import reports_bp
from shifts import shifts_bp
from accounts import accounts_bp
from invoices import invoice_bp
from notifications import notifications_bp


@pytest.fixture
def app():
    app = Flask(
        __name__,
        template_folder="../templates",
        static_folder="../static"
    )

    app.config.update(
        TESTING=True,
        SECRET_KEY="test",
        SQLALCHEMY_DATABASE_URI="sqlite://",
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
    )

    db.init_app(app)

    app.register_blueprint(old_auth_bp)
    app.register_blueprint(member1_auth_bp)
    app.register_blueprint(products_bp)
    app.register_blueprint(customers_bp)
    app.register_blueprint(employees_bp)
    app.register_blueprint(orders_bp)
    app.register_blueprint(inventory_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(shifts_bp)
    app.register_blueprint(accounts_bp)
    app.register_blueprint(invoice_bp)
    app.register_blueprint(notifications_bp)

    @app.route("/", endpoint="index")
    def test_dashboard():
        return "Tổng quan cửa hàng"

    with app.app_context():
        db.create_all()

        admin = User(
            username="admin",
            full_name="Admin",
            role="admin"
        )
        admin.set_password("Admin@123")

        staff = User(
            username="staff",
            full_name="Nhân viên",
            role="staff"
        )
        staff.set_password("Staff@123")

        db.session.add_all([admin, staff])
        db.session.commit()

        yield app

        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def login_admin(client):
    def _login():
        return client.post(
            "/login",
            data={"username": "admin", "password": "Admin@123"}
        )
    return _login


@pytest.fixture
def login_staff(client):
    def _login():
        return client.post(
            "/login",
            data={"username": "staff", "password": "Staff@123"}
        )
    return _login

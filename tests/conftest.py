


import pytest
from flask import Flask
from extensions import db
from models import User
from auth import auth_bp
from products import products_bp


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

    app.register_blueprint(auth_bp)
    app.register_blueprint(products_bp)

    @app.route("/", endpoint="index")
    def test_dashboard():
        return "Tổng quan cửa hàng"

    app.add_url_rule(
        "/test-customers/",
        endpoint="customers.index",
        view_func=lambda: "Khách hàng"
    )
    app.add_url_rule(
        "/test-employees/",
        endpoint="employees.index",
        view_func=lambda: "Nhân viên"
    )
    app.add_url_rule(
        "/test-orders/",
        endpoint="orders.index",
        view_func=lambda: "Đơn hàng"
    )
    app.add_url_rule(
        "/test-inventory/",
        endpoint="inventory.index",
        view_func=lambda: "Kho nguyên liệu"
    )
    app.add_url_rule(
        "/test-reports/",
        endpoint="reports.index",
        view_func=lambda: "Báo cáo"
    )

    with app.app_context():
        db.create_all()

        user = User(
            username="admin",
            full_name="Admin",
            role="admin"
        )
        user.set_password("Admin@123")

        db.session.add(user)
        db.session.commit()

        yield app

        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()

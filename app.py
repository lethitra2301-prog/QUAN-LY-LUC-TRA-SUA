
from datetime import datetime, timedelta, timezone

from flask import Flask, redirect, url_for, session, render_template
from sqlalchemy import func

from config import Config
from extensions import db
from models import User, Product, Customer, Employee, Ingredient, Order

from member1_auth.routes import auth_bp
from products import products_bp
from customers import customers_bp
from employees import employees_bp
from orders import orders_bp
from inventory import get_batch_expiry_alerts, inventory_bp
from reports import reports_bp
from invoices import invoice_bp
from shifts import shifts_bp
from accounts import accounts_bp
from notifications import get_user_notifications, notifications_bp


def register_auth_aliases(app):
    """
    Tạo thêm endpoint auth.* làm bí danh cho member1_auth.*.
    Giữ nguyên Blueprint member1_auth đang được sử dụng.
    """

    original_endpoints = [
        endpoint
        for endpoint in list(app.view_functions.keys())
        if endpoint.startswith("member1_auth.")
    ]

    for original_endpoint in original_endpoints:
        alias_endpoint = original_endpoint.replace(
            "member1_auth.",
            "auth.",
            1
        )

        if alias_endpoint in app.view_functions:
            continue

        view_func = app.view_functions[original_endpoint]

        original_rules = [
            rule
            for rule in app.url_map.iter_rules()
            if rule.endpoint == original_endpoint
        ]

        for rule in original_rules:
            methods = set(rule.methods or {"GET"})
            methods.discard("HEAD")
            methods.discard("OPTIONS")

            app.add_url_rule(
                rule.rule,
                endpoint=alias_endpoint,
                view_func=view_func,
                methods=methods
            )


def create_app(test_config=None):
    app = Flask(__name__)

    app.config.from_object(Config)

    if test_config:
        app.config.update(test_config)

    db.init_app(app)

    # Đăng ký các Blueprint
    app.register_blueprint(auth_bp)
    app.register_blueprint(products_bp)
    app.register_blueprint(customers_bp)
    app.register_blueprint(employees_bp)
    app.register_blueprint(orders_bp)
    app.register_blueprint(invoice_bp)
    app.register_blueprint(inventory_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(shifts_bp)
    app.register_blueprint(accounts_bp)
    app.register_blueprint(notifications_bp)

    # Tạo bí danh auth.* cho member1_auth.*
    register_auth_aliases(app)

    @app.route("/")
    def index():
        if not session.get("user_id"):
            return redirect(url_for("member1_auth.login"))

        now = datetime.now(timezone.utc).replace(tzinfo=None)

        today_start = datetime(
            now.year,
            now.month,
            now.day
        )

        tomorrow_start = today_start + timedelta(days=1)
        week_start = today_start - timedelta(days=6)

        completed_orders = Order.query.filter_by(
            status="Hoàn thành"
        )

        total_revenue = (
            completed_orders.with_entities(
                func.coalesce(func.sum(Order.total), 0)
            ).scalar() or 0
        )

        today_revenue = (
            completed_orders.filter(
                Order.created_at >= today_start,
                Order.created_at < tomorrow_start
            )
            .with_entities(
                func.coalesce(func.sum(Order.total), 0)
            )
            .scalar() or 0
        )

        total_orders = Order.query.count()
        completed_order_count = completed_orders.count()

        recent_orders = (
            Order.query
            .order_by(Order.created_at.desc())
            .limit(5)
            .all()
        )

        low_stock_ingredients = (
            Ingredient.query
            .filter(
                Ingredient.quantity <= Ingredient.min_quantity
            )
            .order_by(Ingredient.quantity.asc())
            .limit(5)
            .all()
        )
        expiry_alerts = get_batch_expiry_alerts()

        week_orders = completed_orders.filter(
            Order.created_at >= week_start,
            Order.created_at < tomorrow_start
        ).all()

        revenue_by_day = {}

        for order in week_orders:
            day = order.created_at.date()

            revenue_by_day[day] = (
                revenue_by_day.get(day, 0) + order.total
            )

        daily_sales = []

        for offset in range(7):
            day = (week_start + timedelta(days=offset)).date()
            revenue = revenue_by_day.get(day, 0)

            daily_sales.append({
                "label": day.strftime("%d/%m"),
                "revenue": revenue
            })

        max_revenue = max(
            (item["revenue"] for item in daily_sales),
            default=0
        )

        for item in daily_sales:
            item["percentage"] = (
                item["revenue"] / max_revenue * 100
                if max_revenue
                else 0
            )

        return render_template(
            "dashboard.html",
            product_count=Product.query.count(),
            customer_count=Customer.query.count(),
            employee_count=Employee.query.count(),
            ingredient_count=Ingredient.query.count(),
            total_orders=total_orders,
            completed_order_count=completed_order_count,
            total_revenue=total_revenue,
            today_revenue=today_revenue,
            recent_orders=recent_orders,
            low_stock_ingredients=low_stock_ingredients,
            expired_batches=expiry_alerts["expired_batches"],
            expiring_batches=expiry_alerts["expiring_batches"],
            expiry_alert_today=expiry_alerts["today"],
            daily_sales=daily_sales
        )

    def image_url(image_value, folder="products"):
        """Trả URL Cloudinary hoặc URL static cho ảnh cũ trong dự án."""
        if not image_value:
            return ""

        image_value = str(image_value).strip()
        if image_value.startswith(("https://", "http://")):
            return image_value

        # Hỗ trợ dữ liệu cũ lưu tên file hoặc đường dẫn static/uploads.
        image_value = image_value.replace("\\", "/")
        if image_value.startswith("static/"):
            image_value = image_value[len("static/"):]
        if image_value.startswith("uploads/"):
            filename = image_value
        else:
            filename = f"uploads/{folder}/{image_value}"

        return url_for("static", filename=filename)

    @app.context_processor
    def inject_user():
        user_id = session.get("user_id")
        notification_data = (
            get_user_notifications(user_id)
            if user_id else {"unread_count": 0}
        )
        return {
            "current_user_name": session.get("full_name"),
            "current_role": session.get("role"),
            "image_url": image_url,
            "notification_unread_count": notification_data["unread_count"],
        }

    return app


app = create_app()


if __name__ == "__main__":

    if app.config.get("AUTO_INIT_LOCAL_DATABASE", False):

        from init_db import initialize_database

        initialize_database(app)

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True,
        use_reloader=False
    )

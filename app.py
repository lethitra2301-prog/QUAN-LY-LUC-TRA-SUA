from flask import (
    Flask, render_template, request,
    redirect, url_for, session, flash
)
from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)
from functools import wraps

from config import Config
from database import get_db, close_db, init_db

from orders import orders_bp
from invoices import invoice_bp


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)

    if test_config:
        app.config.update(test_config)

    app.teardown_appcontext(close_db)

    # Đăng ký chức năng quản lý đơn hàng và hóa đơn.
    app.register_blueprint(orders_bp)
    app.register_blueprint(invoice_bp)

    def login_required(view):
        @wraps(view)
        def wrapped_view(**kwargs):
            if "user_id" not in session:
                flash("Vui lòng đăng nhập để tiếp tục.", "warning")
                return redirect(url_for("login"))
            return view(**kwargs)
        return wrapped_view

    # Yêu cầu đăng nhập khi truy cập đơn hàng hoặc hóa đơn.
    @app.before_request
    def protect_order_and_invoice_pages():
        endpoint = request.endpoint or ""

        if endpoint.startswith(("orders.", "invoices.")):
            if "user_id" not in session:
                flash("Vui lòng đăng nhập để tiếp tục.", "warning")
                return redirect(url_for("login"))

    @app.route("/")
    def index():
        if "user_id" in session:
            return redirect(url_for("dashboard"))
        return redirect(url_for("login"))

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")

            db = get_db()
            user = db.execute(
                "SELECT * FROM users WHERE username = ?",
                (username,)
            ).fetchone()

            if user and check_password_hash(user["password"], password):
                session.clear()
                session["user_id"] = user["id"]
                session["username"] = user["username"]
                session["role"] = user["role"]

                flash("Đăng nhập thành công!", "success")
                return redirect(url_for("dashboard"))

            flash("Tên đăng nhập hoặc mật khẩu không đúng.", "danger")

        return render_template("login.html")

    @app.route("/logout")
    def logout():
        session.clear()
        flash("Bạn đã đăng xuất.", "success")
        return redirect(url_for("login"))

    @app.route("/dashboard")
    @login_required
    def dashboard():
        db = get_db()

        product_count = db.execute(
            "SELECT COUNT(*) FROM products"
        ).fetchone()[0]

        customer_count = db.execute(
            "SELECT COUNT(*) FROM customers"
        ).fetchone()[0]

        order_count = db.execute(
            "SELECT COUNT(*) FROM orders"
        ).fetchone()[0]

        revenue = db.execute(
            "SELECT COALESCE(SUM(total), 0) FROM orders"
        ).fetchone()[0]

        return render_template(
            "dashboard.html",
            product_count=product_count,
            customer_count=customer_count,
            order_count=order_count,
            revenue=revenue
        )

    @app.cli.command("init-db")
    def initialize_database():
        init_db()
        db = get_db()

        existing_user = db.execute(
            "SELECT id FROM users WHERE username = ?",
            ("admin",)
        ).fetchone()

        if not existing_user:
            db.execute(
                """
                INSERT INTO users (username, password, role)
                VALUES (?, ?, ?)
                """,
                (
                    "admin",
                    generate_password_hash("Admin@12345"),
                    "admin"
                )
            )

        db.commit()
        print("Khoi tao co so du lieu thanh cong!")

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)

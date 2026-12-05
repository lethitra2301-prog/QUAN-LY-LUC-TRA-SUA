from flask import Flask, redirect, url_for, session, render_template
from config import Config
from extensions import db
from models import User, Product, Customer, Employee, Ingredient
from auth import auth_bp
from products import products_bp
from customers import customers_bp
from employees import employees_bp
from orders import orders_bp
from inventory import inventory_bp
from reports import reports_bp

def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    db.init_app(app)

    app.register_blueprint(auth_bp)
    app.register_blueprint(products_bp)
    app.register_blueprint(customers_bp)
    app.register_blueprint(employees_bp)
    app.register_blueprint(orders_bp)
    app.register_blueprint(inventory_bp)
    app.register_blueprint(reports_bp)

    @app.route("/")
    def index():
        if not session.get("user_id"):
            return redirect(url_for("auth.login"))
        return render_template(
            "dashboard.html",
            product_count=Product.query.count(),
            customer_count=Customer.query.count(),
            employee_count=Employee.query.count(),
            ingredient_count=Ingredient.query.count()
        )

    @app.context_processor
    def inject_user():
        return {"current_user_name": session.get("full_name"), "current_role": session.get("role")}

    return app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True)

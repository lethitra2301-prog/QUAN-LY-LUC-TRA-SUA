from flask import Flask

from extensions import db
from init_db import initialize_database
from models import Customer, Employee, Ingredient, Product, User


def test_initialize_database_creates_sample_data_idempotently(tmp_path):
    app = Flask(__name__, instance_path=str(tmp_path))
    app.config.update(
        SECRET_KEY="test",
        SQLALCHEMY_DATABASE_URI="sqlite:///test.sqlite",
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
    )
    db.init_app(app)

    initialize_database(app)
    initialize_database(app)

    with app.app_context():
        assert User.query.count() == 2
        assert Product.query.count() == 3
        assert Customer.query.count() == 2
        assert Employee.query.count() == 2
        assert Ingredient.query.count() == 5
        assert User.query.filter_by(username="admin").one().check_password(
            "Admin@123"
        )
        db.session.remove()

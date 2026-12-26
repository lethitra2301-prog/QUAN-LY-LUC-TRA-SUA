import os

from app import app
from extensions import db
from models import User
from schema_migrations import (
    migrate_inventory_schema,
    migrate_order_schema,
    migrate_user_employee_schema,
)


def initialize_database():
    username = os.getenv("INITIAL_ADMIN_USERNAME", "").strip()
    password = os.getenv("INITIAL_ADMIN_PASSWORD", "")

    if not username:
        raise RuntimeError(
            "Set INITIAL_ADMIN_USERNAME in the Render environment."
        )

    if len(password) < 12:
        raise RuntimeError(
            "INITIAL_ADMIN_PASSWORD must contain at least 12 characters."
        )

    with app.app_context():
        # Tao cac bang chua ton tai
        db.create_all()

        # Cap nhat cau truc database
        migrate_user_employee_schema(db.engine)
        migrate_order_schema(db.engine)
        migrate_inventory_schema(db.engine)

        # Kiem tra tai khoan Admin
        admin = User.query.filter_by(username=username).first()

        if admin is None:
            admin = User(
                username=username,
                full_name="Quản trị viên",
                role="admin",
                active=True,
            )

            admin.set_password(password)

            db.session.add(admin)
            db.session.commit()


if __name__ == "__main__":
    initialize_database()
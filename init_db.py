import os

from extensions import db
from models import User, Product, Customer, Employee, Ingredient
from schema_migrations import (
    migrate_inventory_schema,
    migrate_order_schema,
    migrate_user_employee_schema,
)


def initialize_database(app):
    os.makedirs(app.instance_path, exist_ok=True)

    with app.app_context():
        db.create_all()
        migrate_order_schema(db.engine)
        migrate_inventory_schema(db.engine)
        migrate_user_employee_schema(db.engine)
        if not User.query.filter_by(username="admin").first():
            admin = User(username="admin", full_name="Quản trị viên", role="admin")
            admin.set_password("Admin@123")
            db.session.add(admin)
        if not User.query.filter_by(username="staff").first():
            staff = User(username="staff", full_name="Nhân viên mẫu", role="staff")
            staff.set_password("Staff@123")
            db.session.add(staff)
        if Product.query.count() == 0:
            db.session.add_all([
                Product(name="Lục trà sữa", category="Trà sữa", price=30000, description="Món đặc trưng"),
                Product(name="Lục trà đào", category="Trà trái cây", price=35000),
                Product(name="Matcha sữa tươi", category="Matcha", price=40000),
            ])
        if Customer.query.count() == 0:
            db.session.add_all([
                Customer(name="Nguyễn Văn An", phone="0901234567"),
                Customer(name="Trần Thị Bích", phone="0909876543"),
            ])
        if Employee.query.count() == 0:
            db.session.add_all([
                Employee(name="Lê Minh Cường", phone="0912345678", position="Pha chế", salary=6000000),
                Employee(name="Phạm Thu Dung", phone="0923456789", position="Thu ngân", salary=5500000),
            ])
        if Ingredient.query.count() == 0:
            db.session.add_all([
                Ingredient(name="Trân châu đen", unit="kg", quantity=8, min_quantity=2),
                Ingredient(name="Sữa tươi", unit="lit", quantity=20, min_quantity=5),
                Ingredient(name="Lục trà gốc", unit="kg", quantity=4, min_quantity=1),
                Ingredient(name="Đường", unit="kg", quantity=15, min_quantity=3),
                Ingredient(name="Đào đóng hộp", unit="kg", quantity=2, min_quantity=1),
            ])
        db.session.commit()


if __name__ == "__main__":
    from app import app

    initialize_database(app)
    print("Khởi tạo database hoàn tất.")
    print("Tài khoản quản trị: admin / Admin@123")
    print("Tài khoản nhân viên: staff / Staff@123")

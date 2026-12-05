from app import app
from extensions import db
from models import (
    User,
    Product,
    Customer,
    Employee,
    Ingredient,
    StockMovement,
    Order,
    OrderItem
)

with app.app_context():
    db.create_all()
    if not User.query.filter_by(username="admin").first():
        admin = User(username="admin", full_name="Quản trị viên", role="admin")
        admin.set_password("Admin@123")
        db.session.add(admin)
    if Product.query.count() == 0:
        db.session.add_all([
            Product(name="Lục trà sữa", category="Trà sữa", price=30000, description="Món đặc trưng"),
            Product(name="Lục trà đào", category="Trà trái cây", price=35000),
            Product(name="Matcha sữa tươi", category="Matcha", price=40000),
        ])
    db.session.commit()
    print("Khởi tạo database hoàn tất.")
    print("Tài khoản mặc định: admin / Admin@123")

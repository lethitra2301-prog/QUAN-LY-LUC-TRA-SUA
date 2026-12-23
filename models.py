
from datetime import datetime, timezone
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db


def utc_now():
    """Thời điểm UTC hiện tại dạng naive, tương thích cột DATETIME."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.Unicode(120), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="staff")
    active = db.Column(db.Boolean, nullable=False, default=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


# ==================================================
# MODEL SẢN PHẨM
# BỔ SUNG: image_filename để lưu tên file ảnh
# ==================================================

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.Unicode(120), nullable=False)
    category = db.Column(
        db.Unicode(80),
        nullable=False,
        default="Lục trà"
    )
    price = db.Column(db.Integer, nullable=False, default=0)
    description = db.Column(db.Unicode(255))
    active = db.Column(db.Boolean, nullable=False, default=True)

    # TRƯỜNG MỚI: Lưu tên ảnh sản phẩm
    # nullable=True để không ảnh hưởng sản phẩm cũ
    image_filename = db.Column(
        db.String(255),
        nullable=True
    )


class Customer(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.Unicode(120), nullable=False)
    phone = db.Column(db.String(20), unique=True)
    email = db.Column(db.String(120))
    address = db.Column(db.Unicode(255))


class Employee(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.Unicode(120), nullable=False)
    phone = db.Column(db.String(20))
    position = db.Column(db.Unicode(80), default="Nhân viên")
    salary = db.Column(db.Integer, default=0)
    active = db.Column(db.Boolean, nullable=False, default=True)


class Ingredient(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.Unicode(120), nullable=False)
    unit = db.Column(db.Unicode(30), nullable=False, default="kg")
    quantity = db.Column(db.Float, nullable=False, default=0)
    min_quantity = db.Column(db.Float, nullable=False, default=0)


class StockMovement(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    ingredient_id = db.Column(
        db.Integer,
        db.ForeignKey("ingredient.id"),
        nullable=False
    )
    movement_type = db.Column(db.String(10), nullable=False)  # IN / OUT
    quantity = db.Column(db.Float, nullable=False)
    note = db.Column(db.Unicode(255))
    created_at = db.Column(
        db.DateTime,
        default=utc_now,
        nullable=False
    )
    ingredient = db.relationship("Ingredient", backref="movements")


class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("customer.id"))
    employee_id = db.Column(db.Integer, db.ForeignKey("employee.id"))
    total = db.Column(db.Integer, nullable=False, default=0)
    status = db.Column(
        db.Unicode(30),
        nullable=False,
        default="Hoàn thành"
    )
    created_at = db.Column(
        db.DateTime,
        default=utc_now,
        nullable=False
    )
    customer = db.relationship("Customer")
    employee = db.relationship("Employee")
    items = db.relationship(
        "OrderItem",
        backref="order",
        cascade="all, delete-orphan"
    )
    invoice = db.relationship("Invoice", back_populates="order", uselist=False)

class OrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(
        db.Integer,
        db.ForeignKey("order.id"),
        nullable=False
    )
    product_id = db.Column(
        db.Integer,
        db.ForeignKey("product.id"),
        nullable=False
    )
    quantity = db.Column(db.Integer, nullable=False)
    unit_price = db.Column(db.Integer, nullable=False)
    product = db.relationship("Product")


class Invoice(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    invoice_code = db.Column(db.String(20), unique=True, nullable=False)
    order_id = db.Column(
        db.Integer,
        db.ForeignKey("order.id"),
        nullable=False,
        unique=True
    )
    subtotal = db.Column(db.Integer, nullable=False, default=0)
    discount_amount = db.Column(db.Integer, nullable=False, default=0)
    total_amount = db.Column(db.Integer, nullable=False, default=0)
    payment_method = db.Column(db.String(20), nullable=False, default="cash")
    payment_status = db.Column(
        db.String(20),
        nullable=False,
        default="unpaid"
    )
    issued_at = db.Column(db.DateTime, default=utc_now, nullable=False)
    paid_at = db.Column(db.DateTime)
    note = db.Column(db.String(255))
    order = db.relationship("Order", back_populates="invoice")


class ImportSlip(db.Model):
    """Phiếu nhập kho."""
    id = db.Column(db.Integer, primary_key=True)
    slip_code = db.Column(db.String(30), unique=True, nullable=False)
    total_amount = db.Column(db.Numeric(15, 2), nullable=False, default=0)
    note = db.Column(db.Unicode(255))
    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    details = db.relationship(
        "ImportSlipDetail",
        backref="import_slip",
        cascade="all, delete-orphan"
    )


class ImportSlipDetail(db.Model):
    """Chi tiết nguyên liệu trong phiếu nhập."""
    id = db.Column(db.Integer, primary_key=True)
    import_slip_id = db.Column(
        db.Integer,
        db.ForeignKey("import_slip.id"),
        nullable=False
    )
    ingredient_id = db.Column(
        db.Integer,
        db.ForeignKey("ingredient.id"),
        nullable=False
    )
    quantity = db.Column(db.Float, nullable=False)
    unit_price = db.Column(db.Numeric(15, 2), nullable=False)
    line_total = db.Column(db.Numeric(15, 2), nullable=False)

    ingredient = db.relationship("Ingredient")


class IngredientPriceHistory(db.Model):
    """Lịch sử giá nhập của từng nguyên liệu."""
    id = db.Column(db.Integer, primary_key=True)
    ingredient_id = db.Column(
        db.Integer,
        db.ForeignKey("ingredient.id"),
        nullable=False
    )
    import_slip_id = db.Column(
        db.Integer,
        db.ForeignKey("import_slip.id"),
        nullable=False
    )
    unit_price = db.Column(db.Numeric(15, 2), nullable=False)
    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    ingredient = db.relationship("Ingredient")

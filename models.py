
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db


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
    image_filename = db.Column(db.String(255), nullable=True)

    # Các lựa chọn size và topping của sản phẩm.
    sizes = db.relationship(
        "ProductSize",
        back_populates="product",
        cascade="all, delete-orphan",
        lazy="select"
    )
    topping_links = db.relationship(
        "ProductTopping",
        back_populates="product",
        cascade="all, delete-orphan",
        lazy="select"
    )


class ProductSize(db.Model):
    """Size thuộc về một sản phẩm; price là giá bán cuối cùng của size."""
    __tablename__ = "product_size"

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(
        db.Integer,
        db.ForeignKey("product.id"),
        nullable=False,
        index=True
    )
    name = db.Column(db.Unicode(40), nullable=False)
    price = db.Column(db.Integer, nullable=False, default=0)
    active = db.Column(db.Boolean, nullable=False, default=True)

    product = db.relationship("Product", back_populates="sizes")

    __table_args__ = (
        db.UniqueConstraint(
            "product_id",
            "name",
            name="uq_product_size_name"
        ),
        db.CheckConstraint("price >= 0", name="ck_product_size_price_nonnegative"),
    )


class Topping(db.Model):
    """Topping có giá và ảnh dùng chung; có thể gán cho nhiều sản phẩm."""
    __tablename__ = "topping"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.Unicode(100), nullable=False)
    price = db.Column(db.Integer, nullable=False, default=0)
    image_filename = db.Column(db.String(255), nullable=True)
    active = db.Column(db.Boolean, nullable=False, default=True)

    product_links = db.relationship(
        "ProductTopping",
        back_populates="topping",
        cascade="all, delete-orphan"
    )

    __table_args__ = (
        db.CheckConstraint("price >= 0", name="ck_topping_price_nonnegative"),
    )


class ProductTopping(db.Model):
    """Bảng liên kết topping nào được phép chọn cho từng sản phẩm."""
    __tablename__ = "product_topping"

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(
        db.Integer,
        db.ForeignKey("product.id"),
        nullable=False,
        index=True
    )
    topping_id = db.Column(
        db.Integer,
        db.ForeignKey("topping.id"),
        nullable=False,
        index=True
    )

    product = db.relationship("Product", back_populates="topping_links")
    topping = db.relationship("Topping", back_populates="product_links")

    __table_args__ = (
        db.UniqueConstraint(
            "product_id",
            "topping_id",
            name="uq_product_topping"
        ),
    )


# =========================================================
# COMBO SẢN PHẨM
# =========================================================

class ProductCombo(db.Model):
    __tablename__ = "product_combo"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.Unicode(120), nullable=False)
    description = db.Column(db.Unicode(255))
    price = db.Column(db.Integer, nullable=False, default=0)
    image_filename = db.Column(db.String(255), nullable=True)
    active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    items = db.relationship(
        "ComboItem",
        back_populates="combo",
        cascade="all, delete-orphan",
        lazy="select"
    )

    __table_args__ = (
        db.CheckConstraint("price >= 0", name="ck_product_combo_price_nonnegative"),
    )


class ComboItem(db.Model):
    """Một dòng thành phần trong combo; quantity là số lượng món."""
    __tablename__ = "combo_item"

    id = db.Column(db.Integer, primary_key=True)
    combo_id = db.Column(
        db.Integer,
        db.ForeignKey("product_combo.id"),
        nullable=False,
        index=True
    )
    product_id = db.Column(
        db.Integer,
        db.ForeignKey("product.id"),
        nullable=False,
        index=True
    )
    quantity = db.Column(db.Integer, nullable=False, default=1)

    combo = db.relationship("ProductCombo", back_populates="items")
    product = db.relationship("Product")

    __table_args__ = (
        db.CheckConstraint("quantity >= 1", name="ck_combo_item_quantity_positive"),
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
        default=datetime.utcnow,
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
        default=datetime.utcnow,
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
    issued_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    paid_at = db.Column(db.DateTime)
    note = db.Column(db.String(255))
    order = db.relationship("Order", back_populates="invoice")
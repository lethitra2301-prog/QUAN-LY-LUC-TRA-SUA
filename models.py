
from datetime import datetime, timezone

from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db


def utc_now():
    """Lấy thời gian UTC hiện tại dưới dạng datetime không có múi giờ."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.Unicode(120), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="staff")
    active = db.Column(db.Boolean, nullable=False, default=True)
    employee_id = db.Column(
        db.Integer,
        db.ForeignKey("employee.id"),
        nullable=True
    )
    employee = db.relationship("Employee")

    __table_args__ = (
    db.Index(
        "uq_user_employee_id",
        "employee_id",
        unique=True,
        mssql_where=db.text("employee_id IS NOT NULL")
    ),
)
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class UserNotificationState(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False,
        index=True,
    )
    notification_key = db.Column(db.String(120), nullable=False)
    read_at = db.Column(db.DateTime)
    dismissed_at = db.Column(db.DateTime)

    __table_args__ = (
        db.UniqueConstraint(
            "user_id",
            "notification_key",
            name="uq_user_notification_state",
        ),
    )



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
        default=utc_now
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
    point_transactions = db.relationship(
        "CustomerPointTransaction",
        back_populates="customer",
        cascade="all, delete-orphan",
    )

    @property
    def points_balance(self):
        return sum(transaction.points for transaction in self.point_transactions)


class Employee(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.Unicode(120), nullable=False)
    phone = db.Column(db.String(20))
    position = db.Column(db.Unicode(80), default="Nhân viên")
    salary = db.Column(db.Integer, default=0)
    active = db.Column(db.Boolean, nullable=False, default=True)


class Supplier(db.Model):
    """Nhà cung cấp nguyên liệu."""
    __tablename__ = "supplier"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.Unicode(120), nullable=False, unique=True)
    phone = db.Column(db.String(20))
    address = db.Column(db.Unicode(255))
    active = db.Column(db.Boolean, nullable=False, default=True)


class Ingredient(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.Unicode(120), nullable=False)
    unit = db.Column(db.Unicode(30), nullable=False, default="kg")
    quantity = db.Column(db.Float, nullable=False, default=0)
    min_quantity = db.Column(db.Float, nullable=False, default=0)
    image_filename = db.Column(db.String(255), nullable=True)


class StockMovement(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    ingredient_id = db.Column(
        db.Integer,
        db.ForeignKey("ingredient.id"),
        nullable=False
    )

    movement_type = db.Column(db.String(10), nullable=False)
    quantity = db.Column(db.Float, nullable=False)
    note = db.Column(db.Unicode(255))

    created_at = db.Column(
        db.DateTime,
        default=utc_now,
        nullable=False
    )

    ingredient = db.relationship("Ingredient", backref="movements")


class ProductIngredient(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    product_id = db.Column(
        db.Integer,
        db.ForeignKey("product.id"),
        nullable=False
    )

    ingredient_id = db.Column(
        db.Integer,
        db.ForeignKey("ingredient.id"),
        nullable=False
    )

    quantity = db.Column(db.Float, nullable=False)

    product = db.relationship("Product", backref="recipe_ingredients")
    ingredient = db.relationship("Ingredient", backref="product_recipes")

    __table_args__ = (
        db.UniqueConstraint(
            "product_id",
            "ingredient_id",
            name="uq_product_ingredient_recipe"
        ),
    )


class OrderIngredientMovement(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    order_id = db.Column(
        db.Integer,
        db.ForeignKey("order.id"),
        nullable=False
    )

    ingredient_id = db.Column(
        db.Integer,
        db.ForeignKey("ingredient.id"),
        nullable=False
    )

    ingredient_batch_id = db.Column(
        db.Integer,
        db.ForeignKey("ingredient_batch.id"),
        nullable=True,
    )
    cost_amount = db.Column(db.Numeric(15, 2))
    movement_type = db.Column(db.String(10), nullable=False)
    quantity = db.Column(db.Float, nullable=False)
    note = db.Column(db.Unicode(255))

    created_at = db.Column(
        db.DateTime,
        default=utc_now,
        nullable=False
    )

    order = db.relationship("Order", backref="ingredient_movements")
    ingredient = db.relationship(
        "Ingredient",
        backref="order_movements"
    )
    ingredient_batch = db.relationship("IngredientBatch")


class Coupon(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(30), unique=True, nullable=False)
    description = db.Column(db.Unicode(255))
    discount_type = db.Column(db.String(10), nullable=False)
    discount_value = db.Column(db.Integer, nullable=False)
    min_order_total = db.Column(db.Integer, nullable=False, default=0)
    starts_on = db.Column(db.Date)
    expires_on = db.Column(db.Date)
    usage_limit = db.Column(db.Integer)
    active = db.Column(db.Boolean, nullable=False, default=True)


class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    customer_id = db.Column(
        db.Integer,
        db.ForeignKey("customer.id")
    )

    employee_id = db.Column(
        db.Integer,
        db.ForeignKey("employee.id")
    )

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

    details = db.relationship(
        "OrderDetails",
        back_populates="order",
        uselist=False,
        cascade="all, delete-orphan"
    )

    invoice = db.relationship(
        "Invoice",
        back_populates="order",
        uselist=False
    )

    @property
    def subtotal(self):
        return self.details.subtotal if self.details else self.total

    @property
    def discount_amount(self):
        return self.details.discount_amount if self.details else 0

    @property
    def delivery_address(self):
        return self.details.delivery_address if self.details else ""

    @property
    def payment_method(self):
        return self.details.payment_method if self.details else "cash"

    @property
    def customer_display_name(self):
        if self.customer:
            return self.customer.name
        if self.details and self.details.guest_name:
            return self.details.guest_name
        return "Khách lẻ"

    @property
    def customer_display_phone(self):
        if self.customer:
            return self.customer.phone or ""
        return self.details.guest_phone if self.details else ""


class OrderDetails(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    order_id = db.Column(
        db.Integer,
        db.ForeignKey("order.id"),
        nullable=False,
        unique=True
    )

    subtotal = db.Column(db.Integer, nullable=False)

    discount_amount = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )
    loyalty_points_redeemed = db.Column(
        db.Integer,
        nullable=False,
        default=0,
        server_default="0",
    )
    loyalty_discount_amount = db.Column(
        db.Integer,
        nullable=False,
        default=0,
        server_default="0",
    )

    delivery_address = db.Column(db.Unicode(255))

    payment_method = db.Column(
        db.String(20),
        nullable=False,
        default="cash"
    )

    coupon_id = db.Column(
        db.Integer,
        db.ForeignKey("coupon.id")
    )

    coupon_code = db.Column(db.String(30))
    cancel_reason = db.Column(db.Unicode(255))
    guest_name = db.Column(db.Unicode(120))
    guest_phone = db.Column(db.String(20))

    order = db.relationship("Order", back_populates="details")
    coupon = db.relationship("Coupon")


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
    customization = db.Column(db.Unicode(255))

    product = db.relationship("Product")


class Invoice(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    invoice_code = db.Column(
        db.String(20),
        unique=True,
        nullable=False
    )

    order_id = db.Column(
        db.Integer,
        db.ForeignKey("order.id"),
        nullable=False,
        unique=True
    )

    subtotal = db.Column(db.Integer, nullable=False, default=0)
    discount_amount = db.Column(db.Integer, nullable=False, default=0)
    total_amount = db.Column(db.Integer, nullable=False, default=0)

    payment_method = db.Column(
        db.String(20),
        nullable=False,
        default="cash"
    )

    payment_status = db.Column(
        db.String(20),
        nullable=False,
        default="unpaid"
    )

    issued_at = db.Column(
        db.DateTime,
        default=utc_now,
        nullable=False
    )

    paid_at = db.Column(db.DateTime)
    note = db.Column(db.String(255))

    order = db.relationship("Order", back_populates="invoice")

    transactions = db.relationship(
        "InvoiceTransaction",
        back_populates="invoice",
        cascade="all, delete-orphan",
        order_by="InvoiceTransaction.created_at"
    )

    @property
    def amount_paid(self):
        payment_transactions = [
            transaction
            for transaction in self.transactions
            if transaction.transaction_type == "payment"
        ]

        if payment_transactions:
            return sum(
                transaction.amount
                for transaction in payment_transactions
            )

        if (
            self.payment_status in {"paid", "refunded"}
            or any(
                transaction.transaction_type == "refund"
                for transaction in self.transactions
            )
        ):
            return self.total_amount

        return 0

    @property
    def amount_refunded(self):
        return sum(
            transaction.amount
            for transaction in self.transactions
            if transaction.transaction_type == "refund"
        )

    @property
    def net_paid(self):
        return self.amount_paid - self.amount_refunded

    @property
    def balance_due(self):
        if self.payment_status in {"cancelled", "refunded"}:
            return 0

        return max(self.total_amount - self.net_paid, 0)


class InvoiceTransaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    invoice_id = db.Column(
        db.Integer,
        db.ForeignKey("invoice.id"),
        nullable=False
    )

    transaction_type = db.Column(db.String(20), nullable=False)
    amount = db.Column(db.Integer, nullable=False, default=0)
    payment_method = db.Column(db.String(20))
    note = db.Column(db.Unicode(255))

    created_at = db.Column(
        db.DateTime,
        default=utc_now,
        nullable=False
    )

    invoice = db.relationship("Invoice", back_populates="transactions")


class CustomerPointTransaction(db.Model):
    __tablename__ = "customer_point_transaction"

    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(
        db.Integer,
        db.ForeignKey("customer.id"),
        nullable=False,
        index=True,
    )
    order_id = db.Column(
        db.Integer,
        db.ForeignKey("order.id"),
        nullable=False,
        index=True,
    )
    invoice_id = db.Column(
        db.Integer,
        db.ForeignKey("invoice.id"),
        nullable=True,
    )
    transaction_type = db.Column(db.String(30), nullable=False)
    points = db.Column(db.Integer, nullable=False)
    note = db.Column(db.Unicode(255))
    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=utc_now,
    )

    customer = db.relationship(
        "Customer",
        back_populates="point_transactions",
    )
    order = db.relationship("Order")
    invoice = db.relationship("Invoice")


class SalesAuditLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    entity_type = db.Column(db.String(20), nullable=False, index=True)
    entity_id = db.Column(db.Integer, nullable=False, index=True)
    action = db.Column(db.String(40), nullable=False)
    actor_user_id = db.Column(db.Integer)
    actor_name = db.Column(db.Unicode(120), nullable=False)
    actor_role = db.Column(db.String(20))
    summary = db.Column(db.Unicode(255), nullable=False)
    details_json = db.Column(db.Text)
    created_at = db.Column(
        db.DateTime,
        default=utc_now,
        nullable=False
    )


class ImportSlip(db.Model):
    """Phiếu nhập kho."""

    id = db.Column(db.Integer, primary_key=True)
    slip_code = db.Column(db.String(30), unique=True, nullable=False)

    supplier_id = db.Column(
        db.Integer,
        db.ForeignKey("supplier.id"),
        nullable=True
    )

    supplier = db.relationship("Supplier", backref="import_slips")

    total_amount = db.Column(
        db.Numeric(15, 2),
        nullable=False,
        default=0
    )

    note = db.Column(db.Unicode(255))

    created_at = db.Column(
        db.DateTime,
        default=utc_now,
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
        default=utc_now,
        nullable=False
    )

    ingredient = db.relationship("Ingredient")


class IngredientBatch(db.Model):
    """Theo dõi từng lô nguyên liệu và hạn sử dụng."""

    id = db.Column(db.Integer, primary_key=True)
    batch_code = db.Column(db.String(50), unique=True, nullable=False)

    ingredient_id = db.Column(
        db.Integer,
        db.ForeignKey("ingredient.id"),
        nullable=False
    )

    import_slip_detail_id = db.Column(
        db.Integer,
        db.ForeignKey("import_slip_detail.id"),
        nullable=True
    )

    received_quantity = db.Column(db.Float, nullable=False)
    remaining_quantity = db.Column(db.Float, nullable=False)
    expiry_date = db.Column(db.Date, nullable=False)

    received_at = db.Column(
        db.DateTime,
        default=utc_now,
        nullable=False
    )

    ingredient = db.relationship("Ingredient", backref="batches")
    import_slip_detail = db.relationship("ImportSlipDetail")


class ExportSlip(db.Model):
    """Phiếu xuất kho nguyên liệu."""

    __tablename__ = "export_slip"

    id = db.Column(db.Integer, primary_key=True)

    slip_code = db.Column(
        db.String(30),
        unique=True,
        nullable=False
    )

    reason = db.Column(db.Unicode(255), nullable=False)
    note = db.Column(db.Unicode(255))

    created_at = db.Column(
        db.DateTime,
        default=utc_now,
        nullable=False
    )

    details = db.relationship(
        "ExportSlipDetail",
        backref="export_slip",
        cascade="all, delete-orphan"
    )


class ExportSlipDetail(db.Model):
    """Chi tiết nguyên liệu trong phiếu xuất."""

    __tablename__ = "export_slip_detail"

    id = db.Column(db.Integer, primary_key=True)

    export_slip_id = db.Column(
        db.Integer,
        db.ForeignKey("export_slip.id"),
        nullable=False
    )

    ingredient_id = db.Column(
        db.Integer,
        db.ForeignKey("ingredient.id"),
        nullable=False
    )

    quantity = db.Column(db.Float, nullable=False)

    ingredient = db.relationship("Ingredient")


class DiscardSlip(db.Model):
    """Phiếu hủy nguyên liệu."""

    __tablename__ = "discard_slip"

    id = db.Column(db.Integer, primary_key=True)
    slip_code = db.Column(db.String(30), unique=True, nullable=False)
    ingredient_id = db.Column(
        db.Integer,
        db.ForeignKey("ingredient.id"),
        nullable=False
    )
    employee_name = db.Column(db.Unicode(120), nullable=False)
    quantity = db.Column(db.Float, nullable=False)
    reason = db.Column(db.Unicode(255), nullable=False)
    discarded_on = db.Column(db.Date, nullable=False)
    created_at = db.Column(
        db.DateTime,
        default=utc_now,
        nullable=False
    )

    ingredient = db.relationship("Ingredient", backref="discard_slips")


class StocktakeSlip(db.Model):
    """Phiếu kiểm kho nguyên liệu."""

    __tablename__ = "stocktake_slip"

    id = db.Column(db.Integer, primary_key=True)
    slip_code = db.Column(db.String(30), unique=True, nullable=False)
    checked_by = db.Column(db.Unicode(120), nullable=False)
    reason = db.Column(db.Unicode(255), nullable=False)
    note = db.Column(db.Unicode(255))
    created_at = db.Column(
        db.DateTime,
        default=utc_now,
        nullable=False
    )

    details = db.relationship(
        "StocktakeSlipDetail",
        backref="stocktake_slip",
        cascade="all, delete-orphan"
    )


class StocktakeSlipDetail(db.Model):
    """Chi tiết kiểm kê từng nguyên liệu."""

    __tablename__ = "stocktake_slip_detail"

    id = db.Column(db.Integer, primary_key=True)

    stocktake_slip_id = db.Column(
        db.Integer,
        db.ForeignKey("stocktake_slip.id"),
        nullable=False
    )

    ingredient_id = db.Column(
        db.Integer,
        db.ForeignKey("ingredient.id"),
        nullable=False
    )

    system_quantity = db.Column(db.Float, nullable=False)
    actual_quantity = db.Column(db.Float, nullable=False)
    difference = db.Column(db.Float, nullable=False)

    ingredient = db.relationship("Ingredient")

    __table_args__ = (
        db.UniqueConstraint(
            "stocktake_slip_id",
            "ingredient_id",
            name="uq_stocktake_slip_ingredient"
        ),
    )
# ==================================================
# MODEL CA LÀM VIỆC
# ==================================================

class WorkShift(db.Model):
    __tablename__ = "work_shift"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.Unicode(80), nullable=False, unique=True)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    active = db.Column(db.Boolean, nullable=False, default=True)

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=utc_now
    )


# ==================================================
# MODEL PHÂN CA NHÂN VIÊN
# ==================================================

class ShiftAssignment(db.Model):
    __tablename__ = "shift_assignment"

    __table_args__ = (
        db.UniqueConstraint(
            "employee_id",
            "shift_id",
            "work_date",
            name="uq_employee_shift_date"
        ),
    )

    id = db.Column(db.Integer, primary_key=True)

    employee_id = db.Column(
        db.Integer,
        db.ForeignKey("employee.id"),
        nullable=False
    )

    shift_id = db.Column(
        db.Integer,
        db.ForeignKey("work_shift.id"),
        nullable=False
    )

    work_date = db.Column(db.Date, nullable=False)

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=utc_now
    )

    employee = db.relationship("Employee")
    shift = db.relationship("WorkShift")
    attendance = db.relationship(
        "ShiftAttendance",
        back_populates="assignment",
        uselist=False
    )


class ShiftAttendance(db.Model):
    __tablename__ = "shift_attendance"

    id = db.Column(db.Integer, primary_key=True)
    assignment_id = db.Column(
        db.Integer,
        db.ForeignKey("shift_assignment.id"),
        nullable=False,
        unique=True
    )
    check_in_at = db.Column(db.DateTime, nullable=False)
    check_out_at = db.Column(db.DateTime)
    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=utc_now
    )

    assignment = db.relationship(
        "ShiftAssignment",
        back_populates="attendance"
    )

class EmployeePayroll(db.Model):
    __tablename__ = "employee_payroll"

    id = db.Column(db.Integer, primary_key=True)

    employee_id = db.Column(
        db.Integer,
        db.ForeignKey("employee.id"),
        nullable=False
    )

    year = db.Column(db.Integer, nullable=False)
    month = db.Column(db.Integer, nullable=False)

    # Lương cơ bản được lưu tại thời điểm lập bảng lương
    base_salary = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    bonus = db.Column(db.Integer, nullable=False, default=0)
    allowance = db.Column(db.Integer, nullable=False, default=0)
    deduction = db.Column(db.Integer, nullable=False, default=0)
    net_salary = db.Column(db.Integer, nullable=False, default=0)

    is_paid = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=utc_now
    )

    employee = db.relationship("Employee")

    __table_args__ = (
        db.UniqueConstraint(
            "employee_id",
            "year",
            "month",
            name="uq_employee_payroll_period"
        ),
        db.CheckConstraint(
            "month >= 1 AND month <= 12",
            name="ck_employee_payroll_month"
        ),
        db.CheckConstraint(
            "base_salary >= 0 AND bonus >= 0 "
            "AND allowance >= 0 AND deduction >= 0 "
            "AND net_salary >= 0",
            name="ck_employee_payroll_amounts"
        ),
    )


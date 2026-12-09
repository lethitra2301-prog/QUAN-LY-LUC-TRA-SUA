
from flask import Blueprint, render_template, request, redirect, url_for, flash
from extensions import db
from models import Order, OrderItem, Product, Customer, Employee
from utils import login_required

orders_bp = Blueprint("orders", __name__, url_prefix="/orders")


# DANH SÁCH ĐƠN HÀNG
@orders_bp.route("/")
@login_required
def index():
    orders = Order.query.order_by(Order.created_at.desc()).all()

    return render_template(
        "orders.html",
        orders=orders
    )


# TẠO ĐƠN HÀNG
@orders_bp.route("/add", methods=["GET", "POST"])
@login_required
def add():
    products = Product.query.filter_by(active=True).order_by(Product.name).all()
    customers = Customer.query.order_by(Customer.name).all()
    employees = Employee.query.filter_by(active=True).order_by(Employee.name).all()

    if request.method == "POST":
        # Lấy thông tin khách hàng và nhân viên
        try:
            customer_id = request.form.get("customer_id") or None
            employee_id = request.form.get("employee_id") or None

            customer_id = int(customer_id) if customer_id else None
            employee_id = int(employee_id) if employee_id else None

        except ValueError:
            flash("Thông tin khách hàng hoặc nhân viên không hợp lệ!", "danger")
            return render_template(
                "order_form.html",
                products=products,
                customers=customers,
                employees=employees
            )

        # Kiểm tra khách hàng
        if customer_id and not db.session.get(Customer, customer_id):
            flash("Khách hàng không tồn tại!", "danger")
            return redirect(url_for("orders.add"))

        # Kiểm tra nhân viên
        if employee_id and not db.session.get(Employee, employee_id):
            flash("Nhân viên không tồn tại!", "danger")
            return redirect(url_for("orders.add"))

        # Lấy danh sách sản phẩm được chọn
        product_ids = request.form.getlist("product_id")

        selected_items = []
        total = 0

        for product_id in product_ids:
            try:
                product_id = int(product_id)
                quantity = int(
                    request.form.get(f"quantity_{product_id}", "0")
                )

            except ValueError:
                flash("Sản phẩm hoặc số lượng không hợp lệ!", "danger")
                return redirect(url_for("orders.add"))

            product = db.session.get(Product, product_id)

            # Kiểm tra sản phẩm
            if not product or not product.active:
                flash("Sản phẩm không tồn tại hoặc đã ngừng kinh doanh!", "danger")
                return redirect(url_for("orders.add"))

            # Kiểm tra số lượng
            if quantity <= 0:
                flash("Số lượng sản phẩm phải lớn hơn 0!", "danger")
                return redirect(url_for("orders.add"))

            subtotal = product.price * quantity
            total += subtotal

            selected_items.append({
                "product": product,
                "quantity": quantity,
                "unit_price": product.price
            })

        # Phải chọn ít nhất một sản phẩm
        if not selected_items:
            flash("Vui lòng chọn ít nhất một sản phẩm!", "danger")
            return redirect(url_for("orders.add"))

        # Lưu đơn hàng vào database
        try:
            order = Order(
                customer_id=customer_id,
                employee_id=employee_id,
                total=total,
                status="Chờ xử lý"
            )

            db.session.add(order)
            db.session.flush()

            # Lưu từng sản phẩm trong đơn hàng
            for item in selected_items:
                order_item = OrderItem(
                    order_id=order.id,
                    product_id=item["product"].id,
                    quantity=item["quantity"],
                    unit_price=item["unit_price"]
                )

                db.session.add(order_item)

            db.session.commit()

            flash("Tạo đơn hàng thành công!", "success")
            return redirect(url_for("orders.index"))

        except Exception:
            db.session.rollback()
            flash("Có lỗi xảy ra khi lưu đơn hàng!", "danger")

    return render_template(
        "order_form.html",
        products=products,
        customers=customers,
        employees=employees
    )


# XEM CHI TIẾT ĐƠN HÀNG
@orders_bp.route("/<int:order_id>")
@login_required
def detail(order_id):
    order = Order.query.get_or_404(order_id)

    return render_template(
        "order_detail.html",
        order=order
    )


# CẬP NHẬT TRẠNG THÁI ĐƠN HÀNG
@orders_bp.route("/<int:order_id>/status", methods=["POST"])
@login_required
def update_status(order_id):
    order = Order.query.get_or_404(order_id)

    status = request.form.get("status", "").strip()

    allowed_statuses = [
        "Chờ xử lý",
        "Đang chuẩn bị",
        "Hoàn thành",
        "Đã hủy"
    ]

    if status not in allowed_statuses:
        flash("Trạng thái đơn hàng không hợp lệ!", "danger")

    else:
        order.status = status
        db.session.commit()

        flash("Cập nhật trạng thái đơn hàng thành công!", "success")

    return redirect(
        url_for("orders.detail", order_id=order.id)
    )

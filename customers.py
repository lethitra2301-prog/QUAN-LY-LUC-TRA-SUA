
import re

from flask import Blueprint, render_template, request, redirect, url_for, flash
from extensions import db
from models import Customer, Order
from utils import login_required

customers_bp = Blueprint("customers", __name__, url_prefix="/customers")


# Hiển thị và tìm kiếm khách hàng
@customers_bp.route("/")
@login_required
def index():
    q = request.args.get("q", "").strip()

    query = Customer.query

    if q:
        query = query.filter(
            db.or_(
                Customer.name.contains(q),
                Customer.phone.contains(q)
            )
        )

    customers = query.order_by(Customer.id.desc()).all()

    return render_template(
        "customers.html",
        customers=customers,
        customer=None
    )


# Thêm khách hàng và sửa thông tin khách hàng
@customers_bp.route("/add", methods=["GET", "POST"])
@customers_bp.route("/<int:item_id>/edit", methods=["GET", "POST"])
@login_required
def form(item_id=None):
    customer = Customer.query.get_or_404(item_id) if item_id else Customer()

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        phone = request.form.get("phone", "").strip()
        email = request.form.get("email", "").strip()
        address = request.form.get("address", "").strip()

        # Kiểm tra tên khách hàng
        if not name:
            flash("Vui lòng nhập tên khách hàng!", "error")

        # Kiểm tra định dạng email
        elif email and not re.fullmatch(
            r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
            email
        ):
            flash("Email không đúng định dạng!", "error")

        else:
            # Kiểm tra số điện thoại đã tồn tại chưa
            existing = None

            if phone:
                existing = Customer.query.filter(
                    Customer.phone == phone,
                    Customer.id != customer.id
                ).first()

            if existing:
                flash(
                    "Số điện thoại này đã được sử dụng!",
                    "error"
                )

            else:
                customer.name = name
                customer.phone = phone or None
                customer.email = email or None
                customer.address = address or None

                db.session.add(customer)
                db.session.commit()

                flash(
                    "Lưu thông tin khách hàng thành công!",
                    "success"
                )

                return redirect(url_for("customers.index"))

    customers = Customer.query.order_by(Customer.id.desc()).all()

    return render_template(
        "customers.html",
        customers=customers,
        customer=customer
    )


# Xóa khách hàng
@customers_bp.route("/<int:item_id>/delete", methods=["POST"])
@login_required
def delete(item_id):
    customer = Customer.query.get_or_404(item_id)

    # Không xóa khách hàng đã phát sinh đơn hàng
    order = Order.query.filter_by(customer_id=customer.id).first()

    if order:
        flash(
            "Không thể xóa khách hàng đã có đơn hàng!",
            "error"
        )
    else:
        db.session.delete(customer)
        db.session.commit()

        flash(
            "Đã xóa khách hàng thành công!",
            "success"
        )

    return redirect(url_for("customers.index"))
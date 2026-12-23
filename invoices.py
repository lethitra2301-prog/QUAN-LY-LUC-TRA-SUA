from datetime import datetime
from uuid import uuid4

from flask import Blueprint, flash, redirect, render_template, request, url_for
from sqlalchemy.exc import IntegrityError
from sqlalchemy import or_

from extensions import db
from models import Customer, Invoice, Order
from utils import login_required


invoice_bp = Blueprint("invoices", __name__, url_prefix="/invoices")


@invoice_bp.route("/")
@login_required
def index():
    keyword = request.args.get("keyword", "").strip()
    status = request.args.get("status", "").strip()

    query = Invoice.query.join(Invoice.order).outerjoin(Order.customer)

    if keyword:
        search = f"%{keyword}%"
        conditions = [
            Invoice.invoice_code.ilike(search),
            Customer.name.ilike(search),
            Customer.phone.ilike(search),
        ]
        order_id = keyword.lstrip("#")
        if order_id.isdigit():
            conditions.append(Order.id == int(order_id))
        query = query.filter(or_(*conditions))

    if status in {"paid", "unpaid"}:
        query = query.filter(Invoice.payment_status == status)
    elif status:
        flash("Trạng thái thanh toán không hợp lệ.", "danger")
        status = ""

    invoices = query.order_by(Invoice.issued_at.desc()).all()
    return render_template(
        "invoices/list.html",
        invoices=invoices,
        keyword=keyword,
        selected_status=status,
    )


@invoice_bp.route("/create/<int:order_id>", methods=["GET", "POST"])
@login_required
def create(order_id):
    order = Order.query.get_or_404(order_id)

    if order.invoice:
        flash("Đơn hàng này đã có hóa đơn.", "warning")
        return redirect(
            url_for("invoices.detail", invoice_id=order.invoice.id)
        )

    if request.method == "POST":
        try:
            discount = int(request.form.get("discount_amount", "0"))
        except ValueError:
            flash("Mức giảm giá không hợp lệ.", "danger")
            return redirect(url_for("invoices.create", order_id=order.id))

        payment_method = request.form.get("payment_method", "cash")
        if discount < 0 or discount > order.total:
            flash("Mức giảm giá không hợp lệ.", "danger")
            return redirect(url_for("invoices.create", order_id=order.id))

        if payment_method not in {"cash", "card", "transfer"}:
            flash("Phương thức thanh toán không hợp lệ.", "danger")
            return redirect(url_for("invoices.create", order_id=order.id))

        invoice = Invoice(
            invoice_code=f"TMP-{uuid4().hex[:16]}",
            order=order,
            subtotal=order.total,
            discount_amount=discount,
            total_amount=order.total - discount,
            payment_method=payment_method,
            note=request.form.get("note", "").strip()[:255],
        )

        db.session.add(invoice)

        try:
            db.session.flush()
            invoice.invoice_code = f"HD{invoice.id:06d}"
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("Không thể tạo hóa đơn cho đơn hàng này.", "danger")
            return redirect(url_for("invoices.create", order_id=order.id))

        flash("Tạo hóa đơn thành công.", "success")
        return redirect(
            url_for("invoices.detail", invoice_id=invoice.id)
        )

    return render_template("invoices/create.html", order=order)


@invoice_bp.route("/<int:invoice_id>")
@login_required
def detail(invoice_id):
    invoice = Invoice.query.get_or_404(invoice_id)
    return render_template("invoices/detail.html", invoice=invoice)


@invoice_bp.route("/<int:invoice_id>/pay", methods=["POST"])
@login_required
def pay(invoice_id):
    invoice = Invoice.query.get_or_404(invoice_id)

    if invoice.payment_status == "paid":
        flash("Hóa đơn này đã được thanh toán.", "warning")
    else:
        invoice.payment_status = "paid"
        invoice.paid_at = datetime.utcnow()
        db.session.commit()
        flash("Đã xác nhận thanh toán hóa đơn.", "success")

    return redirect(
        url_for("invoices.detail", invoice_id=invoice.id)
    )

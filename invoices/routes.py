from flask import (
    render_template, request, redirect,
    url_for, flash
)

from . import invoice_bp
from .services import (
    ensure_invoice_schema,
    get_invoice_list,
    get_invoice_detail,
    create_invoice,
    mark_invoice_paid,
)


@invoice_bp.route("/", methods=["GET"], endpoint="index")
def list_invoices():
    ensure_invoice_schema()
    invoices = get_invoice_list()

    return render_template(
        "invoices/list.html",
        invoices=invoices
    )


@invoice_bp.route("/create/<int:order_id>", methods=["GET", "POST"])
def create_order_invoice(order_id):
    ensure_invoice_schema()

    if request.method == "POST":
        discount_amount = request.form.get("discount_amount", "0")
        payment_method = request.form.get("payment_method", "cash")
        note = request.form.get("note", "")

        try:
            invoice_id = create_invoice(
                order_id=order_id,
                discount_amount=discount_amount,
                payment_method=payment_method,
                note=note
            )

            flash("Tạo hóa đơn thành công!", "success")
            return redirect(
                url_for("invoices.invoice_detail", invoice_id=invoice_id)
            )

        except ValueError as error:
            flash(str(error), "danger")

    from database import get_db
    db = get_db()

    order = db.execute(
        """
        SELECT
            o.*,
            COALESCE(c.name, 'Khách lẻ') AS customer_name
        FROM orders o
        LEFT JOIN customers c ON c.id = o.customer_id
        WHERE o.id = ?
        """,
        (order_id,)
    ).fetchone()

    if order is None:
        flash("Không tìm thấy đơn hàng.", "warning")
        return redirect(url_for("orders.index"))

    return render_template(
        "invoices/create.html",
        order=order
    )


@invoice_bp.route("/<int:invoice_id>", methods=["GET"])
def invoice_detail(invoice_id):
    ensure_invoice_schema()
    invoice, items = get_invoice_detail(invoice_id)

    if invoice is None:
        flash("Không tìm thấy hóa đơn.", "warning")
        return redirect(url_for("invoices.index"))

    return render_template(
        "invoices/detail.html",
        invoice=invoice,
        items=items
    )


@invoice_bp.route("/<int:invoice_id>/pay", methods=["POST"])
def pay_invoice(invoice_id):
    ensure_invoice_schema()

    try:
        mark_invoice_paid(invoice_id)
        flash("Đã xác nhận thanh toán hóa đơn.", "success")
    except ValueError as error:
        flash(str(error), "warning")

    return redirect(
        url_for("invoices.invoice_detail", invoice_id=invoice_id)
    )

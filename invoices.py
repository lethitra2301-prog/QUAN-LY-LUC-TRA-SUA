import csv
import io
import smtplib
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

from flask import (
    Blueprint, Response, current_app, flash, redirect, render_template,
    request, send_file, url_for
)
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
)
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import joinedload, selectinload

from extensions import db
from email_service import SMTPConfigurationError, send_invoice_email
from loyalty import restore_order_redemption, sync_invoice_points
from models import (
    Customer, Invoice, InvoiceTransaction, Order, OrderItem, SalesAuditLog,
    utc_now
)
from sales_audit import record_sales_event
from utils import admin_required, login_required


invoice_bp = Blueprint("invoices", __name__, url_prefix="/invoices")

PAYMENT_METHOD_LABELS = {
    "cash": "Tiền mặt",
    "card": "Thẻ",
    "transfer": "Chuyển khoản",
}
PAYMENT_STATUS_LABELS = {
    "unpaid": "Chưa thanh toán",
    "partial": "Thanh toán một phần",
    "paid": "Đã thanh toán",
    "refunded": "Đã hoàn tiền",
    "cancelled": "Đã hủy",
}
VIETNAM_TIMEZONE = timezone(timedelta(hours=7))


def _to_vietnam_datetime(value):
    if value is None:
        return None

    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)

    return value.astimezone(VIETNAM_TIMEZONE)


def _vietnam_datetime_to_utc_naive(value):
    if value.tzinfo is None:
        value = value.replace(tzinfo=VIETNAM_TIMEZONE)

    return value.astimezone(timezone.utc).replace(tzinfo=None)


def filter_invoices():
    keyword = request.args.get("keyword", "").strip()
    status = request.args.get("status", "").strip()
    from_date = request.args.get("from_date", "").strip()
    to_date = request.args.get("to_date", "").strip()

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

    allowed_statuses = {
        "unpaid", "partial", "paid", "refunded", "cancelled"
    }
    if status in allowed_statuses:
        query = query.filter(Invoice.payment_status == status)
    elif status:
        flash("Trạng thái thanh toán không hợp lệ.", "danger")
        status = ""

    start_date = None
    end_date = None
    if from_date:
        try:
            start_date = datetime.strptime(from_date, "%Y-%m-%d")
        except ValueError:
            flash("Ngày bắt đầu không hợp lệ.", "danger")
            from_date = ""

    if to_date:
        try:
            end_date = datetime.strptime(to_date, "%Y-%m-%d")
        except ValueError:
            flash("Ngày kết thúc không hợp lệ.", "danger")
            to_date = ""

    if start_date and end_date and start_date > end_date:
        flash("Ngày bắt đầu không được sau ngày kết thúc.", "danger")
        from_date = ""
        to_date = ""
        start_date = None
        end_date = None

    if start_date:
        query = query.filter(
            Invoice.issued_at >= _vietnam_datetime_to_utc_naive(start_date)
        )
    if end_date:
        query = query.filter(
            Invoice.issued_at
            < _vietnam_datetime_to_utc_naive(
                end_date + timedelta(days=1)
            )
        )

    sort_options = {
        "date_desc": Invoice.issued_at.desc(),
        "date_asc": Invoice.issued_at.asc(),
        "total_desc": Invoice.total_amount.desc(),
        "total_asc": Invoice.total_amount.asc(),
    }
    sort = request.args.get("sort", "date_desc").strip()
    if sort not in sort_options:
        flash("Kiểu sắp xếp hóa đơn không hợp lệ.", "danger")
        sort = "date_desc"

    return (
        query, keyword, status, from_date, to_date, sort, sort_options[sort]
    )


def _invoice_audit_snapshot(invoice):
    return {
        "payment_status": invoice.payment_status,
        "payment_method": invoice.payment_method,
        "total_amount": invoice.total_amount,
        "amount_paid": invoice.amount_paid,
        "amount_refunded": invoice.amount_refunded,
        "balance_due": invoice.balance_due,
    }


@invoice_bp.route("/")
@login_required
def index():
    query, keyword, status, from_date, to_date, sort, sort_expression = (
        filter_invoices()
    )
    try:
        page = max(1, int(request.args.get("page", 1)))
    except (TypeError, ValueError):
        page = 1

    pagination = query.options(
        joinedload(Invoice.order).joinedload(Order.customer),
        selectinload(Invoice.transactions),
    ).order_by(
        sort_expression,
        Invoice.id.desc(),
    ).paginate(page=page, per_page=10, error_out=False)

    return render_template(
        "invoices/list.html",
        invoices=pagination.items,
        pagination=pagination,
        keyword=keyword,
        selected_status=status,
        from_date=from_date,
        to_date=to_date,
        sort=sort,
        to_vietnam_datetime=_to_vietnam_datetime,
    )


@invoice_bp.route("/export")
@login_required
def export():
    query, _, _, _, _, _, sort_expression = filter_invoices()
    invoices = query.options(
        joinedload(Invoice.order).joinedload(Order.customer),
        selectinload(Invoice.transactions),
    ).order_by(sort_expression, Invoice.id.desc()).all()

    output = io.StringIO()
    output.write("\ufeff")
    writer = csv.writer(output)
    writer.writerow([
        "Mã hóa đơn",
        "Mã đơn hàng",
        "Khách hàng",
        "Số điện thoại",
        "Ngày lập",
        "Tạm tính",
        "Giảm giá",
        "Tổng thanh toán",
        "Đã thanh toán",
        "Đã hoàn tiền",
        "Còn nợ",
        "Phương thức thanh toán",
        "Trạng thái thanh toán",
    ])

    for invoice in invoices:
        writer.writerow([
            invoice.invoice_code,
            invoice.order.id,
            invoice.order.customer_display_name,
            invoice.order.customer_display_phone,
            _to_vietnam_datetime(invoice.issued_at).strftime(
                "%d/%m/%Y %H:%M"
            )
            if invoice.issued_at else "",
            invoice.subtotal,
            invoice.discount_amount,
            invoice.total_amount,
            invoice.net_paid,
            invoice.amount_refunded,
            invoice.balance_due,
            PAYMENT_METHOD_LABELS.get(
                invoice.payment_method, invoice.payment_method
            ),
            PAYMENT_STATUS_LABELS.get(
                invoice.payment_status, invoice.payment_status
            ),
        ])

    response = Response(
        output.getvalue(),
        content_type="text/csv; charset=utf-8",
    )
    response.headers["Content-Disposition"] = (
        "attachment; filename=danhsach_hoadon.csv"
    )
    return response


@invoice_bp.route("/create/<int:order_id>", methods=["GET", "POST"])
@login_required
def create(order_id):
    order = db.get_or_404(Order, order_id)

    if order.status == "Đã hủy":
        flash("Không thể lập hóa đơn cho đơn hàng đã hủy.", "warning")
        return redirect(url_for("orders.detail", order_id=order.id))

    if order.invoice:
        flash("Đơn hàng này đã có hóa đơn.", "warning")
        return redirect(
            url_for("invoices.detail", invoice_id=order.invoice.id)
        )

    if request.method == "POST":
        subtotal = order.subtotal
        discount = order.discount_amount
        total_amount = order.total
        note = request.form.get("note", "").strip()
        if order.details and order.details.coupon_code:
            coupon_note = f"Mã giảm giá: {order.details.coupon_code}"
            note = f"{coupon_note}. {note}" if note else coupon_note

        invoice = Invoice(
            invoice_code=f"TMP-{uuid4().hex[:16]}",
            order=order,
            subtotal=subtotal,
            discount_amount=discount,
            total_amount=total_amount,
            payment_method=order.payment_method,
            payment_status="paid" if total_amount == 0 else "unpaid",
            paid_at=utc_now() if total_amount == 0 else None,
            note=note[:255] or None,
        )

        db.session.add(invoice)

        try:
            db.session.flush()
            invoice.invoice_code = f"HD{invoice.id:06d}"
            record_sales_event(
                "invoice",
                invoice.id,
                "created",
                f"Đã lập hóa đơn cho đơn hàng #{order.id}.",
                after=_invoice_audit_snapshot(invoice),
            )
            sync_invoice_points(invoice)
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
    invoice = Invoice.query.options(
        joinedload(Invoice.order).joinedload(Order.customer),
        joinedload(Invoice.order).joinedload(Order.details),
        joinedload(Invoice.order).selectinload(Order.items).joinedload(
            OrderItem.product
        ),
        selectinload(Invoice.transactions),
    ).filter(Invoice.id == invoice_id).first_or_404()
    audit_logs = SalesAuditLog.query.filter_by(
        entity_type="invoice",
        entity_id=invoice.id,
    ).order_by(SalesAuditLog.created_at.desc()).limit(50).all()
    return render_template(
        "invoices/detail.html",
        invoice=invoice,
        audit_logs=audit_logs,
        to_vietnam_datetime=_to_vietnam_datetime,
    )


def _refresh_payment_status(invoice):
    if invoice.payment_status == "cancelled":
        return
    if invoice.total_amount == 0:
        invoice.payment_status = "paid"
        invoice.paid_at = invoice.paid_at or utc_now()
    elif invoice.net_paid >= invoice.total_amount:
        invoice.payment_status = "paid"
        invoice.paid_at = invoice.paid_at or utc_now()
    elif invoice.net_paid > 0:
        invoice.payment_status = "partial"
    elif invoice.amount_refunded > 0:
        invoice.payment_status = "refunded"
    else:
        invoice.payment_status = "unpaid"


@invoice_bp.route("/<int:invoice_id>/pay", methods=["POST"])
@login_required
def pay(invoice_id):
    invoice = Invoice.query.options(
        selectinload(Invoice.transactions)
    ).filter(Invoice.id == invoice_id).first_or_404()
    if invoice.payment_status in {"cancelled", "refunded"}:
        flash("Không thể thanh toán hóa đơn đã hủy hoặc hoàn tiền.", "warning")
        return redirect(url_for("invoices.detail", invoice_id=invoice.id))
    if invoice.balance_due <= 0:
        flash("Hóa đơn này đã được thanh toán đủ.", "warning")
        return redirect(url_for("invoices.detail", invoice_id=invoice.id))

    raw_amount = request.form.get("amount", "").strip()
    try:
        amount = int(raw_amount) if raw_amount else invoice.balance_due
    except ValueError:
        flash("Số tiền thanh toán không hợp lệ.", "danger")
        return redirect(url_for("invoices.detail", invoice_id=invoice.id))

    payment_method = request.form.get(
        "payment_method", invoice.payment_method
    ).strip()
    if payment_method not in {"cash", "card", "transfer"}:
        flash("Phương thức thanh toán không hợp lệ.", "danger")
        return redirect(url_for("invoices.detail", invoice_id=invoice.id))
    if amount <= 0 or amount > invoice.balance_due:
        flash(
            f"Số tiền phải lớn hơn 0 và không vượt quá "
            f"{invoice.balance_due:,.0f} đ còn nợ.",
            "danger"
        )
        return redirect(url_for("invoices.detail", invoice_id=invoice.id))

    before = _invoice_audit_snapshot(invoice)
    invoice.transactions.append(InvoiceTransaction(
        transaction_type="payment",
        amount=amount,
        payment_method=payment_method,
        note=request.form.get("note", "").strip()[:255] or None,
    ))
    invoice.payment_method = payment_method
    _refresh_payment_status(invoice)
    try:
        sync_invoice_points(invoice)
        record_sales_event(
            "invoice",
            invoice.id,
            "payment_recorded",
            f"Đã ghi nhận thanh toán {amount:,.0f} đ.",
            before=before,
            after=_invoice_audit_snapshot(invoice),
        )
        db.session.commit()
        flash("Đã ghi nhận thanh toán.", "success")
    except SQLAlchemyError:
        db.session.rollback()
        flash("Không thể ghi nhận thanh toán.", "danger")

    return redirect(
        url_for("invoices.detail", invoice_id=invoice.id)
    )


@invoice_bp.route("/<int:invoice_id>/method", methods=["POST"])
@login_required
def update_payment_method(invoice_id):
    invoice = db.get_or_404(Invoice, invoice_id)
    payment_method = request.form.get("payment_method", "").strip()
    if payment_method not in {"cash", "card", "transfer"}:
        flash("Phương thức thanh toán không hợp lệ.", "danger")
        return redirect(url_for("invoices.detail", invoice_id=invoice.id))
    if invoice.payment_status in {"cancelled", "refunded"}:
        flash("Không thể đổi phương thức của hóa đơn đã hủy hoặc hoàn tiền.", "warning")
        return redirect(url_for("invoices.detail", invoice_id=invoice.id))

    before = _invoice_audit_snapshot(invoice)
    invoice.payment_method = payment_method
    try:
        record_sales_event(
            "invoice",
            invoice.id,
            "payment_method_changed",
            f"Đã đổi phương thức thanh toán sang "
            f"{PAYMENT_METHOD_LABELS[payment_method]}.",
            before=before,
            after=_invoice_audit_snapshot(invoice),
        )
        db.session.commit()
        flash("Đã cập nhật phương thức thanh toán.", "success")
    except SQLAlchemyError:
        db.session.rollback()
        flash("Không thể cập nhật phương thức thanh toán.", "danger")
    return redirect(url_for("invoices.detail", invoice_id=invoice.id))


@invoice_bp.route("/<int:invoice_id>/refund", methods=["POST"])
@admin_required
def refund(invoice_id):
    invoice = Invoice.query.options(
        selectinload(Invoice.transactions)
    ).filter(Invoice.id == invoice_id).first_or_404()
    if invoice.payment_status == "cancelled":
        flash("Không thể hoàn tiền cho hóa đơn đã hủy.", "warning")
        return redirect(url_for("invoices.detail", invoice_id=invoice.id))

    try:
        amount = int(request.form.get("amount", ""))
    except ValueError:
        flash("Số tiền hoàn không hợp lệ.", "danger")
        return redirect(url_for("invoices.detail", invoice_id=invoice.id))

    reason = request.form.get("reason", "").strip()
    if amount <= 0 or amount > invoice.net_paid:
        flash(
            f"Số tiền hoàn phải từ 1 đến {invoice.net_paid:,.0f} đ.",
            "danger"
        )
        return redirect(url_for("invoices.detail", invoice_id=invoice.id))
    if not reason or len(reason) > 255:
        flash("Vui lòng nhập lý do hoàn tiền (tối đa 255 ký tự).", "danger")
        return redirect(url_for("invoices.detail", invoice_id=invoice.id))

    before = _invoice_audit_snapshot(invoice)
    has_payment_record = any(
        transaction.transaction_type == "payment"
        for transaction in invoice.transactions
    )
    if invoice.payment_status == "paid" and not has_payment_record:
        invoice.transactions.append(InvoiceTransaction(
            transaction_type="payment",
            amount=invoice.total_amount,
            payment_method=invoice.payment_method,
            note="Số thanh toán trước khi ghi nhận giao dịch chi tiết.",
        ))
    invoice.transactions.append(InvoiceTransaction(
        transaction_type="refund",
        amount=amount,
        payment_method=invoice.payment_method,
        note=reason,
    ))
    _refresh_payment_status(invoice)
    try:
        sync_invoice_points(invoice)
        if (
            invoice.total_amount > 0
            and invoice.amount_refunded >= invoice.total_amount
        ):
            restore_order_redemption(
                invoice.order,
                "Hoàn điểm khi hóa đơn được hoàn tiền đầy đủ.",
            )
        record_sales_event(
            "invoice",
            invoice.id,
            "refund_recorded",
            f"Đã hoàn tiền {amount:,.0f} đ. Lý do: {reason}",
            before=before,
            after=_invoice_audit_snapshot(invoice),
        )
        db.session.commit()
        flash("Đã ghi nhận hoàn tiền.", "success")
    except SQLAlchemyError:
        db.session.rollback()
        flash("Không thể ghi nhận hoàn tiền.", "danger")
    return redirect(url_for("invoices.detail", invoice_id=invoice.id))


@invoice_bp.route("/<int:invoice_id>/cancel", methods=["POST"])
@admin_required
def cancel(invoice_id):
    invoice = Invoice.query.options(
        selectinload(Invoice.transactions)
    ).filter(Invoice.id == invoice_id).first_or_404()
    reason = request.form.get("reason", "").strip()

    if invoice.payment_status == "cancelled":
        flash("Hóa đơn đã được hủy.", "warning")
        return redirect(url_for("invoices.detail", invoice_id=invoice.id))
    if invoice.net_paid > 0:
        flash("Cần hoàn hết tiền đã thu trước khi hủy hóa đơn.", "warning")
        return redirect(url_for("invoices.detail", invoice_id=invoice.id))
    if not reason or len(reason) > 255:
        flash("Vui lòng nhập lý do hủy (tối đa 255 ký tự).", "danger")
        return redirect(url_for("invoices.detail", invoice_id=invoice.id))

    before = _invoice_audit_snapshot(invoice)
    invoice.payment_status = "cancelled"
    invoice.transactions.append(InvoiceTransaction(
        transaction_type="cancellation",
        amount=0,
        payment_method=invoice.payment_method,
        note=reason,
    ))
    try:
        record_sales_event(
            "invoice",
            invoice.id,
            "cancelled",
            f"Đã hủy hóa đơn. Lý do: {reason}",
            before=before,
            after=_invoice_audit_snapshot(invoice),
        )
        db.session.commit()
        flash("Đã hủy hóa đơn.", "success")
    except SQLAlchemyError:
        db.session.rollback()
        flash("Không thể hủy hóa đơn.", "danger")
    return redirect(url_for("invoices.detail", invoice_id=invoice.id))


def _render_invoice_pdf(invoice):
    font_dir = Path(__file__).parent / "static" / "fonts"
    vietnamese_font = font_dir / "NotoSans.ttf"
    registered_fonts = set(pdfmetrics.getRegisteredFontNames())
    if "InvoiceSans" not in registered_fonts:
        pdfmetrics.registerFont(TTFont("InvoiceSans", str(vietnamese_font)))
    if "InvoiceSans-Bold" not in registered_fonts:
        pdfmetrics.registerFont(
            TTFont("InvoiceSans-Bold", str(vietnamese_font))
        )

    buffer = io.BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=16 * mm,
        leftMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title=f"Hóa đơn {invoice.invoice_code}",
    )
    base_styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "InvoiceTitle",
        parent=base_styles["Title"],
        fontName="InvoiceSans-Bold",
        alignment=TA_CENTER,
        fontSize=16,
    )
    normal_style = ParagraphStyle(
        "InvoiceNormal",
        parent=base_styles["Normal"],
        fontName="InvoiceSans",
        fontSize=9,
        leading=13,
    )
    bold_style = ParagraphStyle(
        "InvoiceBold",
        parent=normal_style,
        fontName="InvoiceSans-Bold",
    )

    from xml.sax.saxutils import escape

    def paragraph(value, style=normal_style):
        return Paragraph(escape(str(value or "")), style)

    details = invoice.order.details
    rows = [[
        paragraph("Sản phẩm", bold_style),
        paragraph("Đơn giá", bold_style),
        paragraph("SL", bold_style),
        paragraph("Thành tiền", bold_style),
    ]]
    for item in invoice.order.items:
        product_cell = [
            paragraph(
                item.product.name if item.product else "Sản phẩm đã xóa"
            )
        ]
        if item.customization:
            product_cell.append(paragraph(f"Tùy chỉnh: {item.customization}"))
        rows.append([
            product_cell,
            paragraph(f"{item.unit_price:,.0f} đ"),
            paragraph(item.quantity),
            paragraph(f"{item.unit_price * item.quantity:,.0f} đ"),
        ])

    story = [
        paragraph("QUÁN LỤC TRÀ SỮA", title_style),
        paragraph("HÓA ĐƠN BÁN HÀNG", title_style),
        Spacer(1, 5 * mm),
        paragraph(f"Mã hóa đơn: {invoice.invoice_code}", bold_style),
        paragraph(f"Mã đơn hàng: #{invoice.order.id}"),
        paragraph(
            "Ngày lập: "
            f"{_to_vietnam_datetime(invoice.issued_at):%d/%m/%Y %H:%M}"
        ),
        paragraph(
            f"Khách hàng: {invoice.order.customer_display_name}"
        ),
        paragraph(
            "Số điện thoại: "
            f"{invoice.order.customer_display_phone or '—'}"
        ),
        paragraph(
            "Địa chỉ giao hàng: "
            f"{details.delivery_address if details and details.delivery_address else 'Không yêu cầu giao hàng'}"
        ),
        Spacer(1, 4 * mm),
    ]

    item_table = Table(
        rows,
        colWidths=[78 * mm, 34 * mm, 15 * mm, 38 * mm],
        repeatRows=1,
    )
    item_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#fff0f5")),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#e7cad4")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.extend([
        item_table,
        Spacer(1, 5 * mm),
        paragraph(f"Tạm tính: {invoice.subtotal:,.0f} đ"),
        paragraph(f"Giảm giá: {invoice.discount_amount:,.0f} đ"),
        paragraph(f"Thuế: 0 đ"),
        paragraph(f"Tổng thanh toán: {invoice.total_amount:,.0f} đ", bold_style),
        paragraph(f"Đã thu: {invoice.net_paid:,.0f} đ"),
        paragraph(f"Đã hoàn: {invoice.amount_refunded:,.0f} đ"),
        paragraph(f"Còn nợ: {invoice.balance_due:,.0f} đ", bold_style),
        paragraph(
            "Phương thức: "
            f"{PAYMENT_METHOD_LABELS.get(invoice.payment_method, invoice.payment_method)}"
        ),
        paragraph(
            "Trạng thái: "
            f"{PAYMENT_STATUS_LABELS.get(invoice.payment_status, invoice.payment_status)}"
        ),
    ])
    if invoice.note:
        story.append(paragraph(f"Ghi chú: {invoice.note}"))

    document.build(story)
    return buffer.getvalue()


@invoice_bp.route("/<int:invoice_id>/pdf")
@login_required
def download_pdf(invoice_id):
    invoice = Invoice.query.options(
        joinedload(Invoice.order).joinedload(Order.customer),
        joinedload(Invoice.order).joinedload(Order.details),
        joinedload(Invoice.order).selectinload(Order.items).joinedload(
            OrderItem.product
        ),
        selectinload(Invoice.transactions),
    ).filter(Invoice.id == invoice_id).first_or_404()
    pdf_content = _render_invoice_pdf(invoice)
    return send_file(
        io.BytesIO(pdf_content),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"{invoice.invoice_code}.pdf",
    )


@invoice_bp.route("/<int:invoice_id>/email", methods=["POST"])
@login_required
def email_invoice(invoice_id):
    invoice = Invoice.query.options(
        joinedload(Invoice.order).joinedload(Order.customer),
        joinedload(Invoice.order).joinedload(Order.details),
        joinedload(Invoice.order).selectinload(Order.items).joinedload(
            OrderItem.product
        ),
        selectinload(Invoice.transactions),
    ).filter(Invoice.id == invoice_id).first_or_404()

    customer = invoice.order.customer
    if not customer or not customer.email:
        flash("Khách hàng chưa có địa chỉ email để nhận hóa đơn.", "warning")
        return redirect(url_for("invoices.detail", invoice_id=invoice.id))

    try:
        pdf_content = _render_invoice_pdf(invoice)
        send_invoice_email(
            customer.email,
            invoice.invoice_code,
            pdf_content,
        )
    except SMTPConfigurationError as error:
        flash(str(error), "danger")
        return redirect(url_for("invoices.detail", invoice_id=invoice.id))
    except (smtplib.SMTPException, OSError):
        current_app.logger.exception(
            "Could not email invoice %s.", invoice.invoice_code
        )
        flash(
            "Không gửi được hóa đơn. Hãy kiểm tra cấu hình và kết nối SMTP.",
            "danger"
        )
        return redirect(url_for("invoices.detail", invoice_id=invoice.id))

    record_sales_event(
        "invoice",
        invoice.id,
        "emailed",
        f"Đã gửi PDF hóa đơn đến {customer.email}.",
        after={"recipient": customer.email},
    )
    try:
        db.session.commit()
        flash("Đã gửi hóa đơn đến email khách hàng.", "success")
    except SQLAlchemyError:
        db.session.rollback()
        current_app.logger.exception(
            "Invoice %s was emailed but audit logging failed.",
            invoice.invoice_code,
        )
        flash(
            "Email đã gửi, nhưng không lưu được nhật ký thao tác.",
            "warning"
        )

    return redirect(url_for("invoices.detail", invoice_id=invoice.id))

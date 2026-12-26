from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from sqlalchemy.orm import selectinload

from extensions import db
from inventory import get_batch_expiry_alerts
from models import (
    Ingredient,
    Invoice,
    UserNotificationState,
    utc_now,
)
from utils import login_required


notifications_bp = Blueprint(
    "notifications",
    __name__,
    url_prefix="/notifications",
)


def get_user_notifications(user_id):
    notifications = []

    low_stock_ingredients = (
        Ingredient.query
        .filter(Ingredient.quantity <= Ingredient.min_quantity)
        .order_by(Ingredient.quantity.asc(), Ingredient.id.asc())
        .all()
    )
    for ingredient in low_stock_ingredients:
        notifications.append({
            "key": f"stock:ingredient:{ingredient.id}",
            "title": f"Nguyên liệu sắp hết: {ingredient.name}",
            "detail": (
                f"Còn {ingredient.quantity:g} {ingredient.unit}; "
                f"mức tối thiểu là {ingredient.min_quantity:g} "
                f"{ingredient.unit}."
            ),
            "kind": "Kho",
            "href": url_for("index"),
        })

    expiry_alerts = get_batch_expiry_alerts()
    for batch in expiry_alerts["expired_batches"]:
        notifications.append({
            "key": f"expiry:batch:{batch.id}",
            "title": f"Lô nguyên liệu đã hết hạn: {batch.batch_code}",
            "detail": (
                f"{batch.ingredient.name}: còn "
                f"{batch.remaining_quantity:g}; hạn dùng "
                f"{batch.expiry_date.strftime('%d/%m/%Y')}."
            ),
            "kind": "Hết hạn",
            "href": url_for("index"),
        })
    for batch in expiry_alerts["expiring_batches"]:
        notifications.append({
            "key": f"expiry:batch:{batch.id}",
            "title": f"Lô nguyên liệu sắp hết hạn: {batch.batch_code}",
            "detail": (
                f"{batch.ingredient.name}: còn "
                f"{batch.remaining_quantity:g}; hạn dùng "
                f"{batch.expiry_date.strftime('%d/%m/%Y')}."
            ),
            "kind": "Sắp hết hạn",
            "href": url_for("index"),
        })

    invoices = (
        Invoice.query
        .options(selectinload(Invoice.transactions))
        .filter(Invoice.payment_status.in_(("unpaid", "partial")))
        .order_by(Invoice.issued_at.asc(), Invoice.id.asc())
        .all()
    )
    for invoice in invoices:
        if invoice.balance_due <= 0:
            continue
        notifications.append({
            "key": f"invoice:unpaid:{invoice.id}",
            "title": f"Hóa đơn chưa thanh toán: {invoice.invoice_code}",
            "detail": f"Còn phải thu {invoice.balance_due:,} đ.",
            "kind": "Hóa đơn",
            "href": url_for("invoices.detail", invoice_id=invoice.id),
        })

    keys = [notification["key"] for notification in notifications]
    states = (
        UserNotificationState.query
        .filter(
            UserNotificationState.user_id == user_id,
            UserNotificationState.notification_key.in_(keys),
        )
        .all()
        if keys else []
    )
    states_by_key = {
        state.notification_key: state
        for state in states
    }

    visible_notifications = []
    unread_count = 0
    for notification in notifications:
        state = states_by_key.get(notification["key"])
        if state and state.dismissed_at:
            continue
        notification["read_at"] = state.read_at if state else None
        if notification["read_at"] is None:
            unread_count += 1
        visible_notifications.append(notification)

    return {
        "items": visible_notifications,
        "unread_count": unread_count,
    }


@notifications_bp.route("/")
@login_required
def index():
    notification_data = get_user_notifications(session["user_id"])
    return render_template(
        "notifications.html",
        notifications=notification_data["items"],
        unread_count=notification_data["unread_count"],
    )


@notifications_bp.route("/state", methods=["POST"])
@login_required
def update_state():
    key = request.form.get("key", "").strip()
    action = request.form.get("action", "").strip()
    if action not in {"read", "dismiss"}:
        flash("Thao tác thông báo không hợp lệ.", "danger")
        return redirect(url_for("notifications.index"))

    active_keys = {
        notification["key"]
        for notification in get_user_notifications(session["user_id"])["items"]
    }
    if key not in active_keys:
        flash("Thông báo không còn tồn tại.", "warning")
        return redirect(url_for("notifications.index"))

    state = UserNotificationState.query.filter_by(
        user_id=session["user_id"],
        notification_key=key,
    ).first()
    if state is None:
        state = UserNotificationState(
            user_id=session["user_id"],
            notification_key=key,
        )
        db.session.add(state)

    if action == "read":
        state.read_at = state.read_at or utc_now()
    else:
        state.dismissed_at = utc_now()
        state.read_at = state.read_at or state.dismissed_at

    db.session.commit()
    flash(
        "Thông báo đã được đánh dấu đã đọc."
        if action == "read"
        else "Thông báo đã được ẩn.",
        "success",
    )
    return redirect(url_for("notifications.index"))

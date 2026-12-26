from sqlalchemy import func

from extensions import db
from models import Customer, CustomerPointTransaction


POINTS_PER_EARN_AMOUNT = 10_000
POINT_REDEEM_VALUE = 100
MAX_LOYALTY_DISCOUNT_PERCENT = 50


def get_customer_points_balance(customer_id):
    balance = db.session.query(
        func.coalesce(func.sum(CustomerPointTransaction.points), 0)
    ).filter(
        CustomerPointTransaction.customer_id == customer_id
    ).scalar()
    return int(balance or 0)


def get_order_redemption_balance(order_id):
    balance = db.session.query(
        func.coalesce(func.sum(CustomerPointTransaction.points), 0)
    ).filter(
        CustomerPointTransaction.order_id == order_id,
        CustomerPointTransaction.transaction_type.in_(
            ["redemption", "redemption_restore"]
        ),
    ).scalar()
    return int(balance or 0)


def validate_redemption(
    customer,
    points,
    subtotal,
    coupon_discount,
    order=None,
):
    if points < 0:
        raise ValueError("Số điểm sử dụng không được âm.")
    if points == 0:
        return 0
    if customer is None:
        raise ValueError("Chỉ khách hàng đã lưu mới được sử dụng điểm.")

    available_points = get_customer_points_balance(customer.id)
    if order and order.customer_id == customer.id:
        available_points += max(-get_order_redemption_balance(order.id), 0)
    if points > available_points:
        raise ValueError(
            f"Khách hàng chỉ còn {max(available_points, 0)} điểm khả dụng."
        )

    max_discount = min(
        subtotal * MAX_LOYALTY_DISCOUNT_PERCENT // 100,
        subtotal - coupon_discount,
    )
    requested_discount = points * POINT_REDEEM_VALUE
    if requested_discount > max_discount:
        max_points = max_discount // POINT_REDEEM_VALUE
        raise ValueError(
            f"Đơn hàng chỉ được dùng tối đa {max_points} điểm "
            "sau khi áp dụng mã giảm giá."
        )
    return requested_discount


def replace_order_redemption(
    order,
    previous_customer_id,
    customer,
    points,
):
    current_redemption = get_order_redemption_balance(order.id)
    if current_redemption < 0:
        previous_customer = db.session.get(Customer, previous_customer_id)
        if previous_customer is None:
            raise ValueError(
                "Không tìm thấy khách hàng đã sử dụng điểm cho đơn này."
            )
        db.session.add(CustomerPointTransaction(
            customer=previous_customer,
            order=order,
            transaction_type="redemption_restore",
            points=-current_redemption,
            note="Hoàn điểm khi cập nhật đơn hàng.",
        ))

    if points:
        if customer is None:
            raise ValueError("Chỉ khách hàng đã lưu mới được sử dụng điểm.")
        db.session.add(CustomerPointTransaction(
            customer=customer,
            order=order,
            transaction_type="redemption",
            points=-points,
            note="Sử dụng điểm cho đơn hàng.",
        ))


def restore_order_redemption(order, note):
    if order is None or order.id is None:
        return

    current_redemption = get_order_redemption_balance(order.id)
    if current_redemption >= 0:
        return
    customer = db.session.get(Customer, order.customer_id)
    if customer is None:
        raise ValueError(
            "Không tìm thấy khách hàng để hoàn điểm cho đơn này."
        )
    db.session.add(CustomerPointTransaction(
        customer=customer,
        order=order,
        transaction_type="redemption_restore",
        points=-current_redemption,
        note=note[:255],
    ))


def reserve_order_redemption(order):
    if not order.details or not order.details.loyalty_points_redeemed:
        return

    points = order.details.loyalty_points_redeemed
    customer = db.session.query(Customer).filter_by(
        id=order.customer_id
    ).with_for_update().first()
    if customer is None:
        raise ValueError("Không tìm thấy khách hàng để giữ lại điểm.")

    balance = get_customer_points_balance(customer.id)
    if points > balance:
        raise ValueError(
            f"Không đủ điểm để mở lại đơn hàng; hiện còn {balance} điểm."
        )

    current_redemption = get_order_redemption_balance(order.id)
    if current_redemption < 0:
        return
    db.session.add(CustomerPointTransaction(
        customer=customer,
        order=order,
        transaction_type="redemption",
        points=-points,
        note="Giữ lại điểm khi mở lại đơn hàng.",
    ))


def sync_invoice_points(invoice):
    order = invoice.order
    if order is None or order.customer_id is None:
        return

    customer = db.session.query(Customer).filter_by(
        id=order.customer_id
    ).with_for_update().first()
    if customer is None:
        return

    target_points = (
        max(invoice.total_amount, 0) // POINTS_PER_EARN_AMOUNT
        if invoice.payment_status == "paid"
        else 0
    )
    current_points = db.session.query(
        func.coalesce(func.sum(CustomerPointTransaction.points), 0)
    ).filter(
        CustomerPointTransaction.order_id == order.id,
        CustomerPointTransaction.transaction_type.in_(
            ["earn", "earn_reversal"]
        ),
    ).scalar()
    difference = target_points - int(current_points or 0)
    if difference == 0:
        return

    db.session.add(CustomerPointTransaction(
        customer=customer,
        order=order,
        invoice=invoice,
        transaction_type="earn" if difference > 0 else "earn_reversal",
        points=difference,
        note=(
            "Tích điểm khi hóa đơn thanh toán đủ."
            if difference > 0
            else "Điều chỉnh điểm do hóa đơn chưa còn thanh toán đủ."
        ),
    ))

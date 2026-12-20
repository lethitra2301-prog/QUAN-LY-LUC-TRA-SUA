
from decimal import Decimal, InvalidOperation


def calculate_order_total(items):
    """
    Tính tổng tiền đơn hàng từ danh sách sản phẩm.

    Mỗi sản phẩm gồm:
    - unit_price: đơn giá
    - quantity: số lượng
    """
    if not items:
        raise ValueError("Đơn hàng phải có ít nhất một sản phẩm.")

    total = Decimal("0")

    for item in items:
        if "unit_price" not in item or "quantity" not in item:
            raise ValueError("Thiếu thông tin giá hoặc số lượng.")

        try:
            price = Decimal(str(item["unit_price"]))
        except (InvalidOperation, TypeError, ValueError):
            raise ValueError("Đơn giá không hợp lệ.")

        quantity = item["quantity"]

        if not price.is_finite() or price < 0:
            raise ValueError("Đơn giá phải là số không âm.")

        if isinstance(quantity, bool) or not isinstance(quantity, int):
            raise ValueError("Số lượng phải là số nguyên.")

        if quantity <= 0:
            raise ValueError("Số lượng phải lớn hơn 0.")

        total += price * quantity

    return total

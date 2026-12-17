"""Kiểm tra và xác thực dữ liệu đầu vào cho đơn hàng."""

from typing import Dict, List, Tuple

VALID_ORDER_STATUSES = ("pending", "preparing", "completed", "cancelled")
VALID_SIZES = ("S", "M", "L")


def validate_order_item(item: Dict) -> List[str]:
    """Kiểm tra một dòng món trong đơn hàng, trả về danh sách thông báo lỗi."""
    errors: List[str] = []
    product_id = item.get("product_id")
    if product_id is None or int(product_id) <= 0:
        errors.append("Sản phẩm không hợp lệ.")

    quantity = item.get("quantity", 0)
    try:
        qty = int(quantity)
        if qty <= 0:
            errors.append("Số lượng món phải lớn hơn 0.")
    except (TypeError, ValueError):
        errors.append("Số lượng món phải là số nguyên.")

    unit_price = item.get("unit_price", 0)
    try:
        price = float(unit_price)
        if price < 0:
            errors.append("Đơn giá không được âm.")
    except (TypeError, ValueError):
        errors.append("Đơn giá không hợp lệ.")

    size = item.get("size", "M")
    if size not in VALID_SIZES:
        errors.append(f"Size không hợp lệ ({size}).")

    return errors


def validate_order_payload(payload: Dict) -> Tuple[bool, List[str]]:
    """Kiểm tra toàn bộ dữ liệu đơn hàng trước khi lưu."""
    errors: List[str] = []
    order_code = (payload.get("order_code") or "").strip()
    if not order_code:
        errors.append("Mã đơn hàng không được để trống.")

    status = payload.get("status", "pending")
    if status not in VALID_ORDER_STATUSES:
        errors.append("Trạng thái đơn hàng không hợp lệ.")

    items = payload.get("items") or []
    if not items:
        errors.append("Đơn hàng phải có ít nhất một món.")
    else:
        for idx, item in enumerate(items, start=1):
            for err in validate_order_item(item):
                errors.append(f"Món #{idx}: {err}")

    return (len(errors) == 0), errors

"""Nghiệp vụ xử lý đơn hàng (tính tiền, trạng thái, kết nối dữ liệu)."""

from math import ceil
from typing import Any, Dict, List, Optional, Sequence


def paginate_orders(
    orders: Sequence[Dict[str, Any]],
    page: int = 1,
    per_page: int = 10,
) -> Dict[str, Any]:
    """Chia danh sách đơn hàng theo trang và trả về metadata phân trang."""
    safe_per_page = max(1, int(per_page))
    total_items = len(orders)
    total_pages = max(1, ceil(total_items / safe_per_page)) if total_items else 1
    safe_page = min(max(1, int(page)), total_pages)

    start = (safe_page - 1) * safe_per_page
    end = start + safe_per_page
    items: List[Dict[str, Any]] = list(orders[start:end])

    return {
        "items": items,
        "page": safe_page,
        "per_page": safe_per_page,
        "total_items": total_items,
        "total_pages": total_pages,
        "has_prev": safe_page > 1,
        "has_next": safe_page < total_pages,
    }


def get_order_list_context(
    orders: Optional[Sequence[Dict[str, Any]]] = None,
    page: int = 1,
    per_page: int = 10,
) -> Dict[str, Any]:
    """Chuẩn bị dữ liệu cho trang danh sách đơn hàng."""
    source = list(orders) if orders is not None else []
    pagination = paginate_orders(source, page=page, per_page=per_page)
    return {
        "orders": pagination["items"],
        "pagination": pagination,
    }

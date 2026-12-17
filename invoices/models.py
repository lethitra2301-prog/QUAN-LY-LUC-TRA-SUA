from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional

from orders.models import Order, OrderItem


@dataclass
class Invoice:
    """Hóa đơn gắn với một đơn hàng và danh sách món chi tiết."""
    invoice_code: str
    order: Order
    items: List[OrderItem] = field(default_factory=list)
    discount_amount: float = 0.0
    payment_method: str = "cash"  # cash, transfer, card
    issued_at: datetime = field(default_factory=datetime.now)
    note: Optional[str] = None

    def __post_init__(self) -> None:
        # Nếu chưa truyền items riêng thì tự đồng bộ từ đơn hàng liên kết
        if not self.items and self.order:
            self.items = list(self.order.items)

    @property
    def order_code(self) -> str:
        return self.order.order_code if self.order else ""

    @property
    def subtotal(self) -> float:
        if self.items:
            return round(sum(item.line_total for item in self.items), 2)
        return self.order.subtotal if self.order else 0.0

    @property
    def total_amount(self) -> float:
        net = max(0.0, self.subtotal - max(0.0, self.discount_amount))
        return round(net, 2)

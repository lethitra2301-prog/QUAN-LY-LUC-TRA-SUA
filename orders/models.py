from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional


@dataclass
class OrderItem:
    """Một dòng món trong đơn hàng trà sữa."""
    product_id: int
    product_name: str
    unit_price: float
    quantity: int
    size: str = "M"
    note: Optional[str] = None

    @property
    def line_total(self) -> float:
        return round(self.unit_price * self.quantity, 2)


@dataclass
class Order:
    """Thông tin đơn hàng chính."""
    order_code: str
    customer_id: Optional[int] = None
    employee_id: Optional[int] = None
    status: str = "pending"  # pending, preparing, completed, cancelled
    items: List[OrderItem] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)

    @property
    def subtotal(self) -> float:
        return round(sum(item.line_total for item in self.items), 2)

"""Lop tham chieu du lieu dung chung (san pham, khach hang, nhan vien)."""

from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass(frozen=True)
class ProductRef:
    product_id: int
    name: str
    price: float
    is_active: bool = True


@dataclass(frozen=True)
class CustomerRef:
    customer_id: int
    name: str
    phone: Optional[str] = None


@dataclass(frozen=True)
class EmployeeRef:
    employee_id: int
    name: str
    role: str = "staff"


class ReferenceProvider:
    """Cung cap du lieu tham chieu tam thoi cho den khi ghep DB/module chung."""

    def __init__(
        self,
        products: Optional[Dict[int, ProductRef]] = None,
        customers: Optional[Dict[int, CustomerRef]] = None,
        employees: Optional[Dict[int, EmployeeRef]] = None,
    ) -> None:
        self._products = products or {}
        self._customers = customers or {}
        self._employees = employees or {}

    def get_product(self, product_id: int) -> Optional[ProductRef]:
        return self._products.get(product_id)

    def list_products(self) -> List[ProductRef]:
        return [p for p in self._products.values() if p.is_active]

    def get_customer(self, customer_id: int) -> Optional[CustomerRef]:
        return self._customers.get(customer_id)

    def list_customers(self) -> List[CustomerRef]:
        return list(self._customers.values())

    def get_employee(self, employee_id: int) -> Optional[EmployeeRef]:
        return self._employees.get(employee_id)

    def list_employees(self) -> List[EmployeeRef]:
        return list(self._employees.values())

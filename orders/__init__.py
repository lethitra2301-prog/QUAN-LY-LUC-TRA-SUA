
from flask import Blueprint

orders_bp = Blueprint("orders", __name__, url_prefix="/orders")

# Giữ tên tương thích với các file nội bộ trong module.
order_bp = orders_bp

from . import routes  # noqa: E402, F401

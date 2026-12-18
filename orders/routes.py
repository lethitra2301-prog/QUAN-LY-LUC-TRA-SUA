from flask import jsonify, render_template, request

from . import order_bp
from .services import get_order_list_context


@order_bp.route("/", methods=["GET"])
def list_orders():
    page = request.args.get("page", default=1, type=int) or 1
    per_page = request.args.get("per_page", default=10, type=int) or 10
    context = get_order_list_context(orders=[], page=page, per_page=per_page)
    return render_template(
        "orders/list.html",
        orders=context["orders"],
        pagination=context["pagination"],
    )


@order_bp.route("/create", methods=["GET", "POST"])
def create_order():
    method = request.method
    return jsonify({"module": "orders", "endpoint": "create", "method": method})


@order_bp.route("/<int:order_id>", methods=["GET"])
def order_detail(order_id: int):
    return jsonify({"module": "orders", "endpoint": "detail", "order_id": order_id})


@order_bp.route("/<int:order_id>/status", methods=["POST"])
def update_order_status(order_id: int):
    return jsonify({"module": "orders", "endpoint": "status", "order_id": order_id})

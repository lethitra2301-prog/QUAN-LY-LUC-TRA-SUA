from flask import jsonify, request

from . import order_bp


@order_bp.route("/", methods=["GET"])
def list_orders():
    return jsonify({"module": "orders", "endpoint": "list", "status": "ok"})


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

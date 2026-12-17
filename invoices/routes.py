from flask import jsonify

from . import invoice_bp


@invoice_bp.route("/<int:order_id>", methods=["GET"])
def invoice_detail(order_id: int):
    return jsonify({"module": "invoices", "endpoint": "detail", "order_id": order_id})


@invoice_bp.route("/<int:order_id>/print", methods=["GET"])
def print_invoice(order_id: int):
    return jsonify({"module": "invoices", "endpoint": "print", "order_id": order_id})


@invoice_bp.route("/<int:order_id>/pdf", methods=["GET"])
def export_invoice_pdf(order_id: int):
    return jsonify({"module": "invoices", "endpoint": "pdf", "order_id": order_id})

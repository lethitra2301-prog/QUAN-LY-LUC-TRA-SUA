import re
from flask import Blueprint, render_template, request, redirect, url_for, flash
from extensions import db
from models import Customer, Order
from utils import login_requir

customers_bp = Blueprint("customers", __name__, url_prefix="/customers")
# Hiển thị danh sách khách hàng
@customers_bp.route("/")
@login_required
def index():
    customers = Customer.query.order_by(Customer.id.desc()).all()

    return render_template(
        "customers.html",
        customers=customers,
        customer=None
    )
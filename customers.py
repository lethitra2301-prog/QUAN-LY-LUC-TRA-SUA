import re
from flask import Blueprint, render_template, request, redirect, url_for, flash
from extensions import db
from models import Customer, Order
from utils import login_required

customers_bp = Blueprint("customers", __name__, url_prefix="/customers")
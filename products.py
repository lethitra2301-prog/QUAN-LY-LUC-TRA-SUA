from flask import Blueprint, render_template, request, redirect, url_for, flash
from extensions import db
from models import Product
from utils import login_required

products_bp = Blueprint(
    'products',
    __name__,
    url_prefix='/products'
)

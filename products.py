from flask import Blueprint, render_template, request, redirect, url_for, flash
from extensions import db
from models import Product

products_bp = Blueprint(
    'products',
    __name__,
    url_prefix='/products'
)

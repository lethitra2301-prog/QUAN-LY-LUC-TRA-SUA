from flask import Blueprint, render_template, request, redirect, url_for, flash
from extensions import db
from models import Product
from utils import login_required

products_bp = Blueprint(
    'products',
    __name__,
    url_prefix='/products'
)

@products_bp.route("/")
@login_required
def index():
    q = request.args.get("q", "").strip()
    query = Product.query

    if q:
        query = query.filter(Product.name.contains(q))

    return render_template(
        "products.html",
        products=query.order_by(Product.id.desc()).all()
    )

@products_bp.route("/add", methods=["GET", "POST"])
@products_bp.route("/<int:item_id>/edit", methods=["GET", "POST"])
@login_required
def form(item_id=None):
    item = db.session.get(Product, item_id) if item_id else Product()

    if item_id and item is None:
        abort(404)

    if request.method == "POST":
        name = request.form.get("name", "").strip()

        try:
            price = int(request.form.get("price", "0"))
        except ValueError:
            price = -1

        if not name or price < 0:
            flash(
                "Tên sản phẩm và giá hợp lệ là bắt buộc.",
                "danger"
            )
        else:
            item.name = name
            item.category = request.form.get("category", "Lục trà")
            item.price = price
            item.description = request.form.get("description", "")
            item.active = request.form.get("active") == "on"

            db.session.add(item)
            db.session.commit()

            return redirect(url_for("products.index"))


    return render_template("product_form.html", item=item)


@products_bp.route("/<int:item_id>/delete", methods=["POST"])
@login_required
def delete(item_id):
    item = db.session.get(Product, item_id)

    if item is None:
        abort(404)

    db.session.delete(item)
    db.session.commit()

    flash("Đã xóa sản phẩm.", "success")

    return redirect(url_for("products.index"))
    



import os
import uuid

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    abort,
    current_app,
)

from werkzeug.utils import secure_filename

from extensions import db
from models import Product, Order, OrderItem
from utils import login_required, admin_required


products_bp = Blueprint(
    "products",
    __name__,
    url_prefix="/products"
)


# ==================================================
# CẤU HÌNH UPLOAD ẢNH SẢN PHẨM
# ==================================================

ALLOWED_IMAGE_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}


def get_product_upload_folder():
    """Thư mục lưu ảnh: static/uploads/products/."""
    return os.path.join(
        current_app.root_path,
        "static",
        "uploads",
        "products"
    )


def save_product_image(file):
    """Lưu ảnh sản phẩm và trả về tên file đã tạo."""
    if not file or not file.filename:
        return None

    filename = secure_filename(file.filename)

    if "." not in filename:
        raise ValueError("File ảnh không hợp lệ.")

    extension = filename.rsplit(".", 1)[1].lower()

    if extension not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValueError("Chỉ chấp nhận ảnh JPG, JPEG, PNG hoặc WEBP.")

    upload_folder = get_product_upload_folder()
    os.makedirs(upload_folder, exist_ok=True)

    new_filename = f"{uuid.uuid4().hex}.{extension}"
    save_path = os.path.join(upload_folder, new_filename)

    file.save(save_path)
    return new_filename


# ==================================================
# DANH SÁCH SẢN PHẨM
# TÌM KIẾM + LỌC DANH MỤC + LỌC GIÁ
# ==================================================

@products_bp.route("/")
@login_required
def index():
    q = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    price_range = request.args.get("price_range", "").strip()

    query = Product.query

    if q:
        query = query.filter(Product.name.contains(q))

    if category:
        query = query.filter(Product.category == category)

    if price_range == "under_20":
        query = query.filter(Product.price < 20000)
    elif price_range == "20_40":
        query = query.filter(
            Product.price >= 20000,
            Product.price <= 40000
        )
    elif price_range == "40_60":
        query = query.filter(
            Product.price > 40000,
            Product.price <= 60000
        )
    elif price_range == "over_60":
        query = query.filter(Product.price > 60000)

    products = query.order_by(Product.id.desc()).all()
    total_products = Product.query.count()

    categories = (
        db.session.query(Product.category)
        .filter(
            Product.category.isnot(None),
            Product.category != ""
        )
        .distinct()
        .order_by(Product.category.asc())
        .all()
    )
    categories = [item[0] for item in categories]

    return render_template(
        "products.html",
        products=products,
        categories=categories,
        q=q,
        selected_category=category,
        selected_price=price_range,
        total_products=total_products
    )


# ==================================================
# CHI TIẾT SẢN PHẨM
# Chỉ đọc dữ liệu từ các model hiện có, không đổi database.
# Doanh thu chỉ tính đơn có trạng thái "Hoàn thành".
# ==================================================

@products_bp.route("/<int:item_id>")
@login_required
def detail(item_id):
    item = db.session.get(Product, item_id)

    if item is None:
        abort(404)

    sales = (
        db.session.query(
            db.func.coalesce(db.func.sum(OrderItem.quantity), 0),
            db.func.coalesce(
                db.func.sum(OrderItem.quantity * OrderItem.unit_price),
                0
            ),
            db.func.count(db.distinct(Order.id))
        )
        .join(Order, OrderItem.order_id == Order.id)
        .filter(
            OrderItem.product_id == item.id,
            Order.status == "Hoàn thành"
        )
        .one()
    )

    sold_quantity = int(sales[0] or 0)
    revenue = int(sales[1] or 0)
    completed_order_count = int(sales[2] or 0)

    return render_template(
        "product_detail.html",
        item=item,
        sold_quantity=sold_quantity,
        revenue=revenue,
        completed_order_count=completed_order_count
    )


# ==================================================
# THÊM VÀ CHỈNH SỬA SẢN PHẨM
# Giữ nguyên các trường dữ liệu hiện tại.
# ==================================================

@products_bp.route("/add", methods=["GET", "POST"])
@products_bp.route("/<int:item_id>/edit", methods=["GET", "POST"])
@admin_required
def form(item_id=None):
    item = (
        db.session.get(Product, item_id)
        if item_id is not None
        else Product()
    )

    if item_id is not None and item is None:
        abort(404)

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        category = request.form.get("category", "Lục trà").strip()
        description = request.form.get("description", "").strip()

        try:
            price = int(request.form.get("price", "0"))
        except (TypeError, ValueError):
            price = -1

        if not name or price < 0:
            flash(
                "Tên sản phẩm và giá hợp lệ là bắt buộc.",
                "danger"
            )
            return render_template("product_form.html", item=item)

        image_file = request.files.get("image")
        new_image_filename = None

        try:
            if image_file and image_file.filename:
                new_image_filename = save_product_image(image_file)

            item.name = name
            item.category = category or "Lục trà"
            item.price = price
            item.description = description
            item.active = request.form.get("active") == "on"

            # Không chọn ảnh mới thì giữ nguyên ảnh cũ.
            if new_image_filename:
                item.image_filename = new_image_filename

            db.session.add(item)
            db.session.commit()

            flash("Lưu sản phẩm thành công.", "success")
            return redirect(url_for("products.index"))

        except ValueError as error:
            db.session.rollback()
            flash(str(error), "danger")
        except Exception:
            db.session.rollback()
            current_app.logger.exception("Lỗi khi lưu sản phẩm")
            flash("Không thể lưu sản phẩm. Vui lòng thử lại.", "danger")

    return render_template(
        "product_form.html",
        item=item
    )


# ==================================================
# XÓA SẢN PHẨM
# Giữ nguyên hành vi xóa hiện tại của dự án.
# ==================================================

@products_bp.route("/<int:item_id>/delete", methods=["POST"])
@admin_required
def delete(item_id):
    item = db.session.get(Product, item_id)

    if item is None:
        abort(404)

    try:
        db.session.delete(item)
        db.session.commit()
        flash("Đã xóa sản phẩm.", "success")
    except Exception:
        db.session.rollback()
        current_app.logger.exception("Lỗi khi xóa sản phẩm")
        flash(
            "Không thể xóa sản phẩm này. Có thể sản phẩm đã phát sinh đơn hàng.",
            "danger"
        )

    return redirect(url_for("products.index"))

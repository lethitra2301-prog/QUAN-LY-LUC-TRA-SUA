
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
    current_app
)

from werkzeug.utils import secure_filename

from extensions import db
from models import Product
from utils import login_required


products_bp = Blueprint(
    "products",
    __name__,
    url_prefix="/products"
)


# ==================================================
# CẤU HÌNH UPLOAD ẢNH SẢN PHẨM
# ==================================================

ALLOWED_IMAGE_EXTENSIONS = {
    "jpg",
    "jpeg",
    "png",
    "webp"
}


def get_product_upload_folder():
    """
    Xác định thư mục lưu ảnh sản phẩm.
    Đường dẫn: static/uploads/products/
    """

    return os.path.join(
        current_app.root_path,
        "static",
        "uploads",
        "products"
    )


def save_product_image(file):
    """
    Lưu ảnh sản phẩm.
    Trả về tên file ảnh sau khi lưu.
    """

    if not file or not file.filename:
        return None

    filename = secure_filename(file.filename)

    if "." not in filename:
        raise ValueError("File ảnh không hợp lệ.")

    extension = filename.rsplit(".", 1)[1].lower()

    if extension not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValueError(
            "Chỉ chấp nhận ảnh JPG, JPEG, PNG hoặc WEBP."
        )

    upload_folder = get_product_upload_folder()

    os.makedirs(upload_folder, exist_ok=True)

    new_filename = f"{uuid.uuid4().hex}.{extension}"

    save_path = os.path.join(
        upload_folder,
        new_filename
    )

    file.save(save_path)

    return new_filename


# ==================================================
# DANH SÁCH SẢN PHẨM
# TÌM KIẾM + LỌC DANH MỤC + LỌC GIÁ
# ==================================================

@products_bp.route("/")
@login_required
def index():

    # Nhận dữ liệu từ bộ lọc
    q = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    price_range = request.args.get("price_range", "").strip()

    # Truy vấn sản phẩm
    query = Product.query

    # ----------------------------------------------
    # 1. TÌM KIẾM THEO TÊN
    # ----------------------------------------------

    if q:
        query = query.filter(
            Product.name.contains(q)
        )

    # ----------------------------------------------
    # 2. LỌC THEO DANH MỤC
    # ----------------------------------------------

    if category:
        query = query.filter(
            Product.category == category
        )

    # ----------------------------------------------
    # 3. LỌC THEO KHOẢNG GIÁ
    # ----------------------------------------------

    if price_range == "under_20":

        query = query.filter(
            Product.price < 20000
        )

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

        query = query.filter(
            Product.price > 60000
        )

    # ----------------------------------------------
    # 4. SẮP XẾP VÀ LẤY DANH SÁCH
    # ----------------------------------------------

    products = query.order_by(
        Product.id.desc()
    ).all()

    # ----------------------------------------------
    # 5. LẤY TỔNG SỐ SẢN PHẨM
    # ----------------------------------------------

    total_products = Product.query.count()

    # ----------------------------------------------
    # 6. LẤY DANH SÁCH DANH MỤC
    # ----------------------------------------------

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

    categories = [
        item[0] for item in categories
    ]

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
# THÊM VÀ CHỈNH SỬA SẢN PHẨM
# GIỮ NGUYÊN CHỨC NĂNG UPLOAD ẢNH
# ==================================================

@products_bp.route("/add", methods=["GET", "POST"])
@products_bp.route("/<int:item_id>/edit", methods=["GET", "POST"])
@login_required
def form(item_id=None):

    item = (
        db.session.get(Product, item_id)
        if item_id
        else Product()
    )

    if item_id and item is None:
        abort(404)

    if request.method == "POST":

        name = request.form.get(
            "name", ""
        ).strip()

        category = request.form.get(
            "category", "Lục trà"
        ).strip()

        description = request.form.get(
            "description", ""
        ).strip()

        # Kiểm tra giá bán
        try:
            price = int(
                request.form.get("price", "0")
            )
        except ValueError:
            price = -1

        if not name or price < 0:

            flash(
                "Tên sản phẩm và giá hợp lệ là bắt buộc.",
                "danger"
            )

        else:

            image_file = request.files.get("image")

            new_image_filename = None

            try:

                # Nếu người dùng chọn ảnh mới thì lưu ảnh
                if image_file and image_file.filename:

                    new_image_filename = save_product_image(
                        image_file
                    )

                # Cập nhật thông tin sản phẩm
                item.name = name
                item.category = category or "Lục trà"
                item.price = price
                item.description = description

                item.active = (
                    request.form.get("active") == "on"
                )

                # Có ảnh mới thì cập nhật ảnh mới.
                # Không chọn ảnh thì giữ nguyên ảnh cũ.
                if new_image_filename:
                    item.image_filename = new_image_filename

                db.session.add(item)
                db.session.commit()

                flash(
                    "Lưu sản phẩm thành công.",
                    "success"
                )

                return redirect(
                    url_for("products.index")
                )

            except ValueError as e:

                flash(str(e), "danger")

    return render_template(
        "product_form.html",
        item=item
    )


# ==================================================
# XÓA SẢN PHẨM
# ==================================================

@products_bp.route("/<int:item_id>/delete", methods=["POST"])
@login_required
def delete(item_id):

    item = db.session.get(
        Product,
        item_id
    )

    if item is None:
        abort(404)

    db.session.delete(item)
    db.session.commit()

    flash(
        "Đã xóa sản phẩm.",
        "success"
    )

    return redirect(
        url_for("products.index")
    )


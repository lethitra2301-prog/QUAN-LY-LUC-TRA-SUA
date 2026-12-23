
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

    # Kiểm tra tên file
    filename = secure_filename(file.filename)

    if "." not in filename:
        raise ValueError("File ảnh không hợp lệ.")

    # Lấy phần mở rộng
    extension = filename.rsplit(".", 1)[1].lower()

    # Kiểm tra định dạng
    if extension not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValueError(
            "Chỉ chấp nhận ảnh JPG, JPEG, PNG hoặc WEBP."
        )

    # Tạo thư mục nếu chưa tồn tại
    upload_folder = get_product_upload_folder()

    os.makedirs(upload_folder, exist_ok=True)

    # Tạo tên file ngẫu nhiên
    new_filename = f"{uuid.uuid4().hex}.{extension}"

    # Đường dẫn lưu ảnh
    save_path = os.path.join(
        upload_folder,
        new_filename
    )

    # Lưu ảnh
    file.save(save_path)

    return new_filename


# ==================================================
# DANH SÁCH SẢN PHẨM
# ==================================================

@products_bp.route("/")
@login_required
def index():

    q = request.args.get("q", "").strip()

    query = Product.query

    if q:
        query = query.filter(
            Product.name.contains(q)
        )

    products = query.order_by(
        Product.id.desc()
    ).all()

    return render_template(
        "products.html",
        products=products
    )


# ==================================================
# THÊM VÀ CHỈNH SỬA SẢN PHẨM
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

        # Nhận dữ liệu từ biểu mẫu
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

        # Kiểm tra thông tin bắt buộc
        if not name or price < 0:

            flash(
                "Tên sản phẩm và giá hợp lệ là bắt buộc.",
                "danger"
            )

        else:

            # ==========================================
            # PHẦN MỚI: NHẬN VÀ LƯU ẢNH SẢN PHẨM
            # ==========================================

            image_file = request.files.get("image")

            new_image_filename = None

            try:

                if image_file and image_file.filename:

                    new_image_filename = save_product_image(
                        image_file
                    )

                # ======================================
                # CẬP NHẬT THÔNG TIN SẢN PHẨM
                # ======================================

                item.name = name
                item.category = category or "Lục trà"
                item.price = price
                item.description = description

                item.active = (
                    request.form.get("active") == "on"
                )

                # Nếu chọn ảnh mới thì cập nhật ảnh.
                # Nếu không chọn thì giữ ảnh cũ.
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
# GIỮ NGUYÊN CHỨC NĂNG CŨ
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


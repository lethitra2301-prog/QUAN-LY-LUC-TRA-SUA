import os
from flask import Blueprint, render_template, request, redirect, url_for, flash, abort, current_app
from werkzeug.utils import secure_filename
import cloudinary.uploader
from extensions import db
from models import Product, Order, OrderItem
from utils import login_required, admin_required

# Import các model mới đã thêm vào models.py
from models import ProductSize, Topping, ProductTopping, ProductCombo, ComboItem

products_bp = Blueprint("products", __name__, url_prefix="/products")
ALLOWED_IMAGE_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}


def _save_image(file, kind="products"):
    """Tải ảnh lên Cloudinary và trả về (secure_url, public_id).

    Trường image_filename trong database tiếp tục được sử dụng; từ nay nó
    có thể chứa URL Cloudinary hoặc tên file cũ trong static/uploads.
    """
    if not file or not file.filename:
        return None

    filename = secure_filename(file.filename)
    if "." not in filename or filename.rsplit(".", 1)[1].lower() not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValueError("Chỉ chấp nhận ảnh JPG, JPEG, PNG hoặc WEBP.")

    required_settings = (
        current_app.config.get("CLOUDINARY_CLOUD_NAME"),
        current_app.config.get("CLOUDINARY_API_KEY"),
        current_app.config.get("CLOUDINARY_API_SECRET"),
    )
    if not all(required_settings):
        raise ValueError(
            "Chưa cấu hình Cloudinary. Vui lòng kiểm tra CLOUDINARY_CLOUD_NAME, "
            "CLOUDINARY_API_KEY và CLOUDINARY_API_SECRET trong file .env."
        )

    cloudinary.config(
        cloud_name=required_settings[0],
        api_key=required_settings[1],
        api_secret=required_settings[2],
        secure=True,
    )

    try:
        result = cloudinary.uploader.upload(
            file,
            folder=f"quan_ly_tra_sua/{kind}",
            resource_type="image",
            use_filename=False,
            unique_filename=True,
            overwrite=False,
        )
    except Exception as error:
        current_app.logger.exception("Không thể tải ảnh lên Cloudinary")
        raise ValueError("Tải ảnh lên Cloudinary thất bại. Vui lòng thử lại.") from error

    secure_url = result.get("secure_url")
    public_id = result.get("public_id")
    if not secure_url or not public_id:
        raise ValueError("Cloudinary không trả về thông tin ảnh hợp lệ.")

    return secure_url, public_id


def _delete_cloudinary_assets(public_ids):
    """Dọn ảnh vừa upload nếu thao tác lưu database thất bại."""
    for public_id in public_ids:
        try:
            cloudinary.uploader.destroy(public_id, resource_type="image")
        except Exception:
            current_app.logger.exception(
                "Không thể dọn ảnh Cloudinary sau khi database rollback: %s",
                public_id,
            )


def _parse_nonnegative_int(value, message):
    try:
        result = int(value)
    except (TypeError, ValueError):
        raise ValueError(message)
    if result < 0:
        raise ValueError(message)
    return result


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
        query = query.filter(Product.price.between(20000, 40000))
    elif price_range == "40_60":
        query = query.filter(Product.price > 40000, Product.price <= 60000)
    elif price_range == "over_60":
        query = query.filter(Product.price > 60000)

    products = query.order_by(Product.id.desc()).all()
    categories = [
        row[0] for row in db.session.query(Product.category)
        .filter(Product.category.isnot(None), Product.category != "")
        .distinct().order_by(Product.category.asc()).all()
    ]
    return render_template(
        "products.html", products=products, categories=categories, q=q,
        selected_category=category, selected_price=price_range,
        total_products=Product.query.count()
    )


@products_bp.route("/<int:item_id>")
@login_required
def detail(item_id):
    item = db.session.get(Product, item_id)
    if item is None:
        abort(404)
    sales = (
        db.session.query(
            db.func.coalesce(db.func.sum(OrderItem.quantity), 0),
            db.func.coalesce(db.func.sum(OrderItem.quantity * OrderItem.unit_price), 0),
            db.func.count(db.distinct(Order.id))
        )
        .join(Order, OrderItem.order_id == Order.id)
        .filter(OrderItem.product_id == item.id, Order.status == "Hoàn thành")
        .one()
    )
    return render_template(
        "product_detail.html", item=item,
        sold_quantity=int(sales[0] or 0), revenue=int(sales[1] or 0),
        completed_order_count=int(sales[2] or 0)
    )


@products_bp.route("/add", methods=["GET", "POST"])
@products_bp.route("/<int:item_id>/edit", methods=["GET", "POST"])
@admin_required
def form(item_id=None):
    item = db.session.get(Product, item_id) if item_id is not None else Product()
    if item_id is not None and item is None:
        abort(404)

    if request.method == "POST":
        uploaded_public_ids = []
        try:
            name = request.form.get("name", "").strip()
            category = request.form.get("category", "Lục trà").strip() or "Lục trà"
            description = request.form.get("description", "").strip()
            price = _parse_nonnegative_int(request.form.get("price", "0"), "Giá sản phẩm không hợp lệ.")
            if not name:
                raise ValueError("Vui lòng nhập tên sản phẩm.")

            image = request.files.get("image")
            if image and image.filename:
                image_url, public_id = _save_image(image, "products")
                item.image_filename = image_url
                uploaded_public_ids.append(public_id)

            item.name, item.category, item.price = name, category, price
            item.description = description
            item.active = request.form.get("active") == "on"
            db.session.add(item)
            db.session.flush()

            # Lưu lại ảnh topping hiện tại theo thứ tự để giữ ảnh nếu người dùng
            # không chọn ảnh mới khi chỉnh sửa sản phẩm.
            existing_toppings = [link.topping for link in item.topping_links]

            # Thay cấu hình size/topping theo dữ liệu form gửi lên.
            ProductSize.query.filter_by(product_id=item.id).delete(synchronize_session=False)
            ProductTopping.query.filter_by(product_id=item.id).delete(synchronize_session=False)

            size_names = request.form.getlist("size_name[]")
            size_prices = request.form.getlist("size_price[]")
            for size_name, size_price in zip(size_names, size_prices):
                size_name = size_name.strip()
                if not size_name:
                    continue
                item.sizes.append(ProductSize(
                    name=size_name,
                    price=_parse_nonnegative_int(size_price, "Giá size phải là số không âm.")
                ))

            topping_names = request.form.getlist("topping_name[]")
            topping_prices = request.form.getlist("topping_price[]")
            topping_images = request.files.getlist("topping_image[]")
            for idx, (topping_name, topping_price) in enumerate(zip(topping_names, topping_prices)):
                topping_name = topping_name.strip()
                if not topping_name:
                    continue
                topping_price = _parse_nonnegative_int(topping_price, "Giá topping phải là số không âm.")
                topping_image_name = (
                    existing_toppings[idx].image_filename
                    if idx < len(existing_toppings)
                    else None
                )
                if idx < len(topping_images) and topping_images[idx] and topping_images[idx].filename:
                    topping_image_name, public_id = _save_image(topping_images[idx], "toppings")
                    uploaded_public_ids.append(public_id)
                topping = Topping(name=topping_name, price=topping_price, image_filename=topping_image_name)
                db.session.add(topping)
                db.session.flush()
                db.session.add(ProductTopping(product_id=item.id, topping_id=topping.id))

            db.session.commit()
            flash("Lưu sản phẩm và các tùy chọn thành công.", "success")
            return redirect(url_for("products.index"))

        except ValueError as error:
            db.session.rollback()
            _delete_cloudinary_assets(uploaded_public_ids)
            flash(str(error), "danger")
        except Exception:
            db.session.rollback()
            _delete_cloudinary_assets(uploaded_public_ids)
            current_app.logger.exception("Lỗi khi lưu sản phẩm")
            flash("Không thể lưu sản phẩm. Vui lòng kiểm tra dữ liệu và thử lại.", "danger")

    return render_template("product_form.html", item=item)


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
        flash("Không thể xóa sản phẩm này. Có thể sản phẩm đã phát sinh đơn hàng hoặc nằm trong combo.", "danger")
    return redirect(url_for("products.index"))


# -------------------- QUẢN LÝ COMBO --------------------

@products_bp.route("/combos")
@login_required
def combos():
    items = ProductCombo.query.order_by(ProductCombo.id.desc()).all()
    products = Product.query.filter_by(active=True).order_by(Product.name).all()
    return render_template("combos.html", combos=items, products=products)


@products_bp.route("/combos/add", methods=["GET", "POST"])
@products_bp.route("/combos/<int:combo_id>/edit", methods=["GET", "POST"])
@login_required
def combo_form(combo_id=None):
    combo = db.session.get(ProductCombo, combo_id) if combo_id else ProductCombo()
    if combo_id and combo is None:
        abort(404)
    products = Product.query.filter_by(active=True).order_by(Product.name).all()

    if request.method == "POST":
        uploaded_public_ids = []
        try:
            name = request.form.get("name", "").strip()
            price = _parse_nonnegative_int(request.form.get("price", "0"), "Giá combo không hợp lệ.")
            if not name:
                raise ValueError("Vui lòng nhập tên combo.")
            product_ids = request.form.getlist("product_id[]")
            quantities = request.form.getlist("product_quantity[]")
            rows = []
            for pid, qty in zip(product_ids, quantities):
                pid, qty = int(pid), int(qty)
                product = db.session.get(Product, pid)
                if not product or not product.active or qty < 1:
                    raise ValueError("Sản phẩm hoặc số lượng trong combo không hợp lệ.")
                rows.append((pid, qty))
            if len(rows) < 2:
                raise ValueError("Một combo phải có ít nhất 2 món đồ uống.")
            combo.name = name
            combo.description = request.form.get("description", "").strip()
            combo.price = price
            combo.active = request.form.get("active") == "on"
            image = request.files.get("image")
            if image and image.filename:
                combo.image_filename, public_id = _save_image(image, "combos")
                uploaded_public_ids.append(public_id)
            db.session.add(combo)
            db.session.flush()
            ComboItem.query.filter_by(combo_id=combo.id).delete(synchronize_session=False)
            for pid, qty in rows:
                db.session.add(ComboItem(combo_id=combo.id, product_id=pid, quantity=qty))
            db.session.commit()
            flash("Đã lưu combo.", "success")
            return redirect(url_for("products.combos"))
        except (ValueError, TypeError) as error:
            db.session.rollback()
            _delete_cloudinary_assets(uploaded_public_ids)
            flash(str(error) or "Dữ liệu combo không hợp lệ.", "danger")
        except Exception:
            db.session.rollback()
            _delete_cloudinary_assets(uploaded_public_ids)
            current_app.logger.exception("Lỗi lưu combo")
            flash("Không thể lưu combo.", "danger")
    return render_template("combo_form.html", combo=combo, products=products)


@products_bp.route("/combos/<int:combo_id>/delete", methods=["POST"])
@login_required
def combo_delete(combo_id):
    combo = db.session.get(ProductCombo, combo_id)
    if combo is None:
        abort(404)
    try:
        db.session.delete(combo)
        db.session.commit()
        flash("Đã xóa combo.", "success")
    except Exception:
        db.session.rollback()
        flash("Không thể xóa combo.", "danger")
    return redirect(url_for("products.combos"))

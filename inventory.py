
import math
from datetime import datetime, date, timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from uuid import uuid4

from flask import (
    Blueprint, render_template, request,
    redirect, url_for, flash, abort, current_app
)
from sqlalchemy.exc import SQLAlchemyError

from extensions import db
from models import (
    Ingredient,
    IngredientPriceHistory,
    Employee,
    ImportSlip,
    ImportSlipDetail,
    IngredientBatch,
    ExportSlip,
    ExportSlipDetail,
    DiscardSlip,
    OrderIngredientMovement,
    Product,
    ProductIngredient,
    StockMovement,
    StocktakeSlip,
    StocktakeSlipDetail,
    Supplier,
)
from utils import admin_required
from image_utils import delete_cloudinary_assets, save_image_to_cloudinary


inventory_bp = Blueprint(
    "inventory",
    __name__,
    url_prefix="/inventory"
)

CENT = Decimal("0.01")


# =========================================================
# HÀM HỖ TRỢ
# =========================================================

def get_positive_number(value):
    """Chuyển dữ liệu thành số thực dương hợp lệ."""
    try:
        number = float(value)
        if not math.isfinite(number) or number <= 0:
            return None
        return number
    except (ValueError, TypeError):
        return None


def get_non_negative_number(value):
    """Chuyển dữ liệu thành số thực không âm hợp lệ."""
    try:
        number = float(value)
        if not math.isfinite(number) or number < 0:
            return None
        return number
    except (ValueError, TypeError):
        return None


def get_valid_price(value):
    """Chuyển đơn giá thành Decimal không âm."""
    try:
        price = Decimal(str(value).strip())

        if not price.is_finite() or price < 0:
            return None

        return price.quantize(CENT, rounding=ROUND_HALF_UP)

    except (InvalidOperation, ValueError, TypeError):
        return None


def validate_ingredient(name, unit):
    """Kiểm tra tên và đơn vị nguyên liệu."""
    if not name or not unit:
        return "Vui lòng nhập đầy đủ tên và đơn vị nguyên liệu."

    if len(name) > 120:
        return "Tên nguyên liệu không được vượt quá 120 ký tự."

    if len(unit) > 30:
        return "Đơn vị tính không được vượt quá 30 ký tự."

    return None


def get_export_stock(ingredient):
    """
    Tính lượng nguyên liệu có thể xuất.

    - Lô còn hạn: được phép xuất.
    - Lô hết hạn: không được phép xuất.
    - Tồn kho cũ chưa quản lý theo lô: vẫn được phép xuất.
    - Ưu tiên lô gần hết hạn trước theo FEFO.
    """

    all_batches = (
        IngredientBatch.query
        .filter(
            IngredientBatch.ingredient_id == ingredient.id,
            IngredientBatch.remaining_quantity > 0
        )
        .order_by(
            IngredientBatch.expiry_date.asc(),
            IngredientBatch.received_at.asc(),
            IngredientBatch.id.asc()
        )
        .with_for_update()
        .all()
    )

    tracked_quantity = sum(
        batch.remaining_quantity for batch in all_batches
    )

    legacy_quantity = max(
        ingredient.quantity - tracked_quantity,
        0
    )

    today = date.today()

    available_batches = [
        batch for batch in all_batches if batch.expiry_date >= today
    ]

    batch_quantity = sum(
        batch.remaining_quantity for batch in available_batches
    )

    return {
        "batches": available_batches,
        "legacy_quantity": legacy_quantity,
        "available_quantity": batch_quantity + legacy_quantity
    }


def get_batch_expiry_alerts(as_of=None):
    """Return positive-stock batches that are expired or expire within 7 days."""
    as_of = as_of or date.today()
    warning_date = as_of + timedelta(days=7)

    batches = (
        IngredientBatch.query
        .filter(IngredientBatch.remaining_quantity > 0)
        .order_by(
            IngredientBatch.expiry_date.asc(),
            IngredientBatch.received_at.asc(),
            IngredientBatch.id.asc()
        )
        .all()
    )

    return {
        "batches": batches,
        "expired_batches": [
            batch for batch in batches if batch.expiry_date < as_of
        ],
        "expiring_batches": [
            batch for batch in batches
            if as_of <= batch.expiry_date <= warning_date
        ],
        "today": as_of,
        "warning_date": warning_date
    }


def get_discard_stock(ingredient):
    """Lấy các lô theo FEFO, bao gồm cả lô đã hết hạn để ghi nhận hủy."""
    batches = (
        IngredientBatch.query
        .filter(
            IngredientBatch.ingredient_id == ingredient.id,
            IngredientBatch.remaining_quantity > 0
        )
        .order_by(
            IngredientBatch.expiry_date.asc(),
            IngredientBatch.received_at.asc(),
            IngredientBatch.id.asc()
        )
        .with_for_update()
        .all()
    )

    tracked_quantity = sum(
        batch.remaining_quantity for batch in batches
    )
    legacy_quantity = max(
        ingredient.quantity - tracked_quantity,
        0
    )

    return {
        "batches": batches,
        "legacy_quantity": legacy_quantity,
        "available_quantity": max(ingredient.quantity, 0)
    }


def deduct_stock_by_fefo(ingredient, quantity, stock_info):
    """
    Trừ tồn từ các lô theo FEFO, sau khi đã kiểm tra đủ số lượng.
    """

    remaining = quantity
    used_batches = []

    for batch in stock_info["batches"]:
        if remaining <= 0:
            break

        used = min(batch.remaining_quantity, remaining)

        batch.remaining_quantity -= used
        remaining -= used

        if used > 0:
            used_batches.append((batch, used))

    if remaining > stock_info["legacy_quantity"] + 1e-9:
        raise ValueError(
            f"Tồn kho khả dụng của {ingredient.name} đã thay đổi."
        )

    legacy_used = remaining
    ingredient.quantity -= quantity

    if ingredient.quantity < 0 and ingredient.quantity > -1e-9:
        ingredient.quantity = 0

    return {
        "batches": used_batches,
        "legacy_quantity": legacy_used,
    }


def format_fefo_usage(stock_usage):
    labels = [
        f"{batch.batch_code}: {quantity:g}"
        for batch, quantity in stock_usage["batches"]
    ]
    legacy_quantity = stock_usage["legacy_quantity"]
    if legacy_quantity > 0:
        labels.append(f"Tồn cũ: {legacy_quantity:g}")
    return ", ".join(labels)


def generate_slip_code(prefix):
    """Sinh mã phiếu duy nhất."""
    return (
        f"{prefix}-{datetime.now().strftime('%Y%m%d-%H%M%S')}-"
        f"{uuid4().hex[:6].upper()}"
    )


# =========================================================
# TRANG QUẢN LÝ KHO
# =========================================================

@inventory_bp.route("/")
@admin_required
def index():
    search = request.args.get("search", "").strip()

    query = Ingredient.query

    if search:
        query = query.filter(
            Ingredient.name.ilike(f"%{search}%")
        )

    ingredients = query.order_by(
        Ingredient.name.asc()
    ).all()

    all_ingredients = Ingredient.query.order_by(
        Ingredient.name.asc()
    ).all()

    movements = (
        StockMovement.query
        .order_by(StockMovement.created_at.desc())
        .limit(50)
        .all()
    )

    order_movements = (
        OrderIngredientMovement.query
        .order_by(OrderIngredientMovement.created_at.desc())
        .limit(50)
        .all()
    )

    export_slips = (
        ExportSlip.query
        .order_by(ExportSlip.created_at.desc())
        .limit(50)
        .all()
    )
    import_slips = (
        ImportSlip.query
        .order_by(ImportSlip.created_at.desc())
        .limit(50)
        .all()
    )
    stocktake_slips = (
        StocktakeSlip.query
        .order_by(StocktakeSlip.created_at.desc())
        .limit(50)
        .all()
    )
    discard_slips = (
        DiscardSlip.query
        .order_by(
            DiscardSlip.discarded_on.desc(),
            DiscardSlip.created_at.desc()
        )
        .limit(50)
        .all()
    )
    employees = (
        Employee.query
        .filter_by(active=True)
        .order_by(Employee.name.asc())
        .all()
    )
    active_inventory_tab = request.args.get("tab", "import")
    if active_inventory_tab not in {
        "import", "export", "stocktake", "discard", "recipe"
    }:
        active_inventory_tab = "import"

    total_ingredients = len(all_ingredients)

    low_stock_count = sum(
        1 for item in all_ingredients
        if item.quantity <= item.min_quantity
    )

    out_of_stock_count = sum(
        1 for item in all_ingredients
        if item.quantity <= 0
    )

    expiry_alerts = get_batch_expiry_alerts()

    return render_template(
        "inventory.html",
        ingredients=ingredients,
        all_ingredients=all_ingredients,
        employees=employees,
        suppliers=Supplier.query.filter_by(
            active=True
        ).order_by(Supplier.name.asc()).all(),
        products=Product.query.order_by(
            Product.name.asc()
        ).all(),
        recipes=(
            ProductIngredient.query
            .join(Product)
            .join(Ingredient)
            .order_by(
                Product.name.asc(),
                Ingredient.name.asc()
            )
            .all()
        ),
                search=search,
            movements=movements,
            order_movements=order_movements,
            export_slips=export_slips,
            total_ingredients=total_ingredients,
            low_stock_count=low_stock_count,
            out_of_stock_count=out_of_stock_count,
            batches=expiry_alerts["batches"],
            expired_batches=expiry_alerts["expired_batches"],
            expiring_batches=expiry_alerts["expiring_batches"],
            today=expiry_alerts["today"],
            warning_date=expiry_alerts["warning_date"],
            stocktake_slips=stocktake_slips,
            import_slips=import_slips,
            discard_slips=discard_slips,
            active_inventory_tab=active_inventory_tab,
        )

# =========================================================
# THÊM NGUYÊN LIỆU
# =========================================================

@inventory_bp.route("/ingredient", methods=["POST"])
@admin_required
def add_ingredient():
    name = request.form.get("name", "").strip()
    unit = request.form.get("unit", "").strip()

    error = validate_ingredient(name, unit)

    if error:
        flash(error, "danger")
        return redirect(url_for("inventory.index"))

    quantity = get_non_negative_number(
        request.form.get("quantity", "0")
    )

    minimum = get_non_negative_number(
        request.form.get("min_quantity", "0")
    )

    if quantity is None or minimum is None:
        flash(
            "Số lượng và mức tồn tối thiểu phải là số hợp lệ, không âm.",
            "danger"
        )
        return redirect(url_for("inventory.index"))

    uploaded_public_ids = []

    try:
        image_filename = None
        image = request.files.get("image")
        if image and image.filename:
            image_result = save_image_to_cloudinary(image, "ingredients")
            if image_result is None:
                raise ValueError("Không nhận được ảnh nguyên liệu hợp lệ.")
            image_filename, public_id = image_result
            uploaded_public_ids.append(public_id)

        ingredient = Ingredient(
            name=name,
            unit=unit,
            quantity=quantity,
            min_quantity=minimum,
            image_filename=image_filename
        )

        db.session.add(ingredient)
        db.session.flush()

        if quantity > 0:
            db.session.add(
                StockMovement(
                    ingredient_id=ingredient.id,
                    movement_type="IN",
                    quantity=quantity,
                    note="Số lượng tồn kho ban đầu"
                )
            )

        db.session.commit()
        flash("Thêm nguyên liệu thành công.", "success")

    except ValueError as error:
        db.session.rollback()
        delete_cloudinary_assets(uploaded_public_ids)
        flash(str(error), "danger")
    except SQLAlchemyError:
        db.session.rollback()
        delete_cloudinary_assets(uploaded_public_ids)
        current_app.logger.exception("Không thể lưu nguyên liệu")
        flash("Không thể thêm nguyên liệu. Vui lòng thử lại.", "danger")
    except Exception:
        db.session.rollback()
        delete_cloudinary_assets(uploaded_public_ids)
        current_app.logger.exception("Lỗi khi thêm nguyên liệu")
        flash(
            "Không thể thêm nguyên liệu. Vui lòng thử lại.",
            "danger"
        )

    return redirect(url_for("inventory.index"))


# =========================================================
# SỬA NGUYÊN LIỆU
# =========================================================

@inventory_bp.route(
    "/ingredient/<int:ingredient_id>/edit",
    methods=["POST"]
)
@admin_required
def edit_ingredient(ingredient_id):
    ingredient = db.session.get(Ingredient, ingredient_id)

    if ingredient is None:
        abort(404)

    name = request.form.get("name", "").strip()
    unit = request.form.get("unit", "").strip()

    error = validate_ingredient(name, unit)

    if error:
        flash(error, "danger")
        return redirect(url_for("inventory.index"))

    minimum = get_non_negative_number(
        request.form.get("min_quantity", "0")
    )

    if minimum is None:
        flash(
            "Mức tồn tối thiểu phải là số hợp lệ và không âm.",
            "danger"
        )
        return redirect(url_for("inventory.index"))

    ingredient.name = name
    ingredient.unit = unit
    ingredient.min_quantity = minimum

    try:
        db.session.commit()
        flash("Cập nhật nguyên liệu thành công.", "success")

    except Exception:
        db.session.rollback()
        flash("Không thể cập nhật nguyên liệu.", "danger")

    return redirect(url_for("inventory.index"))


# =========================================================
# XÓA NGUYÊN LIỆU
# =========================================================

@inventory_bp.route(
    "/ingredient/<int:ingredient_id>/delete",
    methods=["POST"]
)
@admin_required
def delete_ingredient(ingredient_id):
    ingredient = db.session.get(Ingredient, ingredient_id)

    if ingredient is None:
        abort(404)

    has_movement = StockMovement.query.filter_by(
        ingredient_id=ingredient.id
    ).first()

    has_order_history = OrderIngredientMovement.query.filter_by(
        ingredient_id=ingredient.id
    ).first()

    has_recipe = ProductIngredient.query.filter_by(
        ingredient_id=ingredient.id
    ).first()

    has_import_detail = ImportSlipDetail.query.filter_by(
        ingredient_id=ingredient.id
    ).first()

    has_price_history = IngredientPriceHistory.query.filter_by(
        ingredient_id=ingredient.id
    ).first()

    has_batch = IngredientBatch.query.filter_by(
        ingredient_id=ingredient.id
    ).first()

    has_export_detail = ExportSlipDetail.query.filter_by(
        ingredient_id=ingredient.id
    ).first()

    if any((
        has_movement,
        has_order_history,
        has_recipe,
        has_import_detail,
        has_price_history,
        has_batch,
        has_export_detail
    )):
        flash(
            "Nguyên liệu đã có lịch sử nhập xuất, đang được dùng "
            "trong định mức hoặc có lịch sử lô hàng nên không thể xóa.",
            "danger"
        )
        return redirect(url_for("inventory.index"))

    try:
        db.session.delete(ingredient)
        db.session.commit()
        flash("Đã xóa nguyên liệu.", "success")

    except Exception:
        db.session.rollback()
        flash("Không thể xóa nguyên liệu.", "danger")

    return redirect(url_for("inventory.index"))


# =========================================================
# ĐỊNH MỨC NGUYÊN LIỆU THEO SẢN PHẨM
# =========================================================

@inventory_bp.route("/recipe", methods=["POST"])
@admin_required
def add_recipe():
    try:
        product_id = int(request.form.get("product_id", ""))
        ingredient_id = int(request.form.get("ingredient_id", ""))
    except (TypeError, ValueError):
        flash(
            "Vui lòng chọn sản phẩm và nguyên liệu hợp lệ.",
            "danger"
        )
        return redirect(url_for("inventory.index", tab="recipe"))

    quantity = get_positive_number(
        request.form.get("quantity", "")
    )

    if quantity is None:
        flash(
            "Định mức phải là số hợp lệ lớn hơn 0.",
            "danger"
        )
        return redirect(url_for("inventory.index", tab="recipe"))

    if not db.session.get(Product, product_id):
        flash("Sản phẩm không tồn tại.", "danger")
        return redirect(url_for("inventory.index", tab="recipe"))

    if not db.session.get(Ingredient, ingredient_id):
        flash("Nguyên liệu không tồn tại.", "danger")
        return redirect(url_for("inventory.index", tab="recipe"))

    existing_recipe = ProductIngredient.query.filter_by(
        product_id=product_id,
        ingredient_id=ingredient_id
    ).first()

    if existing_recipe:
        flash(
            "Nguyên liệu đã có trong định mức sản phẩm này.",
            "danger"
        )
        return redirect(url_for("inventory.index", tab="recipe"))

    recipe = ProductIngredient(
        product_id=product_id,
        ingredient_id=ingredient_id,
        quantity=quantity
    )

    db.session.add(recipe)

    try:
        db.session.commit()
        flash(
            "Đã thêm nguyên liệu vào định mức sản phẩm.",
            "success"
        )
    except SQLAlchemyError:
        db.session.rollback()
        flash(
            "Không thể lưu định mức. Vui lòng thử lại.",
            "danger"
        )

    return redirect(url_for("inventory.index", tab="recipe"))


@inventory_bp.route(
    "/recipe/<int:recipe_id>/edit",
    methods=["POST"]
)
@admin_required
def edit_recipe(recipe_id):
    recipe = db.session.get(ProductIngredient, recipe_id)

    if recipe is None:
        abort(404)

    quantity = get_positive_number(
        request.form.get("quantity", "")
    )

    if quantity is None:
        flash(
            "Định mức phải là số hợp lệ lớn hơn 0.",
            "danger"
        )
        return redirect(url_for("inventory.index", tab="recipe"))

    recipe.quantity = quantity

    try:
        db.session.commit()
        flash("Đã cập nhật định mức sản phẩm.", "success")

    except SQLAlchemyError:
        db.session.rollback()
        flash(
            "Không thể cập nhật định mức. Vui lòng thử lại.",
            "danger"
        )

    return redirect(url_for("inventory.index", tab="recipe"))


@inventory_bp.route(
    "/recipe/<int:recipe_id>/delete",
    methods=["POST"]
)
@admin_required
def delete_recipe(recipe_id):
    recipe = db.session.get(ProductIngredient, recipe_id)

    if recipe is None:
        abort(404)

    db.session.delete(recipe)

    try:
        db.session.commit()
        flash(
            "Đã xóa nguyên liệu khỏi định mức sản phẩm.",
            "success"
        )

    except SQLAlchemyError:
        db.session.rollback()
        flash(
            "Không thể xóa định mức. Vui lòng thử lại.",
            "danger"
        )

    return redirect(url_for("inventory.index", tab="recipe"))


# =========================================================
# GIAO DỊCH NHẬP / XUẤT KHO THỦ CÔNG
# =========================================================

@inventory_bp.route("/movement", methods=["POST"])
@admin_required
def movement():
    try:
        ingredient_id = int(
            request.form.get("ingredient_id", "")
        )
    except (ValueError, TypeError):
        flash(
            "Vui lòng chọn nguyên liệu hợp lệ.",
            "danger"
        )
        return redirect(url_for("inventory.index"))

    ingredient = db.session.get(Ingredient, ingredient_id)

    if ingredient is None:
        abort(404)

    quantity = get_positive_number(
        request.form.get("quantity", "")
    )

    movement_type = request.form.get("movement_type", "")
    note = request.form.get("note", "").strip()

    if quantity is None:
        flash(
            "Số lượng giao dịch phải là số hợp lệ lớn hơn 0.",
            "danger"
        )
        return redirect(url_for("inventory.index"))

    if movement_type not in ("IN", "OUT"):
        flash("Loại giao dịch không hợp lệ.", "danger")
        return redirect(url_for("inventory.index"))

    if len(note) > 255:
        flash(
            "Ghi chú không được vượt quá 255 ký tự.",
            "danger"
        )
        return redirect(url_for("inventory.index"))

    try:
        if movement_type == "IN":
            ingredient.quantity += quantity
            message = "Nhập kho thành công."

        else:
            stock_info = get_export_stock(ingredient)

            if stock_info["available_quantity"] + 1e-9 < quantity:
                flash(
                    "Không đủ nguyên liệu còn hạn sử dụng để xuất kho. "
                    f"Số lượng có thể xuất: "
                    f"{stock_info['available_quantity']:g} "
                    f"{ingredient.unit}.",
                    "danger"
                )
                return redirect(url_for("inventory.index"))

            stock_usage = deduct_stock_by_fefo(
                ingredient,
                quantity,
                stock_info
            )

            usage_note = format_fefo_usage(stock_usage)
            if usage_note:
                batch_note = "Lô xuất: " + usage_note
                note = f"{note} | {batch_note}" if note else batch_note

            message = "Xuất kho thành công."

        db.session.add(
            StockMovement(
                ingredient_id=ingredient.id,
                movement_type=movement_type,
                quantity=quantity,
                note=note or (
                    "Nhập kho" if movement_type == "IN"
                    else "Xuất kho"
                )
            )
        )

        db.session.commit()
        flash(message, "success")

    except Exception:
        db.session.rollback()
        flash(
            "Giao dịch thất bại. Dữ liệu kho chưa được thay đổi.",
            "danger"
        )

    return redirect(url_for("inventory.index"))


# =========================================================
# THÊM NHÀ CUNG CẤP
# =========================================================

@inventory_bp.route("/supplier", methods=["POST"])
@admin_required
def add_supplier():
    """Thêm nhà cung cấp nguyên liệu."""

    name = request.form.get("name", "").strip()
    phone = request.form.get("phone", "").strip()
    address = request.form.get("address", "").strip()

    if not name:
        flash("Vui lòng nhập tên nhà cung cấp.", "danger")
        return redirect(url_for("inventory.index"))

    if len(name) > 120 or len(phone) > 20 or len(address) > 255:
        flash(
            "Thông tin nhà cung cấp vượt quá độ dài cho phép.",
            "danger"
        )
        return redirect(url_for("inventory.index"))

    existing = Supplier.query.filter(
        db.func.lower(Supplier.name) == name.lower()
    ).first()

    if existing:
        flash("Nhà cung cấp này đã tồn tại.", "warning")
        return redirect(url_for("inventory.index"))

    try:
        supplier = Supplier(
            name=name,
            phone=phone or None,
            address=address or None,
            active=True
        )

        db.session.add(supplier)
        db.session.commit()

        flash("Thêm nhà cung cấp thành công.", "success")

    except SQLAlchemyError:
        db.session.rollback()
        flash(
            "Không thể thêm nhà cung cấp. Vui lòng thử lại.",
            "danger"
        )

    return redirect(url_for("inventory.index"))


# =========================================================
# TẠO PHIẾU NHẬP KHO PN
# =========================================================

@inventory_bp.route("/import-slip", methods=["POST"])
@admin_required
def create_import_slip():
    """Tạo phiếu nhập kho và lưu thông tin từng lô nguyên liệu."""

    ingredient_ids = request.form.getlist("ingredient_id")
    quantities = request.form.getlist("quantity")
    unit_prices = request.form.getlist("unit_price")
    expiry_dates = request.form.getlist("expiry_date")

    note = request.form.get("note", "").strip()
    raw_supplier_id = request.form.get("supplier_id", "").strip()

    try:
        supplier_id = int(raw_supplier_id)
    except (ValueError, TypeError):
        flash("Vui lòng chọn nhà cung cấp.", "danger")
        return redirect(url_for("inventory.index"))

    supplier = Supplier.query.filter_by(
        id=supplier_id,
        active=True
    ).first()

    if supplier is None:
        flash("Nhà cung cấp không hợp lệ.", "danger")
        return redirect(url_for("inventory.index"))

    if len(note) > 255:
        flash("Ghi chú không được vượt quá 255 ký tự.", "danger")
        return redirect(url_for("inventory.index"))

    if not ingredient_ids:
        flash(
            "Phiếu nhập phải có ít nhất một nguyên liệu.",
            "danger"
        )
        return redirect(url_for("inventory.index"))

    if not (
        len(ingredient_ids)
        == len(quantities)
        == len(unit_prices)
        == len(expiry_dates)
    ):
        flash(
            "Dữ liệu các dòng nhập không hợp lệ.",
            "danger"
        )
        return redirect(url_for("inventory.index"))

    if len(set(ingredient_ids)) != len(ingredient_ids):
        flash(
            "Mỗi nguyên liệu chỉ được xuất hiện một lần trong một phiếu nhập.",
            "danger"
        )
        return redirect(url_for("inventory.index"))

    validated_items = []
    total_amount = Decimal("0.00")

    for raw_id, raw_quantity, raw_price, raw_expiry in zip(
        ingredient_ids,
        quantities,
        unit_prices,
        expiry_dates,
        strict=True
    ):
        try:
            ingredient_id = int(raw_id)
        except (ValueError, TypeError):
            flash("Nguyên liệu được chọn không hợp lệ.", "danger")
            return redirect(url_for("inventory.index"))

        ingredient = db.session.get(Ingredient, ingredient_id)

        if ingredient is None:
            flash(
                "Có nguyên liệu không còn tồn tại.",
                "danger"
            )
            return redirect(url_for("inventory.index"))

        quantity = get_positive_number(raw_quantity)
        unit_price = get_valid_price(raw_price)

        if quantity is None:
            flash(
                f"Số lượng nhập của {ingredient.name} phải lớn hơn 0.",
                "danger"
            )
            return redirect(url_for("inventory.index"))

        if unit_price is None:
            flash(
                f"Đơn giá của {ingredient.name} không hợp lệ.",
                "danger"
            )
            return redirect(url_for("inventory.index"))

        try:
            expiry_date = date.fromisoformat(raw_expiry)
        except (ValueError, TypeError):
            flash(
                f"Hạn sử dụng của {ingredient.name} không hợp lệ.",
                "danger"
            )
            return redirect(url_for("inventory.index"))

        if expiry_date < date.today():
            flash(
                f"Hạn sử dụng của {ingredient.name} không được ở quá khứ.",
                "danger"
            )
            return redirect(url_for("inventory.index"))

        line_total = (
            Decimal(str(quantity)) * unit_price
        ).quantize(CENT, rounding=ROUND_HALF_UP)

        total_amount += line_total

        validated_items.append({
            "ingredient": ingredient,
            "quantity": quantity,
            "unit_price": unit_price,
            "line_total": line_total,
            "expiry_date": expiry_date
        })

    total_amount = total_amount.quantize(
        CENT,
        rounding=ROUND_HALF_UP
    )

    try:
        slip_code = generate_slip_code("PN")

        slip = ImportSlip(
            slip_code=slip_code,
            supplier_id=supplier.id,
            total_amount=total_amount,
            note=note or None
        )

        db.session.add(slip)
        db.session.flush()

        for item in validated_items:
            ingredient = item["ingredient"]
            quantity = item["quantity"]
            unit_price = item["unit_price"]
            line_total = item["line_total"]

            ingredient.quantity += quantity

            detail = ImportSlipDetail(
                import_slip_id=slip.id,
                ingredient_id=ingredient.id,
                quantity=quantity,
                unit_price=unit_price,
                line_total=line_total
            )

            db.session.add(detail)
            db.session.flush()

            batch = IngredientBatch(
                batch_code=(
                    f"LO-{datetime.now().strftime('%Y%m%d')}-"
                    f"{uuid4().hex[:8].upper()}"
                ),
                ingredient_id=ingredient.id,
                import_slip_detail_id=detail.id,
                received_quantity=quantity,
                remaining_quantity=quantity,
                expiry_date=item["expiry_date"]
            )

            price_history = IngredientPriceHistory(
                ingredient_id=ingredient.id,
                import_slip_id=slip.id,
                unit_price=unit_price
            )

            stock_movement = StockMovement(
                ingredient_id=ingredient.id,
                movement_type="IN",
                quantity=quantity,
                note=f"Nhập theo phiếu {slip_code}"
            )

            db.session.add_all([
                batch,
                price_history,
                stock_movement
            ])

        db.session.commit()

        flash(
            f"Tạo phiếu nhập {slip_code} thành công. "
            f"Tổng tiền: {total_amount:,.0f} VNĐ.",
            "success"
        )

    except Exception:
        db.session.rollback()
        flash(
            "Tạo phiếu nhập thất bại. Dữ liệu kho chưa được thay đổi.",
            "danger"
        )

    return redirect(url_for("inventory.index"))


# =========================================================
# TẠO PHIẾU XUẤT KHO PX NHIỀU NGUYÊN LIỆU
# =========================================================

@inventory_bp.route("/export-slip", methods=["POST"])
@admin_required
def create_export_slip():
    """Tạo phiếu xuất kho nhiều nguyên liệu trong một giao dịch."""

    reason = request.form.get("reason", "").strip()
    note = request.form.get("note", "").strip()

    ingredient_ids = request.form.getlist("ingredient_id")
    quantities = request.form.getlist("quantity")

    if not reason:
        flash("Vui lòng nhập lý do xuất kho.", "danger")
        return redirect(url_for("inventory.index"))

    if len(reason) > 255:
        flash(
            "Lý do xuất kho không được vượt quá 255 ký tự.",
            "danger"
        )
        return redirect(url_for("inventory.index"))

    if len(note) > 255:
        flash(
            "Ghi chú không được vượt quá 255 ký tự.",
            "danger"
        )
        return redirect(url_for("inventory.index"))

    if not ingredient_ids:
        flash(
            "Phiếu xuất phải có ít nhất một nguyên liệu.",
            "danger"
        )
        return redirect(url_for("inventory.index"))

    if len(ingredient_ids) != len(quantities):
        flash(
            "Dữ liệu các dòng xuất không hợp lệ.",
            "danger"
        )
        return redirect(url_for("inventory.index"))

    if len(set(ingredient_ids)) != len(ingredient_ids):
        flash(
            "Mỗi nguyên liệu chỉ được xuất hiện một lần trong một phiếu.",
            "danger"
        )
        return redirect(url_for("inventory.index"))

    validated_items = []

    try:
        # Khóa và kiểm tra toàn bộ nguyên liệu trước khi trừ kho.
        for raw_id, raw_quantity in zip(
            ingredient_ids,
            quantities,
            strict=True
        ):
            try:
                ingredient_id = int(raw_id)
            except (ValueError, TypeError):
                flash(
                    "Nguyên liệu được chọn không hợp lệ.",
                    "danger"
                )
                return redirect(url_for("inventory.index"))

            ingredient = (
                Ingredient.query
                .filter_by(id=ingredient_id)
                .with_for_update()
                .first()
            )

            if ingredient is None:
                flash(
                    "Có nguyên liệu không còn tồn tại.",
                    "danger"
                )
                return redirect(url_for("inventory.index"))

            quantity = get_positive_number(raw_quantity)

            if quantity is None:
                flash(
                    f"Số lượng xuất của {ingredient.name} "
                    f"phải lớn hơn 0.",
                    "danger"
                )
                return redirect(url_for("inventory.index"))

            stock_info = get_export_stock(ingredient)

            if stock_info["available_quantity"] + 1e-9 < quantity:
                flash(
                    f"Nguyên liệu {ingredient.name} không đủ tồn kho "
                    f"còn hạn. Có thể xuất: "
                    f"{stock_info['available_quantity']:g} "
                    f"{ingredient.unit}; yêu cầu: {quantity:g}.",
                    "danger"
                )
                return redirect(url_for("inventory.index"))

            validated_items.append({
                "ingredient": ingredient,
                "quantity": quantity,
                "stock_info": stock_info
            })

        # Chỉ tạo phiếu sau khi tất cả nguyên liệu hợp lệ.
        slip_code = generate_slip_code("PX")

        slip = ExportSlip(
            slip_code=slip_code,
            reason=reason,
            note=note or None
        )

        db.session.add(slip)
        db.session.flush()

        for item in validated_items:
            ingredient = item["ingredient"]
            quantity = item["quantity"]

            stock_usage = deduct_stock_by_fefo(
                ingredient,
                quantity,
                item["stock_info"]
            )

            detail = ExportSlipDetail(
                export_slip_id=slip.id,
                ingredient_id=ingredient.id,
                quantity=quantity
            )

            movement_note = f"Xuất theo phiếu {slip_code}"

            usage_note = format_fefo_usage(stock_usage)
            if usage_note:
                movement_note += (
                    " | Lô xuất: " + usage_note
                )

            stock_movement = StockMovement(
                ingredient_id=ingredient.id,
                movement_type="OUT",
                quantity=quantity,
                note=movement_note
            )

            db.session.add_all([
                detail,
                stock_movement
            ])

        db.session.commit()

        flash(
            f"Tạo phiếu xuất {slip_code} thành công.",
            "success"
        )

    except Exception:
        db.session.rollback()
        flash(
            "Tạo phiếu xuất thất bại. Toàn bộ dữ liệu kho đã được "
            "hoàn tác, không có nguyên liệu nào bị trừ một phần.",
            "danger"
        )

    return redirect(url_for("inventory.index"))


@inventory_bp.route("/discard-slip", methods=["POST"])
@admin_required
def create_discard_slip():
    """Hủy nguyên liệu theo FEFO và lưu lịch sử người thực hiện."""
    redirect_url = url_for("inventory.index", tab="discard")
    reason = request.form.get("reason", "").strip()
    employee_choice = request.form.get("employee_id", "").strip()
    custom_employee_name = request.form.get(
        "custom_employee_name", ""
    ).strip()
    raw_discarded_on = request.form.get("discarded_on", "").strip()
    raw_ingredient_id = request.form.get("ingredient_id", "").strip()
    raw_quantity = request.form.get("quantity", "").strip()

    if not reason:
        flash("Vui lòng nhập lý do hủy nguyên liệu.", "danger")
        return redirect(redirect_url)

    if len(reason) > 255:
        flash(
            "Lý do hủy không được vượt quá 255 ký tự.",
            "danger"
        )
        return redirect(redirect_url)

    try:
        discarded_on = datetime.strptime(
            raw_discarded_on,
            "%Y-%m-%d"
        ).date()
    except ValueError:
        flash("Vui lòng chọn ngày hủy hợp lệ.", "danger")
        return redirect(redirect_url)

    try:
        ingredient_id = int(raw_ingredient_id)
    except (ValueError, TypeError):
        flash("Vui lòng chọn nguyên liệu cần hủy.", "danger")
        return redirect(redirect_url)

    quantity = get_positive_number(raw_quantity)
    if quantity is None:
        flash("Số lượng hủy phải lớn hơn 0.", "danger")
        return redirect(redirect_url)

    employee_id = None
    if employee_choice == "custom":
        employee_name = custom_employee_name
        if not employee_name:
            flash("Vui lòng nhập tên nhân viên thực hiện.", "danger")
            return redirect(redirect_url)
        if len(employee_name) > 120:
            flash(
                "Tên nhân viên không được vượt quá 120 ký tự.",
                "danger"
            )
            return redirect(redirect_url)
    else:
        try:
            employee_id = int(employee_choice)
        except (ValueError, TypeError):
            flash("Vui lòng chọn hoặc nhập nhân viên hủy.", "danger")
            return redirect(redirect_url)

        employee = Employee.query.filter_by(
            id=employee_id,
            active=True
        ).first()
        if employee is None:
            flash("Nhân viên được chọn không hợp lệ.", "danger")
            return redirect(redirect_url)
        employee_name = employee.name

    ingredient = (
        Ingredient.query
        .filter_by(id=ingredient_id)
        .with_for_update()
        .first()
    )
    if ingredient is None:
        flash("Nguyên liệu được chọn không còn tồn tại.", "danger")
        return redirect(redirect_url)

    stock_info = get_discard_stock(ingredient)
    if stock_info["available_quantity"] + 1e-9 < quantity:
        flash(
            f"Nguyên liệu {ingredient.name} không đủ tồn kho để hủy. "
            f"Còn {stock_info['available_quantity']:g} "
            f"{ingredient.unit}.",
            "danger"
        )
        return redirect(redirect_url)

    slip_code = generate_slip_code("PH")

    try:
        deduct_stock_by_fefo(ingredient, quantity, stock_info)
        slip = DiscardSlip(
            slip_code=slip_code,
            ingredient_id=ingredient.id,
            employee_name=employee_name,
            quantity=quantity,
            reason=reason,
            discarded_on=discarded_on
        )
        stock_movement = StockMovement(
            ingredient_id=ingredient.id,
            movement_type="OUT",
            quantity=quantity,
            note=f"Hủy theo phiếu {slip_code}"
        )
        db.session.add_all([slip, stock_movement])
        db.session.commit()
    except ValueError as error:
        db.session.rollback()
        flash(str(error), "danger")
        return redirect(redirect_url)
    except SQLAlchemyError:
        db.session.rollback()
        current_app.logger.exception(
            "Không thể tạo phiếu hủy nguyên liệu."
        )
        flash(
            "Tạo phiếu hủy thất bại. Tồn kho đã được hoàn tác.",
            "danger"
        )
        return redirect(redirect_url)

    flash(f"Tạo phiếu hủy {slip_code} thành công.", "success")
    return redirect(redirect_url)


# =========================================================
# TẠO PHIẾU KIỂM KHO KK
# =========================================================

@inventory_bp.route("/stocktake-slip", methods=["POST"])
@admin_required
def create_stocktake_slip():
    """Tạo phiếu kiểm kho và điều chỉnh tồn kho theo số lượng thực tế."""

    checked_by = request.form.get("checked_by", "").strip()
    reason = request.form.get("reason", "").strip()
    note = request.form.get("note", "").strip()

    ingredient_ids = request.form.getlist("ingredient_id")
    actual_quantities = request.form.getlist("actual_quantity")

    # Kiểm tra thông tin phiếu
    if not checked_by or not reason:
        flash("Vui lòng nhập người kiểm kho và lý do kiểm kho.", "danger")
        return redirect(url_for("inventory.index"))

    if len(checked_by) > 120 or len(reason) > 255 or len(note) > 255:
        flash("Thông tin phiếu kiểm kho vượt quá giới hạn ký tự.", "danger")
        return redirect(url_for("inventory.index"))

    if not ingredient_ids:
        flash("Phiếu kiểm kho phải có ít nhất một nguyên liệu.", "danger")
        return redirect(url_for("inventory.index"))

    if len(ingredient_ids) != len(actual_quantities):
        flash("Dữ liệu nguyên liệu kiểm kho không hợp lệ.", "danger")
        return redirect(url_for("inventory.index"))

    if len(set(ingredient_ids)) != len(ingredient_ids):
        flash("Mỗi nguyên liệu chỉ được kiểm kho một lần trong một phiếu.", "danger")
        return redirect(url_for("inventory.index"))

    try:
        validated_items = []

        # Kiểm tra toàn bộ dữ liệu trước khi cập nhật kho
        for raw_id, raw_actual in zip(
            ingredient_ids,
            actual_quantities,
            strict=True
        ):
            try:
                ingredient_id = int(raw_id)
            except (ValueError, TypeError):
                raise ValueError("Nguyên liệu được chọn không hợp lệ.")

            ingredient = (
                Ingredient.query
                .filter_by(id=ingredient_id)
                .with_for_update()
                .first()
            )

            if ingredient is None:
                raise ValueError("Có nguyên liệu không còn tồn tại.")

            actual_quantity = get_non_negative_number(raw_actual)

            if actual_quantity is None:
                raise ValueError(
                    f"Số lượng thực tế của {ingredient.name} không hợp lệ."
                )

            system_quantity = float(ingredient.quantity or 0)
            difference = actual_quantity - system_quantity

            validated_items.append({
                "ingredient": ingredient,
                "system_quantity": system_quantity,
                "actual_quantity": actual_quantity,
                "difference": difference
            })

        # Tạo phiếu kiểm kho
        slip_code = generate_slip_code("KK")

        slip = StocktakeSlip(
            slip_code=slip_code,
            checked_by=checked_by,
            reason=reason,
            note=note or None
        )

        db.session.add(slip)
        db.session.flush()

        # Lưu chi tiết và điều chỉnh tồn kho
        for item in validated_items:
            ingredient = item["ingredient"]
            difference = item["difference"]

            detail = StocktakeSlipDetail(
                stocktake_slip_id=slip.id,
                ingredient_id=ingredient.id,
                system_quantity=item["system_quantity"],
                actual_quantity=item["actual_quantity"],
                difference=difference
            )

            db.session.add(detail)

            # Chỉ cập nhật kho và ghi biến động khi có chênh lệch
            if abs(difference) > 1e-9:
                ingredient.quantity = item["actual_quantity"]

                movement = StockMovement(
                    ingredient_id=ingredient.id,
                    movement_type="IN" if difference > 0 else "OUT",
                    quantity=abs(difference),
                    note=(
                        f"Điều chỉnh kiểm kho theo phiếu {slip_code}. "
                        f"Lý do: {reason}"
                    )
                )

                db.session.add(movement)

        db.session.commit()

        flash(
            f"Tạo phiếu kiểm kho {slip_code} thành công.",
            "success"
        )

    except ValueError as error:
        db.session.rollback()
        flash(str(error), "danger")

    except Exception:
        db.session.rollback()
        flash(
            "Tạo phiếu kiểm kho thất bại. Dữ liệu kho đã được hoàn tác.",
            "danger"
        )

    return redirect(url_for("inventory.index"))

@inventory_bp.route("/print/<string:slip_type>/<int:slip_id>")
@admin_required
def print_slip(slip_type, slip_id):
    if slip_type == "import":
        slip = db.session.get(ImportSlip, slip_id)
    elif slip_type == "export":
        slip = db.session.get(ExportSlip, slip_id)
    elif slip_type == "stocktake":
        slip = db.session.get(StocktakeSlip, slip_id)
    else:
        abort(404)

    if slip is None:
        abort(404)

    return render_template(
        "inventory_slip_print.html",
        slip=slip,
        slip_type=slip_type
    )
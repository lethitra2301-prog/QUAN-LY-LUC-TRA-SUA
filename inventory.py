
import math
from datetime import datetime, date, timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from uuid import uuid4

from flask import (
    Blueprint, render_template, request,
    redirect, url_for, flash, abort
)
from sqlalchemy.exc import SQLAlchemyError

from extensions import db
from models import (
    Ingredient,
    IngredientPriceHistory,
    ImportSlip,
    ImportSlipDetail,
    IngredientBatch,
    OrderIngredientMovement,
    Product,
    ProductIngredient,
    StockMovement,
    Supplier,
)
from utils import admin_required


inventory_bp = Blueprint(
    "inventory",
    __name__,
    url_prefix="/inventory"
)

CENT = Decimal("0.01")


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

    movements = StockMovement.query.order_by(
        StockMovement.created_at.desc()
    ).limit(50).all()
    order_movements = OrderIngredientMovement.query.order_by(
        OrderIngredientMovement.created_at.desc()
    ).limit(50).all()

    total_ingredients = len(all_ingredients)

    low_stock_count = sum(
        1 for item in all_ingredients
        if item.quantity <= item.min_quantity
    )

    out_of_stock_count = sum(
        1 for item in all_ingredients
        if item.quantity <= 0
    )

    # Thống kê lô hàng và hạn sử dụng.
    today = date.today()
    warning_date = today + timedelta(days=7)

    batches = (
        IngredientBatch.query
        .filter(IngredientBatch.remaining_quantity > 0)
        .order_by(IngredientBatch.expiry_date.asc())
        .all()
    )

    expired_batches = [
        batch for batch in batches
        if batch.expiry_date < today
    ]

    expiring_batches = [
        batch for batch in batches
        if today <= batch.expiry_date <= warning_date
    ]

    return render_template(
        "inventory.html",
        ingredients=ingredients,
        all_ingredients=all_ingredients,
        suppliers=Supplier.query.filter_by(active=True).order_by(
            Supplier.name.asc()
        ).all(),
        products=Product.query.order_by(Product.name.asc()).all(),
        recipes=ProductIngredient.query.join(Product).join(Ingredient).order_by(
            Product.name.asc(),
            Ingredient.name.asc()
        ).all(),
        search=search,
        movements=movements,
        order_movements=order_movements,
        total_ingredients=total_ingredients,
        low_stock_count=low_stock_count,
        out_of_stock_count=out_of_stock_count,
        batches=batches,
        expired_batches=expired_batches,
        expiring_batches=expiring_batches,
        today=today,
        warning_date=warning_date
    )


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

    ingredient = Ingredient(
        name=name,
        unit=unit,
        quantity=quantity,
        min_quantity=minimum
    )

    try:
        db.session.add(ingredient)
        db.session.flush()

        if quantity > 0:
            movement = StockMovement(
                ingredient_id=ingredient.id,
                movement_type="IN",
                quantity=quantity,
                note="Số lượng tồn kho ban đầu"
            )
            db.session.add(movement)

        db.session.commit()
        flash("Thêm nguyên liệu thành công.", "success")

    except Exception:
        db.session.rollback()
        flash(
            "Không thể thêm nguyên liệu. Vui lòng thử lại.",
            "danger"
        )

    return redirect(url_for("inventory.index"))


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



@inventory_bp.route(
    "/ingredient/<int:ingredient_id>/delete",
    methods=["POST"]
)
@admin_required
def delete_ingredient(ingredient_id):
    ingredient = db.session.get(Ingredient, ingredient_id)

    if ingredient is None:
        abort(404)

    # Kiểm tra lịch sử xuất nhập kho.
    has_movement = StockMovement.query.filter_by(
        ingredient_id=ingredient.id
    ).first()

    # Kiểm tra lịch sử nguyên liệu đã sử dụng trong đơn hàng.
    has_order_history = OrderIngredientMovement.query.filter_by(
        ingredient_id=ingredient.id
    ).first()

    # Kiểm tra nguyên liệu có nằm trong định mức sản phẩm.
    has_recipe = ProductIngredient.query.filter_by(
        ingredient_id=ingredient.id
    ).first()

    # Kiểm tra chi tiết phiếu nhập.
    has_import_detail = ImportSlipDetail.query.filter_by(
        ingredient_id=ingredient.id
    ).first()

    # Kiểm tra lịch sử giá nhập.
    has_price_history = IngredientPriceHistory.query.filter_by(
        ingredient_id=ingredient.id
    ).first()

    # Kiểm tra lịch sử lô nguyên liệu.
    has_batch = IngredientBatch.query.filter_by(
        ingredient_id=ingredient.id
    ).first()

    # Không cho xóa nếu nguyên liệu đã phát sinh dữ liệu liên quan.
    if any((
        has_movement,
        has_order_history,
        has_recipe,
        has_import_detail,
        has_price_history,
        has_batch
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
        return redirect(url_for("inventory.index"))

    quantity = get_positive_number(
        request.form.get("quantity", "")
    )

    if quantity is None:
        flash(
            "Định mức phải là số hợp lệ lớn hơn 0.",
            "danger"
        )
        return redirect(url_for("inventory.index"))

    if not db.session.get(Product, product_id):
        flash("Sản phẩm không tồn tại.", "danger")
        return redirect(url_for("inventory.index"))

    if not db.session.get(Ingredient, ingredient_id):
        flash("Nguyên liệu không tồn tại.", "danger")
        return redirect(url_for("inventory.index"))

    existing_recipe = ProductIngredient.query.filter_by(
        product_id=product_id,
        ingredient_id=ingredient_id
    ).first()

    if existing_recipe:
        flash(
            "Nguyên liệu đã có trong định mức sản phẩm này.",
            "danger"
        )
        return redirect(url_for("inventory.index"))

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

    return redirect(url_for("inventory.index"))

@inventory_bp.route("/recipe/<int:recipe_id>/edit", methods=["POST"])
@admin_required
def edit_recipe(recipe_id):
    recipe = db.session.get(ProductIngredient, recipe_id)
    if recipe is None:
        abort(404)

    quantity = get_positive_number(request.form.get("quantity", ""))
    if quantity is None:
        flash("Định mức phải là số hợp lệ lớn hơn 0.", "danger")
        return redirect(url_for("inventory.index"))

    recipe.quantity = quantity
    try:
        db.session.commit()
        flash("Đã cập nhật định mức sản phẩm.", "success")
    except SQLAlchemyError:
        db.session.rollback()
        flash("Không thể cập nhật định mức. Vui lòng thử lại.", "danger")
    return redirect(url_for("inventory.index"))


@inventory_bp.route("/recipe/<int:recipe_id>/delete", methods=["POST"])
@admin_required
def delete_recipe(recipe_id):
    recipe = db.session.get(ProductIngredient, recipe_id)
    if recipe is None:
        abort(404)

    db.session.delete(recipe)
    try:
        db.session.commit()
        flash("Đã xóa nguyên liệu khỏi định mức sản phẩm.", "success")
    except SQLAlchemyError:
        db.session.rollback()
        flash("Không thể xóa định mức. Vui lòng thử lại.", "danger")
    return redirect(url_for("inventory.index"))


@inventory_bp.route("/movement", methods=["POST"])
@admin_required
def movement():
    try:
        ingredient_id = int(
            request.form.get("ingredient_id", "")
        )
    except (ValueError, TypeError):
        flash("Vui lòng chọn nguyên liệu hợp lệ.", "danger")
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

    elif movement_type not in ("IN", "OUT"):
        flash("Loại giao dịch không hợp lệ.", "danger")

    elif movement_type == "OUT" and ingredient.quantity < quantity:
        flash(
            f"Tồn kho hiện tại là {ingredient.quantity:g} "
            f"{ingredient.unit}, không đủ để xuất số lượng yêu cầu.",
            "danger"
        )

    elif len(note) > 255:
        flash("Ghi chú không được vượt quá 255 ký tự.", "danger")

    else:
        try:
            if movement_type == "IN":
                ingredient.quantity += quantity

            else:
                # Lấy các lô còn hạn, ưu tiên lô hết hạn gần nhất.
                available_batches = (
                    IngredientBatch.query
                    .filter(
                        IngredientBatch.ingredient_id == ingredient.id,
                        IngredientBatch.remaining_quantity > 0,
                        IngredientBatch.expiry_date >= date.today()
                    )
                    .order_by(
                        IngredientBatch.expiry_date.asc(),
                        IngredientBatch.received_at.asc()
                    )
                    .all()
                )

                all_batches = IngredientBatch.query.filter_by(
                    ingredient_id=ingredient.id
                ).all()

                all_batch_quantity = sum(
                    batch.remaining_quantity
                    for batch in all_batches
                )

                # Hàng tồn cũ chưa được quản lý theo lô.
                legacy_quantity = max(
                    ingredient.quantity - all_batch_quantity,
                    0
                )

                batch_available = sum(
                    batch.remaining_quantity
                    for batch in available_batches
                )

                usable_quantity = batch_available + legacy_quantity

                if usable_quantity < quantity:
                    flash(
                        "Không đủ nguyên liệu còn hạn sử dụng để xuất kho. "
                        "Vui lòng kiểm tra các lô đã hết hạn.",
                        "danger"
                    )
                    return redirect(url_for("inventory.index"))

                remaining_to_issue = quantity
                used_batches = []

                for batch in available_batches:
                    if remaining_to_issue <= 0:
                        break

                    used = min(
                        batch.remaining_quantity,
                        remaining_to_issue
                    )

                    batch.remaining_quantity -= used
                    remaining_to_issue -= used

                    used_batches.append(
                        f"{batch.batch_code}: {used:g}"
                    )

                if remaining_to_issue > legacy_quantity:
                    raise ValueError(
                        "Số lượng xuất vượt tồn kho khả dụng."
                    )

                ingredient.quantity -= quantity

                if used_batches:
                    note = (
                        f"{note} | Lô xuất: {', '.join(used_batches)}"
                    ).strip(" |")

            transaction = StockMovement(
                ingredient_id=ingredient.id,
                movement_type=movement_type,
                quantity=quantity,
                note=note or (
                    "Nhập kho" if movement_type == "IN"
                    else "Xuất kho"
                )
            )

            db.session.add(transaction)
            db.session.commit()

            message = (
                "Nhập kho thành công."
                if movement_type == "IN"
                else "Xuất kho thành công."
            )

            flash(message, "success")

        except Exception:
            db.session.rollback()
            flash(
                "Giao dịch thất bại. Vui lòng thử lại.",
                "danger"
            )

    return redirect(url_for("inventory.index"))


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
        flash("Thông tin nhà cung cấp vượt quá độ dài cho phép.", "danger")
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
        flash("Không thể thêm nhà cung cấp. Vui lòng thử lại.", "danger")

    return redirect(url_for("inventory.index"))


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
        flash("Phiếu nhập phải có ít nhất một nguyên liệu.", "danger")
        return redirect(url_for("inventory.index"))

    if not (
        len(ingredient_ids)
        == len(quantities)
        == len(unit_prices)
        == len(expiry_dates)
    ):
        flash("Dữ liệu các dòng nhập không hợp lệ.", "danger")
        return redirect(url_for("inventory.index"))

    if len(set(ingredient_ids)) != len(ingredient_ids):
        flash(
            "Mỗi nguyên liệu chỉ được xuất hiện một lần trong một phiếu nhập.",
            "danger"
        )
        return redirect(url_for("inventory.index"))

    validated_items = []
    total_amount = Decimal("0.00")

    # Kiểm tra toàn bộ dữ liệu trước khi cập nhật database.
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
            flash("Có nguyên liệu không còn tồn tại.", "danger")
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
        # Tạo mã phiếu nhập tự động.
        slip_code = (
            f"PN-{datetime.now().strftime('%Y%m%d-%H%M%S')}-"
            f"{uuid4().hex[:6].upper()}"
        )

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

            # Cập nhật số lượng tồn kho.
            ingredient.quantity += quantity

            # Tạo chi tiết phiếu nhập.
            detail = ImportSlipDetail(
                import_slip_id=slip.id,
                ingredient_id=ingredient.id,
                quantity=quantity,
                unit_price=unit_price,
                line_total=line_total
            )

            db.session.add(detail)
            db.session.flush()

            # Tạo lô nguyên liệu.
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

            # Lưu lịch sử giá nhập.
            price_history = IngredientPriceHistory(
                ingredient_id=ingredient.id,
                import_slip_id=slip.id,
                unit_price=unit_price
            )

            # Ghi nhận giao dịch nhập kho.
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

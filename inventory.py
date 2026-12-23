
import math
from datetime import datetime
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
    OrderIngredientMovement,
    Product,
    ProductIngredient,
    StockMovement,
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
    """Chuyển đơn giá thành Decimal không âm, tối đa 2 chữ số thập phân."""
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

    return render_template(
        "inventory.html",
        ingredients=ingredients,
        all_ingredients=all_ingredients,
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
        out_of_stock_count=out_of_stock_count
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

    has_movement = StockMovement.query.filter_by(
        ingredient_id=ingredient.id
    ).first()
    has_order_history = OrderIngredientMovement.query.filter_by(
        ingredient_id=ingredient.id
    ).first()
    has_recipe = ProductIngredient.query.filter_by(
        ingredient_id=ingredient.id
    ).first()

    if (
        has_movement
        or has_order_history
        or has_recipe
        or has_import_detail
        or has_price_history
    ):
        flash(
            "Nguyên liệu đang được dùng trong định mức hoặc lịch sử kho nên không thể xóa.",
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
        flash("Vui lòng chọn sản phẩm và nguyên liệu hợp lệ.", "danger")
        return redirect(url_for("inventory.index"))

    quantity = get_positive_number(request.form.get("quantity", ""))
    if quantity is None:
        flash("Định mức phải là số hợp lệ lớn hơn 0.", "danger")
        return redirect(url_for("inventory.index"))
    if not db.session.get(Product, product_id):
        flash("Sản phẩm không tồn tại.", "danger")
        return redirect(url_for("inventory.index"))
    if not db.session.get(Ingredient, ingredient_id):
        flash("Nguyên liệu không tồn tại.", "danger")
        return redirect(url_for("inventory.index"))
    if ProductIngredient.query.filter_by(
        product_id=product_id,
        ingredient_id=ingredient_id
    ).first():
        flash("Nguyên liệu đã có trong định mức sản phẩm này.", "danger")
        return redirect(url_for("inventory.index"))

    db.session.add(ProductIngredient(
        product_id=product_id,
        ingredient_id=ingredient_id,
        quantity=quantity,
    ))
    try:
        db.session.commit()
        flash("Đã thêm nguyên liệu vào định mức sản phẩm.", "success")
    except SQLAlchemyError:
        db.session.rollback()
        flash("Không thể lưu định mức. Vui lòng thử lại.", "danger")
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
                ingredient.quantity -= quantity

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


@inventory_bp.route("/import-slip", methods=["POST"])
@admin_required
def create_import_slip():
    """Tạo phiếu nhập kho gồm nhiều nguyên liệu."""

    ingredient_ids = request.form.getlist("ingredient_id")
    quantities = request.form.getlist("quantity")
    unit_prices = request.form.getlist("unit_price")
    note = request.form.get("note", "").strip()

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
    for raw_id, raw_quantity, raw_price in zip(
        ingredient_ids,
        quantities,
        unit_prices,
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

        line_total = (
            Decimal(str(quantity)) * unit_price
        ).quantize(CENT, rounding=ROUND_HALF_UP)

        total_amount += line_total

        validated_items.append({
            "ingredient": ingredient,
            "quantity": quantity,
            "unit_price": unit_price,
            "line_total": line_total
        })

    total_amount = total_amount.quantize(
        CENT,
        rounding=ROUND_HALF_UP
    )

    try:
        # Mã phiếu tự sinh, tránh trùng mã khi tạo liên tiếp.
        slip_code = (
            f"PN-{datetime.now().strftime('%Y%m%d-%H%M%S')}-"
            f"{uuid4().hex[:6].upper()}"
        )

        slip = ImportSlip(
            slip_code=slip_code,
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

            # Cập nhật tồn kho.
            ingredient.quantity += quantity

            # Lưu chi tiết phiếu nhập.
            detail = ImportSlipDetail(
                import_slip_id=slip.id,
                ingredient_id=ingredient.id,
                quantity=quantity,
                unit_price=unit_price,
                line_total=line_total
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
                detail,
                price_history,
                stock_movement
            ])

        # Chỉ commit khi tất cả dữ liệu đã được thêm thành công.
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

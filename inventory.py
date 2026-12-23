import math

from flask import (
    Blueprint, render_template, request,
    redirect, url_for, flash, abort
)

from extensions import db
from models import Ingredient, StockMovement
from utils import login_required, admin_required


inventory_bp = Blueprint(
    "inventory",
    __name__,
    url_prefix="/inventory"
)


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
        search=search,
        movements=movements,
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

    has_history = StockMovement.query.filter_by(
        ingredient_id=ingredient.id
    ).first()

    if has_history:
        flash(
            "Nguyên liệu đã có lịch sử nhập xuất nên không thể xóa.",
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
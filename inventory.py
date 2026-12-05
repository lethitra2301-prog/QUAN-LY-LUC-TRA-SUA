
from datetime import datetime

from flask import (
    Blueprint, render_template, request,
    redirect, url_for, flash
)

from extensions import db
from models import Ingredient, StockMovement
from utils import login_required

inventory_bp = Blueprint(
    "inventory",
    __name__,
    url_prefix="/inventory"
)


def get_positive_number(value):
    """Chuyển dữ liệu thành số thực dương."""
    try:
        number = float(value)
        if number <= 0:
            return None
        return number
    except (ValueError, TypeError):
        return None


@inventory_bp.route("/")
@login_required
def index():
    ingredients = Ingredient.query.order_by(
        Ingredient.name.asc()
    ).all()

    movements = StockMovement.query.order_by(
        StockMovement.created_at.desc()
    ).limit(50).all()

    total_ingredients = len(ingredients)
    low_stock_count = sum(
        1 for item in ingredients
        if item.quantity <= item.min_quantity
    )
    out_of_stock_count = sum(
        1 for item in ingredients
        if item.quantity <= 0
    )

    return render_template(
        "inventory.html",
        ingredients=ingredients,
        movements=movements,
        total_ingredients=total_ingredients,
        low_stock_count=low_stock_count,
        out_of_stock_count=out_of_stock_count
    )


@inventory_bp.route("/ingredient", methods=["POST"])
@login_required
def add_ingredient():
    name = request.form.get("name", "").strip()
    unit = request.form.get("unit", "").strip()
    quantity_text = request.form.get("quantity", "0")
    minimum_text = request.form.get("min_quantity", "0")

    try:
        quantity = float(quantity_text)
        minimum = float(minimum_text)
    except (ValueError, TypeError):
        flash("Số lượng nguyên liệu không hợp lệ.", "danger")
        return redirect(url_for("inventory.index"))

    if not name or not unit:
        flash("Vui lòng nhập đầy đủ tên và đơn vị nguyên liệu.", "danger")
        return redirect(url_for("inventory.index"))

    if quantity < 0 or minimum < 0:
        flash("Số lượng không được nhỏ hơn 0.", "danger")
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
        flash("Không thể thêm nguyên liệu. Vui lòng thử lại.", "danger")

    return redirect(url_for("inventory.index"))


@inventory_bp.route("/ingredient/<int:ingredient_id>/edit", methods=["POST"])
@login_required
def edit_ingredient(ingredient_id):
    ingredient = Ingredient.query.get_or_404(ingredient_id)

    name = request.form.get("name", "").strip()
    unit = request.form.get("unit", "").strip()

    try:
        minimum = float(request.form.get("min_quantity", "0"))
    except (ValueError, TypeError):
        minimum = -1

    if not name or not unit or minimum < 0:
        flash("Thông tin nguyên liệu không hợp lệ.", "danger")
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


@inventory_bp.route("/ingredient/<int:ingredient_id>/delete", methods=["POST"])
@login_required
def delete_ingredient(ingredient_id):
    ingredient = Ingredient.query.get_or_404(ingredient_id)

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
@login_required
def movement():
    try:
        ingredient_id = int(request.form.get("ingredient_id", ""))
    except (ValueError, TypeError):
        flash("Vui lòng chọn nguyên liệu hợp lệ.", "danger")
        return redirect(url_for("inventory.index"))

    ingredient = Ingredient.query.get_or_404(ingredient_id)

    quantity = get_positive_number(
        request.form.get("quantity", "")
    )

    movement_type = request.form.get("movement_type", "")
    note = request.form.get("note", "").strip()

    if quantity is None:
        flash("Số lượng giao dịch phải lớn hơn 0.", "danger")

    elif movement_type not in ("IN", "OUT"):
        flash("Loại giao dịch không hợp lệ.", "danger")

    elif movement_type == "OUT" and ingredient.quantity < quantity:
        flash(
            f"Tồn kho {ingredient.quantity:g} {ingredient.unit}, "
            "không đủ để xuất số lượng yêu cầu.",
            "danger"
        )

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
            flash("Giao dịch thất bại. Vui lòng thử lại.", "danger")

    return redirect(url_for("inventory.index"))

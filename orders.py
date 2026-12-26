
import csv
import io
import math
import re
from datetime import datetime, timedelta, date
from decimal import Decimal, ROUND_HALF_UP

from flask import (
    Blueprint, render_template, request,
    redirect, url_for, flash, Response, session
)
from sqlalchemy import func, or_
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import joinedload, selectinload

from extensions import db
from loyalty import (
    replace_order_redemption,
    reserve_order_redemption,
    restore_order_redemption,
    validate_redemption,
)
from models import (
    Coupon, Customer, Employee, Ingredient, InvoiceTransaction,
    ImportSlip, ImportSlipDetail, IngredientBatch,
    Order, OrderDetails, OrderIngredientMovement, OrderItem,
    Product, ProductIngredient, SalesAuditLog, utc_now,
)
from sales_audit import record_sales_event
from utils import admin_required, login_required


orders_bp = Blueprint("orders", __name__, url_prefix="/orders")

ORDER_STATUSES = [
    "Chờ xác nhận",
    "Đã xác nhận",
    "Đang xử lý",
    "Đang giao hàng",
    "Hoàn thành",
    "Đã hủy",
]

LEGACY_STATUSES = [
    "Chờ xử lý",
    "Đang chuẩn bị",
]

ALLOWED_STATUSES = ORDER_STATUSES + LEGACY_STATUSES
EDITABLE_STATUSES = {"Chờ xác nhận", "Chờ xử lý"}
PAYMENT_METHODS = {"cash", "card", "transfer"}
STOCK_CONSUMING_STATUSES = {
    "Đang xử lý",
    "Đang chuẩn bị",
    "Đang giao hàng",
    "Hoàn thành",
}


# HÀM LỌC ĐƠN HÀNG DÙNG CHUNG
def filter_orders():
    query = Order.query

    keyword = request.args.get("keyword", "").strip()
    status = request.args.get("status", "").strip()
    from_date = request.args.get("from_date", "").strip()
    to_date = request.args.get("to_date", "").strip()
    sort = request.args.get("sort", "date_desc").strip()

    if keyword:
        search_keyword = keyword.lstrip("#").strip()
        conditions = [
            Customer.name.ilike(f"%{search_keyword}%"),
            Customer.phone.ilike(f"%{search_keyword}%"),
            OrderDetails.guest_name.ilike(f"%{search_keyword}%"),
            OrderDetails.guest_phone.ilike(f"%{search_keyword}%"),
        ]
        if search_keyword.isdigit():
            conditions.append(Order.id == int(search_keyword))
        query = query.outerjoin(
            Customer,
            Order.customer_id == Customer.id
        ).outerjoin(
            OrderDetails,
            OrderDetails.order_id == Order.id
        ).filter(or_(*conditions))

    if status:
        if status in ALLOWED_STATUSES:
            query = query.filter(Order.status == status)
        else:
            flash("Trạng thái lọc không hợp lệ!", "danger")
            status = ""

    if from_date:
        try:
            start_date = datetime.strptime(from_date, "%Y-%m-%d")
            query = query.filter(Order.created_at >= start_date)
        except ValueError:
            flash("Ngày bắt đầu không hợp lệ!", "danger")
            from_date = ""

    if to_date:
        try:
            end_date = (
                datetime.strptime(to_date, "%Y-%m-%d")
                + timedelta(days=1)
            )
            query = query.filter(Order.created_at < end_date)
        except ValueError:
            flash("Ngày kết thúc không hợp lệ!", "danger")
            to_date = ""

    if from_date and to_date and from_date > to_date:
        flash(
            "Ngày bắt đầu không được sau ngày kết thúc!",
            "danger"
        )
        from_date = ""
        to_date = ""

        # Tạo lại truy vấn khi khoảng ngày không hợp lệ
        query = Order.query

        if keyword:
            search_keyword = keyword.lstrip("#").strip()

            if search_keyword.isdigit():
                query = query.outerjoin(
                    Customer,
                    Order.customer_id == Customer.id
                ).outerjoin(
                    OrderDetails,
                    OrderDetails.order_id == Order.id
                ).filter(or_(
                    Order.id == int(search_keyword),
                    Customer.name.ilike(f"%{search_keyword}%"),
                    Customer.phone.ilike(f"%{search_keyword}%"),
                    OrderDetails.guest_name.ilike(
                        f"%{search_keyword}%"
                    ),
                    OrderDetails.guest_phone.ilike(
                        f"%{search_keyword}%"
                    ),
                ))
            else:
                query = query.outerjoin(
                    Customer,
                    Order.customer_id == Customer.id
                ).outerjoin(
                    OrderDetails,
                    OrderDetails.order_id == Order.id
                ).filter(
                    or_(
                        Customer.name.ilike(f"%{search_keyword}%"),
                        Customer.phone.ilike(f"%{search_keyword}%"),
                        OrderDetails.guest_name.ilike(
                            f"%{search_keyword}%"
                        ),
                        OrderDetails.guest_phone.ilike(
                            f"%{search_keyword}%"
                        ),
                    )
                )

        if status in ALLOWED_STATUSES:
            query = query.filter(Order.status == status)

    sort_options = {
        "date_desc": Order.created_at.desc(),
        "date_asc": Order.created_at.asc(),
        "total_desc": Order.total.desc(),
        "total_asc": Order.total.asc(),
    }
    if sort not in sort_options:
        flash("Kiểu sắp xếp không hợp lệ.", "danger")
        sort = "date_desc"

    return query, keyword, status, from_date, to_date, sort, sort_options[sort]


def _coupon_discount(code, subtotal, exclude_order_id=None):
    normalized_code = (code or "").strip().upper()
    if not normalized_code:
        return None, 0, None

    coupon = Coupon.query.filter(
        func.upper(Coupon.code) == normalized_code
    ).with_for_update().first()
    if not coupon or not coupon.active:
        return None, 0, "Mã giảm giá không tồn tại hoặc đã bị tắt."

    today = date.today()
    if coupon.starts_on and today < coupon.starts_on:
        return None, 0, "Mã giảm giá chưa đến thời gian sử dụng."
    if coupon.expires_on and today > coupon.expires_on:
        return None, 0, "Mã giảm giá đã hết hạn."
    if subtotal < coupon.min_order_total:
        return None, 0, (
            f"Đơn hàng phải đạt tối thiểu "
            f"{coupon.min_order_total:,.0f} đ để dùng mã này."
        )

    usage_query = db.session.query(func.count(OrderDetails.id)).filter(
        OrderDetails.coupon_id == coupon.id
    )
    if exclude_order_id:
        usage_query = usage_query.filter(
            OrderDetails.order_id != exclude_order_id
        )
    if (
        coupon.usage_limit is not None
        and usage_query.scalar() >= coupon.usage_limit
    ):
        return None, 0, "Mã giảm giá đã hết lượt sử dụng."

    if coupon.discount_type == "percent":
        discount = subtotal * coupon.discount_value // 100
    else:
        discount = coupon.discount_value

    return coupon, min(subtotal, discount), None


def _selected_order_items(existing_product_ids=None):
    product_ids = request.form.getlist("product_id")
    if not product_ids:
        raise ValueError("Vui lòng chọn ít nhất một sản phẩm.")
    if len(product_ids) != len(set(product_ids)):
        raise ValueError("Không được chọn trùng sản phẩm.")

    selected_items = []
    subtotal = 0
    existing_product_ids = existing_product_ids or set()

    for raw_product_id in product_ids:
        try:
            product_id = int(raw_product_id)
            quantity = int(
                request.form.get(f"quantity_{product_id}", "0")
            )
        except (TypeError, ValueError):
            raise ValueError("Sản phẩm hoặc số lượng không hợp lệ.")

        product = db.session.get(Product, product_id)
        if not product or (
            not product.active and product_id not in existing_product_ids
        ):
            raise ValueError(
                "Sản phẩm không tồn tại hoặc đã ngừng kinh doanh."
            )
        if quantity <= 0:
            raise ValueError("Số lượng sản phẩm phải lớn hơn 0.")

        subtotal += product.price * quantity
        customization = request.form.get(
            f"customization_{product_id}", ""
        ).strip()
        if len(customization) > 255:
            raise ValueError(
                f"Tùy chỉnh của {product.name} tối đa 255 ký tự."
            )
        selected_items.append({
            "product": product,
            "quantity": quantity,
            "unit_price": product.price,
            "customization": customization,
        })

    return selected_items, subtotal


def _order_form_references():
    try:
        customer_id = request.form.get("customer_id") or None
        employee_id = request.form.get("employee_id") or None
        customer_id = int(customer_id) if customer_id else None
        employee_id = int(employee_id) if employee_id else None
    except (TypeError, ValueError):
        raise ValueError("Khách hàng hoặc nhân viên không hợp lệ.")

    if customer_id and not db.session.get(Customer, customer_id):
        raise ValueError("Khách hàng không tồn tại.")
    if employee_id and not db.session.get(Employee, employee_id):
        raise ValueError("Nhân viên không tồn tại.")

    guest_name = request.form.get("guest_name", "").strip()
    guest_phone = request.form.get("guest_phone", "").strip()
    if customer_id:
        guest_name = ""
        guest_phone = ""
    elif not guest_name or not guest_phone:
        raise ValueError(
            "Vui lòng nhập tên và số điện thoại cho khách lẻ."
        )
    if len(guest_name) > 120 or len(guest_phone) > 20:
        raise ValueError(
            "Tên khách lẻ tối đa 120 ký tự, số điện thoại tối đa 20 ký tự."
        )

    payment_method = request.form.get("payment_method", "cash").strip()
    if payment_method not in PAYMENT_METHODS:
        raise ValueError("Phương thức thanh toán không hợp lệ.")

    delivery_address = request.form.get("delivery_address", "").strip()
    if len(delivery_address) > 255:
        raise ValueError("Địa chỉ giao hàng tối đa 255 ký tự.")

    return (
        customer_id,
        employee_id,
        payment_method,
        delivery_address,
        guest_name,
        guest_phone,
    )


def _order_audit_snapshot(order):
    return {
        "customer_id": order.customer_id,
        "employee_id": order.employee_id,
        "status": order.status,
        "subtotal": order.subtotal,
        "discount_amount": order.discount_amount,
        "loyalty_points_redeemed": (
            order.details.loyalty_points_redeemed
            if order.details else 0
        ),
        "total": order.total,
        "delivery_address": order.delivery_address,
        "payment_method": order.payment_method,
        "guest_name": order.details.guest_name if order.details else None,
        "guest_phone": order.details.guest_phone if order.details else None,
        "coupon_code": order.details.coupon_code if order.details else None,
        "items": [
            {
                "product_id": item.product_id,
                "quantity": item.quantity,
                "unit_price": item.unit_price,
                "customization": item.customization,
            }
            for item in order.items
        ],
    }


def _get_order_ingredient_balances(order):
    movements = OrderIngredientMovement.query.filter_by(
        order_id=order.id
    ).order_by(
        OrderIngredientMovement.ingredient_id,
        OrderIngredientMovement.ingredient_batch_id,
    ).with_for_update().all()
    balances = {}
    for movement in movements:
        direction = 1 if movement.movement_type == "OUT" else -1
        key = (movement.ingredient_id, movement.ingredient_batch_id)
        balance = balances.setdefault(key, {
            "quantity": 0,
            "cost_amount": Decimal("0"),
            "has_unknown_cost": False,
        })
        balance["quantity"] += direction * movement.quantity
        if movement.cost_amount is None:
            if movement.movement_type == "OUT":
                balance["has_unknown_cost"] = True
        else:
            balance["cost_amount"] += (
                Decimal(movement.cost_amount) * direction
            )
    return balances


def _latest_ingredient_unit_cost(ingredient_id):
    price = (
        db.session.query(ImportSlipDetail.unit_price)
        .join(ImportSlip, ImportSlip.id == ImportSlipDetail.import_slip_id)
        .filter(
            ImportSlipDetail.ingredient_id == ingredient_id,
            ImportSlip.created_at <= utc_now(),
        )
        .order_by(
            ImportSlip.created_at.desc(),
            ImportSlipDetail.id.desc(),
        )
        .first()
    )
    return Decimal(price[0]) if price and price[0] is not None else None


def _ingredient_cost_amount(unit_cost, quantity):
    if unit_cost is None:
        return None
    return (
        Decimal(str(unit_cost)) * Decimal(str(quantity))
    ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _deduct_order_ingredients(order):
    if not order.items:
        raise ValueError("Đơn hàng chưa có sản phẩm để xuất nguyên liệu.")
    if any(
        not math.isclose(
            balance["quantity"],
            0,
            abs_tol=1e-9,
        )
        for balance in _get_order_ingredient_balances(order).values()
    ):
        raise ValueError(
            "Kho đã ghi nhận biến động cho đơn này; cần kiểm tra lịch sử trước khi xử lý lại."
        )

    product_ids = {item.product_id for item in order.items}
    recipes = ProductIngredient.query.filter(
        ProductIngredient.product_id.in_(product_ids)
    ).order_by(ProductIngredient.ingredient_id).with_for_update().all()
    recipes_by_product = {}
    for recipe in recipes:
        recipes_by_product.setdefault(recipe.product_id, []).append(recipe)

    requirements = {}
    for item in order.items:
        product_recipes = recipes_by_product.get(item.product_id, [])
        if not product_recipes:
            raise ValueError(
                f"Sản phẩm “{item.product.name}” chưa được cấu hình định mức nguyên liệu."
            )
        for recipe in product_recipes:
            if not math.isfinite(recipe.quantity) or recipe.quantity <= 0:
                raise ValueError(
                    f"Định mức của nguyên liệu “{recipe.ingredient.name}” "
                    "không hợp lệ; vui lòng kiểm tra lại."
                )
            requirements[recipe.ingredient_id] = (
                requirements.get(recipe.ingredient_id, 0)
                + recipe.quantity * item.quantity
            )

    ingredients = {
        ingredient.id: ingredient
        for ingredient in Ingredient.query.filter(
            Ingredient.id.in_(requirements)
        ).order_by(Ingredient.id).with_for_update().all()
    }
    from inventory import deduct_stock_by_fefo, get_export_stock

    stock_info_by_ingredient = {}
    for ingredient_id, quantity in requirements.items():
        ingredient = ingredients.get(ingredient_id)
        if ingredient is None:
            raise ValueError("Không tìm thấy nguyên liệu trong kho.")
        stock_info = get_export_stock(ingredient)
        if stock_info["available_quantity"] + 1e-9 < quantity:
            raise ValueError(
                f"Không đủ {ingredient.name}: cần {quantity:g} {ingredient.unit}, "
                f"hiện còn {stock_info['available_quantity']:g} "
                f"{ingredient.unit} khả dụng."
            )
        stock_info_by_ingredient[ingredient_id] = stock_info

    for ingredient_id, quantity in requirements.items():
        ingredient = ingredients[ingredient_id]
        consumed_stock = deduct_stock_by_fefo(
            ingredient,
            quantity,
            stock_info_by_ingredient[ingredient_id],
        )
        legacy_unit_cost = _latest_ingredient_unit_cost(ingredient_id)

        for batch, batch_quantity in consumed_stock["batches"]:
            unit_cost = (
                batch.import_slip_detail.unit_price
                if batch.import_slip_detail else None
            )
            if unit_cost is None:
                unit_cost = legacy_unit_cost
            db.session.add(OrderIngredientMovement(
                order_id=order.id,
                ingredient_id=ingredient_id,
                ingredient_batch_id=batch.id,
                movement_type="OUT",
                quantity=batch_quantity,
                cost_amount=_ingredient_cost_amount(
                    unit_cost,
                    batch_quantity,
                ),
                note=(
                    f"Xuất kho cho đơn hàng #{order.id} "
                    f"(lô {batch.batch_code})"
                ),
            ))

        legacy_quantity = consumed_stock["legacy_quantity"]
        if legacy_quantity > 0:
            db.session.add(OrderIngredientMovement(
                order_id=order.id,
                ingredient_id=ingredient_id,
                movement_type="OUT",
                quantity=legacy_quantity,
                cost_amount=_ingredient_cost_amount(
                    legacy_unit_cost,
                    legacy_quantity,
                ),
                note=f"Xuất tồn cũ cho đơn hàng #{order.id}",
            ))


def _restore_order_ingredients(order):
    outstanding = _get_order_ingredient_balances(order)
    if not outstanding:
        return

    ingredients = {
        ingredient.id: ingredient
        for ingredient in Ingredient.query.filter(
            Ingredient.id.in_({
                ingredient_id
                for (ingredient_id, _), balance in outstanding.items()
                if balance["quantity"] > 0
            })
        ).order_by(Ingredient.id).with_for_update().all()
    }
    batch_ids = {
        batch_id
        for (_, batch_id), balance in outstanding.items()
        if batch_id is not None and balance["quantity"] > 0
    }
    batches = {
        batch.id: batch
        for batch in IngredientBatch.query.filter(
            IngredientBatch.id.in_(batch_ids)
        ).order_by(IngredientBatch.id).with_for_update().all()
    } if batch_ids else {}

    for (ingredient_id, batch_id), balance in outstanding.items():
        quantity = balance["quantity"]
        if quantity <= 0:
            continue
        ingredient = ingredients.get(ingredient_id)
        if ingredient is None:
            raise ValueError(
                "Không tìm thấy nguyên liệu đã xuất; không thể hoàn kho."
            )
        batch = batches.get(batch_id) if batch_id is not None else None
        if batch_id is not None and batch is None:
            raise ValueError(
                "Không tìm thấy lô nguyên liệu đã xuất; không thể hoàn kho."
            )
        ingredient.quantity += quantity
        if batch:
            batch.remaining_quantity += quantity
        cost_amount = (
            None
            if balance["has_unknown_cost"]
            else balance["cost_amount"].quantize(
                Decimal("0.01"),
                rounding=ROUND_HALF_UP,
            )
        )
        db.session.add(OrderIngredientMovement(
            order_id=order.id,
            ingredient_id=ingredient_id,
            ingredient_batch_id=batch_id,
            movement_type="IN",
            quantity=quantity,
            cost_amount=cost_amount,
            note=f"Hoàn kho do hủy đơn hàng #{order.id}",
        ))


def _parse_coupon_form():
    code = request.form.get("code", "").strip().upper()
    description = request.form.get("description", "").strip()
    discount_type = request.form.get("discount_type", "").strip()
    try:
        discount_value = int(request.form.get("discount_value", ""))
        min_order_total = int(request.form.get("min_order_total", "0"))
        usage_limit_raw = request.form.get("usage_limit", "").strip()
        usage_limit = int(usage_limit_raw) if usage_limit_raw else None
    except ValueError:
        raise ValueError("Giá trị giảm, đơn tối thiểu hoặc giới hạn lượt không hợp lệ.")

    if not re.fullmatch(r"[A-Z0-9_-]{3,30}", code):
        raise ValueError(
            "Mã giảm giá gồm 3-30 ký tự chữ, số, gạch ngang hoặc gạch dưới."
        )
    if discount_type not in {"fixed", "percent"}:
        raise ValueError("Loại giảm giá không hợp lệ.")
    if discount_value <= 0 or (
        discount_type == "percent" and discount_value > 100
    ):
        raise ValueError("Giá trị giảm giá không hợp lệ.")
    if min_order_total < 0:
        raise ValueError("Giá trị đơn tối thiểu không hợp lệ.")
    if usage_limit is not None and usage_limit <= 0:
        raise ValueError("Giới hạn lượt sử dụng phải lớn hơn 0.")

    starts_on_raw = request.form.get("starts_on", "").strip()
    expires_on_raw = request.form.get("expires_on", "").strip()
    try:
        starts_on = date.fromisoformat(starts_on_raw) if starts_on_raw else None
        expires_on = date.fromisoformat(expires_on_raw) if expires_on_raw else None
    except ValueError:
        raise ValueError("Ngày bắt đầu hoặc ngày hết hạn không hợp lệ.")
    if starts_on and expires_on and starts_on > expires_on:
        raise ValueError("Ngày bắt đầu không được sau ngày hết hạn.")
    if len(description) > 255:
        raise ValueError("Mô tả mã giảm giá tối đa 255 ký tự.")

    return {
        "code": code,
        "description": description or None,
        "discount_type": discount_type,
        "discount_value": discount_value,
        "min_order_total": min_order_total,
        "starts_on": starts_on,
        "expires_on": expires_on,
        "usage_limit": usage_limit,
        "active": request.form.get("active") == "on",
    }


@orders_bp.route("/coupons")
@admin_required
def coupons_index():
    coupons = Coupon.query.order_by(Coupon.code).all()
    usage_counts = dict(
        db.session.query(
            OrderDetails.coupon_id,
            func.count(OrderDetails.id)
        ).filter(
            OrderDetails.coupon_id.isnot(None)
        ).group_by(OrderDetails.coupon_id).all()
    )
    return render_template(
        "coupons/list.html",
        coupons=coupons,
        usage_counts=usage_counts,
    )


@orders_bp.route("/coupons/add", methods=["GET", "POST"])
@admin_required
def coupon_add():
    if request.method == "POST":
        try:
            values = _parse_coupon_form()
        except ValueError as error:
            flash(str(error), "danger")
            return redirect(url_for("orders.coupon_add"))

        if Coupon.query.filter(
            func.upper(Coupon.code) == values["code"]
        ).first():
            flash("Mã giảm giá đã tồn tại.", "danger")
            return redirect(url_for("orders.coupon_add"))

        db.session.add(Coupon(**values))
        try:
            db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()
            flash("Không thể lưu mã giảm giá.", "danger")
            return redirect(url_for("orders.coupon_add"))

        flash("Đã tạo mã giảm giá.", "success")
        return redirect(url_for("orders.coupons_index"))

    return render_template("coupons/form.html", coupon=None)


@orders_bp.route("/coupons/<int:coupon_id>/edit", methods=["GET", "POST"])
@admin_required
def coupon_edit(coupon_id):
    coupon = db.get_or_404(Coupon, coupon_id)
    if request.method == "POST":
        try:
            values = _parse_coupon_form()
        except ValueError as error:
            flash(str(error), "danger")
            return redirect(url_for("orders.coupon_edit", coupon_id=coupon.id))

        duplicate = Coupon.query.filter(
            func.upper(Coupon.code) == values["code"],
            Coupon.id != coupon.id
        ).first()
        if duplicate:
            flash("Mã giảm giá đã tồn tại.", "danger")
            return redirect(url_for("orders.coupon_edit", coupon_id=coupon.id))

        for field, value in values.items():
            setattr(coupon, field, value)
        try:
            db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()
            flash("Không thể cập nhật mã giảm giá.", "danger")
            return redirect(url_for("orders.coupon_edit", coupon_id=coupon.id))

        flash("Đã cập nhật mã giảm giá.", "success")
        return redirect(url_for("orders.coupons_index"))

    return render_template("coupons/form.html", coupon=coupon)


# DANH SÁCH ĐƠN HÀNG - TÌM KIẾM, LỌC VÀ PHÂN TRANG
@orders_bp.route("/")
@login_required
def index():
    (
        query, keyword, status, from_date, to_date, sort, sort_expression
    ) = filter_orders()

    try:
        page = max(1, int(request.args.get("page", 1)))
    except (ValueError, TypeError):
        page = 1

    pagination = query.options(
        joinedload(Order.invoice)
    ).order_by(
        sort_expression
    ).paginate(
        page=page,
        per_page=10,
        error_out=False
    )

    return render_template(
        "orders.html",
        orders=pagination.items,
        pagination=pagination,
        keyword=keyword,
        status=status,
        from_date=from_date,
        to_date=to_date,
        statuses=ALLOWED_STATUSES,
        sort=sort,
    )


def _save_order(order=None):
    is_new = order is None
    previous_customer_id = order.customer_id if order else None
    before = _order_audit_snapshot(order) if order else None
    try:
        (
            customer_id,
            employee_id,
            payment_method,
            delivery_address,
            guest_name,
            guest_phone,
        ) = _order_form_references()
        try:
            loyalty_points = int(
                request.form.get("loyalty_points", "0").strip() or "0"
            )
        except (TypeError, ValueError):
            raise ValueError("Số điểm sử dụng không hợp lệ.")
        if loyalty_points < 0:
            raise ValueError("Số điểm sử dụng không được âm.")

        existing_product_ids = {
            item.product_id for item in order.items
        } if order else set()
        selected_items, subtotal = _selected_order_items(existing_product_ids)
        coupon, coupon_discount, coupon_error = _coupon_discount(
            request.form.get("coupon_code", ""),
            subtotal,
            exclude_order_id=order.id if order else None,
        )
        if coupon_error:
            raise ValueError(coupon_error)
        customer = (
            db.session.query(Customer)
            .filter_by(id=customer_id)
            .with_for_update()
            .first()
            if customer_id else None
        )
        loyalty_discount = validate_redemption(
            customer,
            loyalty_points,
            subtotal,
            coupon_discount,
            order=order,
        )
    except ValueError as error:
        return str(error)

    if order is None:
        order = Order(status="Chờ xác nhận")
        db.session.add(order)

    order.customer_id = customer_id
    order.employee_id = employee_id
    total_discount = coupon_discount + loyalty_discount
    order.total = subtotal - total_discount
    order.items = [
        OrderItem(
            product_id=item["product"].id,
            quantity=item["quantity"],
            unit_price=item["unit_price"],
            customization=item["customization"] or None,
        )
        for item in selected_items
    ]

    if order.details is None:
        order.details = OrderDetails(subtotal=subtotal)
    order.details.subtotal = subtotal
    order.details.discount_amount = total_discount
    order.details.loyalty_points_redeemed = loyalty_points
    order.details.loyalty_discount_amount = loyalty_discount
    order.details.delivery_address = delivery_address or None
    order.details.payment_method = payment_method
    order.details.guest_name = guest_name or None
    order.details.guest_phone = guest_phone or None
    order.details.coupon_id = coupon.id if coupon else None
    order.details.coupon_code = coupon.code if coupon else None

    try:
        db.session.flush()
        replace_order_redemption(
            order,
            previous_customer_id,
            customer,
            loyalty_points,
        )
        record_sales_event(
            "order",
            order.id,
            "created" if is_new else "updated",
            "Đã tạo đơn hàng." if is_new else "Đã cập nhật đơn hàng.",
            before=before,
            after=_order_audit_snapshot(order),
        )
        db.session.commit()
    except ValueError as error:
        db.session.rollback()
        return str(error)
    except SQLAlchemyError:
        db.session.rollback()
        return "Không thể lưu đơn hàng."

    return None


# TẠO ĐƠN HÀNG
@orders_bp.route("/add", methods=["GET", "POST"])
@login_required
def add():
    products = Product.query.filter_by(
        active=True
    ).order_by(Product.name).all()

    customers = Customer.query.options(
        selectinload(Customer.point_transactions)
    ).order_by(
        Customer.name
    ).all()

    employees = Employee.query.filter_by(
        active=True
    ).order_by(Employee.name).all()

    if request.method == "POST":
        error = _save_order()
        if error:
            flash(error, "danger")
            return redirect(url_for("orders.add"))

        flash("Tạo đơn hàng thành công!", "success")
        return redirect(url_for("orders.index"))

    return render_template(
        "order_form.html",
        products=products,
        customers=customers,
        employees=employees,
        order=None,
        selected_quantities={},
        selected_customizations={},
    )


@orders_bp.route("/<int:order_id>/edit", methods=["GET", "POST"])
@admin_required
def edit(order_id):
    order = Order.query.options(
        selectinload(Order.items)
    ).filter(Order.id == order_id).first_or_404()
    if order.status not in EDITABLE_STATUSES or order.invoice:
        flash(
            "Chỉ được sửa đơn đang chờ xác nhận và chưa lập hóa đơn.",
            "warning"
        )
        return redirect(url_for("orders.detail", order_id=order.id))

    products = Product.query.filter(
        or_(
            Product.active.is_(True),
            Product.id.in_([item.product_id for item in order.items])
        )
    ).order_by(Product.name).all()
    customers = Customer.query.options(
        selectinload(Customer.point_transactions)
    ).order_by(Customer.name).all()
    employees = Employee.query.filter_by(active=True).order_by(
        Employee.name
    ).all()

    if request.method == "POST":
        error = _save_order(order)
        if error:
            flash(error, "danger")
            return redirect(url_for("orders.edit", order_id=order.id))

        flash("Cập nhật đơn hàng thành công.", "success")
        return redirect(url_for("orders.detail", order_id=order.id))

    return render_template(
        "order_form.html",
        products=products,
        customers=customers,
        employees=employees,
        order=order,
        selected_quantities={
            item.product_id: item.quantity for item in order.items
        },
        selected_customizations={
            item.product_id: item.customization or ""
            for item in order.items
        },
    )


# XEM CHI TIẾT ĐƠN HÀNG - TỐI ƯU TẢI DỮ LIỆU
@orders_bp.route("/<int:order_id>")
@login_required
def detail(order_id):
    order = Order.query.options(
        joinedload(Order.customer),
        joinedload(Order.employee),
        joinedload(Order.details),
        joinedload(Order.invoice),
        selectinload(Order.items).joinedload(OrderItem.product)
    ).filter(
        Order.id == order_id
    ).first_or_404()

    is_admin = session.get("role") == "admin"
    can_update_status = is_admin or order.status != "Đã hủy"

    return render_template(
        "order_detail.html",
        order=order,
        audit_logs=SalesAuditLog.query.filter_by(
            entity_type="order",
            entity_id=order.id,
        ).order_by(SalesAuditLog.created_at.desc()).limit(50).all(),
        ingredient_movements=OrderIngredientMovement.query.filter_by(
            order_id=order.id
        ).order_by(OrderIngredientMovement.created_at.desc()).all(),
        statuses=(
            ALLOWED_STATUSES
            if is_admin
            else [
                status for status in ALLOWED_STATUSES
                if status != "Đã hủy"
            ]
        ),
        can_update_status=can_update_status,
        can_edit=(
            is_admin
            and order.status in EDITABLE_STATUSES
            and order.invoice is None
        ),
    )


@orders_bp.route("/<int:order_id>/ticket")
@login_required
def kitchen_ticket(order_id):
    order = Order.query.options(
        joinedload(Order.customer),
        joinedload(Order.details),
        selectinload(Order.items).joinedload(OrderItem.product),
    ).filter(Order.id == order_id).first_or_404()

    if order.status == "Đã hủy":
        flash("Không thể in phiếu pha chế cho đơn hàng đã hủy.", "warning")
        return redirect(url_for("orders.detail", order_id=order.id))

    return render_template("kitchen_ticket.html", order=order)


# CẬP NHẬT TRẠNG THÁI ĐƠN HÀNG
@orders_bp.route("/<int:order_id>/status", methods=["POST"])
@login_required
def update_status(order_id):
    order = db.get_or_404(Order, order_id)
    before = {
        "status": order.status,
        "cancel_reason": (
            order.details.cancel_reason if order.details else None
        ),
    }

    status = request.form.get("status", "").strip()
    if status not in ALLOWED_STATUSES:
        flash("Trạng thái đơn hàng không hợp lệ.", "danger")
        return redirect(url_for("orders.detail", order_id=order.id))

    if session.get("role") != "admin" and (
        status == "Đã hủy" or order.status == "Đã hủy"
    ):
        flash(
            "Chỉ quản trị viên mới được hủy hoặc mở lại đơn hàng.",
            "danger"
        )
        return redirect(url_for("orders.detail", order_id=order.id))

    if status == order.status:
        flash("Đơn hàng đã ở trạng thái này.", "info")
        return redirect(url_for("orders.detail", order_id=order.id))

    cancel_reason = request.form.get("cancel_reason", "").strip()
    if status == "Đã hủy" and not cancel_reason:
        flash("Vui lòng nhập lý do hủy đơn hàng.", "danger")
        return redirect(url_for("orders.detail", order_id=order.id))
    if len(cancel_reason) > 255:
        flash("Lý do hủy tối đa 255 ký tự.", "danger")
        return redirect(url_for("orders.detail", order_id=order.id))

    if (
        status == "Đã hủy"
        and order.invoice
        and order.invoice.net_paid > 0
    ):
        flash(
            "Cần hoàn tiền đã thu trước khi hủy đơn hàng.",
            "warning"
        )
        return redirect(url_for("orders.detail", order_id=order.id))

    try:
        was_stock_consuming = order.status in STOCK_CONSUMING_STATUSES
        will_consume_stock = status in STOCK_CONSUMING_STATUSES

        if will_consume_stock and not was_stock_consuming:
            _deduct_order_ingredients(order)
        elif was_stock_consuming and not will_consume_stock:
            _restore_order_ingredients(order)

        if before["status"] == "Đã hủy":
            reserve_order_redemption(order)
            if order.details:
                order.details.cancel_reason = None
            if order.invoice and order.invoice.payment_status == "cancelled":
                invoice_before = {
                    "payment_status": order.invoice.payment_status,
                    "balance_due": order.invoice.balance_due,
                }
                order.invoice.payment_status = "unpaid"
                record_sales_event(
                    "invoice",
                    order.invoice.id,
                    "reopened",
                    f"Hóa đơn được mở lại theo đơn hàng #{order.id}.",
                    before=invoice_before,
                    after={
                        "payment_status": order.invoice.payment_status,
                        "balance_due": order.invoice.balance_due,
                    },
                )

        if status == "Đã hủy":
            if order.details is None:
                order.details = OrderDetails(subtotal=order.total)
            order.details.cancel_reason = cancel_reason
            restore_order_redemption(
                order,
                "Hoàn điểm khi đơn hàng bị hủy.",
            )
            if (
                order.invoice
                and order.invoice.net_paid == 0
                and order.invoice.payment_status not in {"refunded", "cancelled"}
            ):
                invoice_before = {
                    "payment_status": order.invoice.payment_status,
                    "balance_due": order.invoice.balance_due,
                }
                order.invoice.payment_status = "cancelled"
                order.invoice.transactions.append(InvoiceTransaction(
                    transaction_type="cancellation",
                    amount=0,
                    note=cancel_reason,
                ))
                record_sales_event(
                    "invoice",
                    order.invoice.id,
                    "cancelled",
                    f"Hóa đơn bị hủy theo đơn hàng #{order.id}.",
                    before=invoice_before,
                    after={
                        "payment_status": order.invoice.payment_status,
                        "balance_due": order.invoice.balance_due,
                    },
                )

        order.status = status
        record_sales_event(
            "order",
            order.id,
            "status_changed",
            f"Trạng thái đổi từ “{before['status']}” sang “{status}”.",
            before=before,
            after={
                "status": order.status,
                "cancel_reason": (
                    order.details.cancel_reason if order.details else None
                ),
            },
        )
        db.session.commit()
        flash("Cập nhật trạng thái đơn hàng thành công.", "success")
    except ValueError as error:
        db.session.rollback()
        flash(str(error), "danger")
    except SQLAlchemyError:
        db.session.rollback()
        flash("Không thể cập nhật trạng thái đơn hàng.", "danger")

    return redirect(
        url_for("orders.detail", order_id=order.id)
    )


# XUẤT DANH SÁCH ĐƠN HÀNG RA FILE CSV THEO ĐIỀU KIỆN LỌC
@orders_bp.route("/export")
@login_required
def export():
    query, _, _, _, _, _, sort_expression = filter_orders()

    orders = query.order_by(
        sort_expression
    ).all()

    output = io.StringIO()
    output.write("\ufeff")

    writer = csv.writer(output)

    writer.writerow([
        "Mã đơn hàng",
        "Khách hàng",
        "Số điện thoại",
        "Nhân viên",
        "Ngày tạo",
        "Tổng tiền",
        "Trạng thái"
    ])

    for order in orders:
        writer.writerow([
            order.id,
            order.customer_display_name,
            order.customer_display_phone,
            order.employee.name if order.employee else "Chưa xác định",
            order.created_at.strftime("%d/%m/%Y %H:%M")
            if order.created_at else "",
            order.total,
            order.status
        ])

    response = Response(
        output.getvalue(),
        content_type="text/csv; charset=utf-8"
    )

    response.headers["Content-Disposition"] = (
        "attachment; filename=danhsach_donhang.csv"
    )

    return response


# THỐNG KÊ ĐƠN HÀNG VÀ DOANH THU
@orders_bp.route("/statistics")
@login_required
def statistics():
    all_orders = Order.query.all()

    status_counts = {
        status: sum(
            1 for order in all_orders
            if order.status == status
        )
        for status in ALLOWED_STATUSES
    }

    completed_orders = [
        order for order in all_orders
        if order.status == "Hoàn thành"
    ]

    total_revenue = sum(
        float(order.total or 0)
        for order in completed_orders
    )
    pending_count = sum(
        1 for order in all_orders
        if order.status in {"Chờ xác nhận", "Chờ xử lý"}
    )
    cancelled_count = sum(
        1 for order in all_orders
        if order.status == "Đã hủy"
    )
    total_order_value = sum(
        float(order.total or 0)
        for order in all_orders
    )

    today = date.today()
    daily_revenue = []

    for offset in range(6, -1, -1):
        current_date = today - timedelta(days=offset)

        revenue = sum(
            float(order.total or 0)
            for order in completed_orders
            if order.created_at
            and order.created_at.date() == current_date
        )

        daily_revenue.append({
            "date": current_date.strftime("%d/%m"),
            "revenue": revenue
        })

    max_revenue = max(
        (item["revenue"] for item in daily_revenue),
        default=0
    )

    for item in daily_revenue:
        item["width"] = (
            item["revenue"] / max_revenue * 100
            if max_revenue > 0 else 0
        )

    return render_template(
        "order_statistics.html",
        total_orders=len(all_orders),
        total_revenue=total_revenue,
        completed_count=len(completed_orders),
        pending_count=pending_count,
        cancelled_count=cancelled_count,
        total_order_value=total_order_value,
        status_counts=status_counts,
        daily_revenue=daily_revenue
    )

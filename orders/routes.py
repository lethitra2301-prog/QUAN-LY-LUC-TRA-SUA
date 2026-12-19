from flask import (
    render_template,
    request,
    redirect,
    url_for,
    flash,
)

from database import get_db
from . import order_bp
from .services import (
    ensure_order_schema,
    get_order_list_context,
    get_order_detail,
)


@order_bp.route("/", methods=["GET"], endpoint="index")
def list_orders():
    ensure_order_schema()

    page = request.args.get("page", 1, type=int) or 1
    keyword = request.args.get("keyword", "").strip()
    status = request.args.get("status", "").strip()

    context = get_order_list_context(
        page=page,
        keyword=keyword,
        status=status,
    )

    return render_template(
        "orders/list.html",
        orders=context["orders"],
        pagination=context["pagination"],
        keyword=keyword,
        selected_status=status,
    )


@order_bp.route("/create", methods=["GET", "POST"])
def create_order():
    ensure_order_schema()
    db = get_db()

    customers = db.execute(
        "SELECT id, name, phone FROM customers ORDER BY name"
    ).fetchall()

    products = db.execute(
        """
        SELECT id, name, price, stock
        FROM products
        WHERE stock > 0
        ORDER BY name
        """
    ).fetchall()

    if request.method == "GET":
        return render_template(
            "orders/create.html",
            customers=customers,
            products=products,
        )

    customer_id = request.form.get("customer_id") or None
    product_ids = request.form.getlist("product_id")
    quantities = request.form.getlist("quantity")

    try:
        if not product_ids or len(product_ids) != len(quantities):
            raise ValueError("Vui lòng chọn ít nhất một sản phẩm.")

        if customer_id:
            customer = db.execute(
                "SELECT id FROM customers WHERE id = ?",
                (customer_id,),
            ).fetchone()

            if customer is None:
                raise ValueError("Khách hàng không tồn tại.")

        # Gộp các dòng trùng sản phẩm.
        selected_products = {}

        for product_id, quantity in zip(product_ids, quantities):
            if not product_id:
                continue

            product_id = int(product_id)
            quantity = int(quantity)

            if quantity <= 0:
                raise ValueError("Số lượng sản phẩm phải lớn hơn 0.")

            selected_products[product_id] = (
                selected_products.get(product_id, 0) + quantity
            )

        if not selected_products:
            raise ValueError("Vui lòng chọn sản phẩm.")

        order_items = []
        total = 0

        for product_id, quantity in selected_products.items():
            product = db.execute(
                """
                SELECT id, name, price, stock
                FROM products
                WHERE id = ?
                """,
                (product_id,),
            ).fetchone()

            if product is None:
                raise ValueError("Có sản phẩm không tồn tại.")

            if quantity > product["stock"]:
                raise ValueError(
                    f"Sản phẩm {product['name']} chỉ còn "
                    f"{product['stock']} sản phẩm trong kho."
                )

            price = int(product["price"])
            line_total = price * quantity
            total += line_total

            order_items.append({
                "product_id": product_id,
                "quantity": quantity,
                "price": price,
            })

        cursor = db.execute(
            """
            INSERT INTO orders (customer_id, total, status)
            VALUES (?, ?, 'pending')
            """,
            (customer_id, total),
        )

        order_id = cursor.lastrowid
        order_code = f"DH{order_id:06d}"

        db.execute(
            "UPDATE orders SET order_code = ? WHERE id = ?",
            (order_code, order_id),
        )

        for item in order_items:
            db.execute(
                """
                INSERT INTO order_items (
                    order_id, product_id, quantity, price
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    order_id,
                    item["product_id"],
                    item["quantity"],
                    item["price"],
                ),
            )

            db.execute(
                """
                UPDATE products
                SET stock = stock - ?
                WHERE id = ?
                """,
                (item["quantity"], item["product_id"]),
            )

        db.commit()

        flash("Tạo đơn hàng thành công!", "success")
        return redirect(
            url_for("orders.order_detail", order_id=order_id)
        )

    except (ValueError, TypeError) as error:
        db.rollback()
        flash(str(error), "danger")

    except Exception:
        db.rollback()
        flash("Không thể tạo đơn hàng. Vui lòng kiểm tra lại dữ liệu.", "danger")

    return render_template(
        "orders/create.html",
        customers=customers,
        products=products,
    )


@order_bp.route("/<int:order_id>", methods=["GET"])
def order_detail(order_id):
    ensure_order_schema()

    order, items = get_order_detail(order_id)

    if order is None:
        flash("Không tìm thấy đơn hàng.", "danger")
        return redirect(url_for("orders.index"))

    return render_template(
        "orders/detail.html",
        order=order,
        items=items,
    )


@order_bp.route("/<int:order_id>/status", methods=["POST"])
def update_order_status(order_id):
    ensure_order_schema()
    db = get_db()

    new_status = request.form.get("status", "").strip()

    allowed_statuses = {
        "pending",
        "preparing",
        "completed",
        "cancelled",
    }

    if new_status not in allowed_statuses:
        flash("Trạng thái đơn hàng không hợp lệ.", "danger")
        return redirect(
            url_for("orders.order_detail", order_id=order_id)
        )

    order = db.execute(
        "SELECT id, status FROM orders WHERE id = ?",
        (order_id,),
    ).fetchone()

    if order is None:
        flash("Không tìm thấy đơn hàng.", "danger")
        return redirect(url_for("orders.index"))

    if order["status"] == "cancelled":
        flash("Đơn hàng đã hủy, không thể thay đổi trạng thái.", "warning")
        return redirect(
            url_for("orders.order_detail", order_id=order_id)
        )

    try:
        if new_status == "cancelled":
            items = db.execute(
                """
                SELECT product_id, quantity
                FROM order_items
                WHERE order_id = ?
                """,
                (order_id,),
            ).fetchall()

            for item in items:
                db.execute(
                    """
                    UPDATE products
                    SET stock = stock + ?
                    WHERE id = ?
                    """,
                    (item["quantity"], item["product_id"]),
                )

        db.execute(
            "UPDATE orders SET status = ? WHERE id = ?",
            (new_status, order_id),
        )

        db.commit()
        flash("Cập nhật trạng thái đơn hàng thành công!", "success")

    except Exception:
        db.rollback()
        flash("Không thể cập nhật trạng thái đơn hàng.", "danger")

    return redirect(
        url_for("orders.order_detail", order_id=order_id)
    )

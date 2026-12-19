from database import get_db, init_db


def ensure_order_schema():
    init_db()


def get_order_list_context(page=1, keyword="", status=""):
    db = get_db()

    page = max(1, int(page or 1))
    per_page = 10

    conditions = []
    params = []

    if keyword:
        conditions.append(
            "(o.order_code LIKE ? OR c.name LIKE ?)"
        )
        params.extend([f"%{keyword}%", f"%{keyword}%"])

    if status:
        conditions.append("o.status = ?")
        params.append(status)

    where_sql = (
        " WHERE " + " AND ".join(conditions)
        if conditions else ""
    )

    total = db.execute(
        """
        SELECT COUNT(*)
        FROM orders o
        LEFT JOIN customers c ON c.id = o.customer_id
        """ + where_sql,
        params
    ).fetchone()[0]

    total_pages = max(1, (total + per_page - 1) // per_page)
    page = min(page, total_pages)
    offset = (page - 1) * per_page

    orders = db.execute(
        """
        SELECT o.id, o.order_code, o.total, o.status,
               o.created_at,
               COALESCE(c.name, 'Khách lẻ') AS customer_name
        FROM orders o
        LEFT JOIN customers c ON c.id = o.customer_id
        """ + where_sql + """
        ORDER BY o.id DESC
        LIMIT ? OFFSET ?
        """,
        params + [per_page, offset]
    ).fetchall()

    return {
        "orders": orders,
        "pagination": {
            "page": page,
            "per_page": per_page,
            "total": total,
            "total_pages": total_pages,
            "has_prev": page > 1,
            "has_next": page < total_pages,
        },
    }


def get_order_detail(order_id):
    db = get_db()

    order = db.execute(
        """
        SELECT o.*,
               COALESCE(c.name, 'Khách lẻ') AS customer_name,
               c.phone AS customer_phone,
               i.id AS invoice_id,
               i.invoice_code
        FROM orders o
        LEFT JOIN customers c ON c.id = o.customer_id
        LEFT JOIN invoices i ON i.order_id = o.id
        WHERE o.id = ?
        """,
        (order_id,)
    ).fetchone()

    if order is None:
        return None, []

    items = db.execute(
        """
        SELECT p.name AS product_name,
               oi.price,
               oi.quantity,
               oi.price * oi.quantity AS line_total
        FROM order_items oi
        JOIN products p ON p.id = oi.product_id
        WHERE oi.order_id = ?
        """,
        (order_id,)
    ).fetchall()

    return order, items

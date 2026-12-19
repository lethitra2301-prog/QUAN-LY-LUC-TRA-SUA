from database import get_db, init_db


def ensure_invoice_schema():
    init_db()


def get_invoice_list():
    db = get_db()

    return db.execute(
        """
        SELECT
            i.id,
            i.invoice_code,
            i.order_id,
            i.subtotal,
            i.discount_amount,
            i.total_amount,
            i.payment_method,
            i.payment_status,
            i.issued_at,
            i.paid_at,
            o.order_code,
            COALESCE(c.name, 'Khách lẻ') AS customer_name
        FROM invoices i
        JOIN orders o ON o.id = i.order_id
        LEFT JOIN customers c ON c.id = o.customer_id
        ORDER BY i.id DESC
        """
    ).fetchall()


def get_invoice_detail(invoice_id):
    db = get_db()

    invoice = db.execute(
        """
        SELECT
            i.*,
            o.order_code,
            o.created_at AS order_created_at,
            COALESCE(c.name, 'Khách lẻ') AS customer_name,
            c.phone AS customer_phone
        FROM invoices i
        JOIN orders o ON o.id = i.order_id
        LEFT JOIN customers c ON c.id = o.customer_id
        WHERE i.id = ?
        """,
        (invoice_id,)
    ).fetchone()

    if invoice is None:
        return None, []

    items = db.execute(
        """
        SELECT
            p.name AS product_name,
            oi.price,
            oi.quantity,
            oi.price * oi.quantity AS line_total
        FROM order_items oi
        JOIN products p ON p.id = oi.product_id
        WHERE oi.order_id = ?
        """,
        (invoice["order_id"],)
    ).fetchall()

    return invoice, items


def create_invoice(order_id, discount_amount=0, payment_method="cash", note=""):
    db = get_db()

    order = db.execute(
        "SELECT id, total FROM orders WHERE id = ?",
        (order_id,)
    ).fetchone()

    if order is None:
        raise ValueError("Không tìm thấy đơn hàng.")

    existing = db.execute(
        "SELECT id FROM invoices WHERE order_id = ?",
        (order_id,)
    ).fetchone()

    if existing:
        raise ValueError("Đơn hàng này đã có hóa đơn.")

    try:
        discount_amount = int(discount_amount or 0)
    except (TypeError, ValueError):
        raise ValueError("Mức giảm giá không hợp lệ.")

    if discount_amount < 0 or discount_amount > order["total"]:
        raise ValueError("Mức giảm giá không hợp lệ.")

    if payment_method not in {"cash", "card", "transfer"}:
        raise ValueError("Phương thức thanh toán không hợp lệ.")

    subtotal = order["total"]
    total_amount = subtotal - discount_amount

    cursor = db.execute(
        """
        INSERT INTO invoices (
            invoice_code,
            order_id,
            subtotal,
            discount_amount,
            total_amount,
            payment_method,
            payment_status,
            note
        )
        VALUES (?, ?, ?, ?, ?, ?, 'unpaid', ?)
        """,
        (
            "TEMP",
            order_id,
            subtotal,
            discount_amount,
            total_amount,
            payment_method,
            note.strip()[:255],
        )
    )

    invoice_id = cursor.lastrowid
    invoice_code = f"HD{invoice_id:06d}"

    db.execute(
        "UPDATE invoices SET invoice_code = ? WHERE id = ?",
        (invoice_code, invoice_id)
    )

    db.commit()
    return invoice_id


def mark_invoice_paid(invoice_id):
    db = get_db()

    invoice = db.execute(
        "SELECT id, payment_status FROM invoices WHERE id = ?",
        (invoice_id,)
    ).fetchone()

    if invoice is None:
        raise ValueError("Không tìm thấy hóa đơn.")

    if invoice["payment_status"] == "paid":
        raise ValueError("Hóa đơn này đã được thanh toán.")

    db.execute(
        """
        UPDATE invoices
        SET payment_status = 'paid',
            paid_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (invoice_id,)
    )

    db.commit()

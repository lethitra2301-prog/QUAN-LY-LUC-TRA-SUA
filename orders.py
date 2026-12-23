
from datetime import datetime, timedelta, date
import csv
import io

from flask import (
    Blueprint, render_template, request,
    redirect, url_for, flash, Response
)
from sqlalchemy import or_
from sqlalchemy.orm import joinedload, selectinload

from extensions import db
from models import Order, OrderItem, Product, Customer, Employee
from utils import login_required


orders_bp = Blueprint("orders", __name__, url_prefix="/orders")

ALLOWED_STATUSES = [
    "Chờ xử lý",
    "Đang chuẩn bị",
    "Hoàn thành",
    "Đã hủy"
]


# HÀM LỌC ĐƠN HÀNG DÙNG CHUNG
def filter_orders():
    query = Order.query

    keyword = request.args.get("keyword", "").strip()
    status = request.args.get("status", "").strip()
    from_date = request.args.get("from_date", "").strip()
    to_date = request.args.get("to_date", "").strip()

    if keyword:
        search_keyword = keyword.lstrip("#").strip()

        if search_keyword.isdigit():
            query = query.filter(
                Order.id == int(search_keyword)
            )
        else:
            query = query.outerjoin(
                Customer,
                Order.customer_id == Customer.id
            ).filter(
                or_(
                    Customer.name.ilike(f"%{search_keyword}%"),
                    Customer.phone.ilike(f"%{search_keyword}%")
                )
            )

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
                query = query.filter(
                    Order.id == int(search_keyword)
                )
            else:
                query = query.outerjoin(
                    Customer,
                    Order.customer_id == Customer.id
                ).filter(
                    or_(
                        Customer.name.ilike(f"%{search_keyword}%"),
                        Customer.phone.ilike(f"%{search_keyword}%")
                    )
                )

        if status in ALLOWED_STATUSES:
            query = query.filter(Order.status == status)

    return query, keyword, status, from_date, to_date


# DANH SÁCH ĐƠN HÀNG - TÌM KIẾM, LỌC VÀ PHÂN TRANG
@orders_bp.route("/")
@login_required
def index():
    query, keyword, status, from_date, to_date = filter_orders()

    try:
        page = max(1, int(request.args.get("page", 1)))
    except (ValueError, TypeError):
        page = 1

    pagination = query.options(
        joinedload(Order.invoice)
    ).order_by(
        Order.created_at.desc()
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
        statuses=ALLOWED_STATUSES
    )


# TẠO ĐƠN HÀNG
@orders_bp.route("/add", methods=["GET", "POST"])
@login_required
def add():
    products = Product.query.filter_by(
        active=True
    ).order_by(Product.name).all()

    customers = Customer.query.order_by(
        Customer.name
    ).all()

    employees = Employee.query.filter_by(
        active=True
    ).order_by(Employee.name).all()

    if request.method == "POST":
        try:
            customer_id = request.form.get("customer_id") or None
            employee_id = request.form.get("employee_id") or None

            customer_id = int(customer_id) if customer_id else None
            employee_id = int(employee_id) if employee_id else None

        except (ValueError, TypeError):
            flash(
                "Thông tin khách hàng hoặc nhân viên không hợp lệ!",
                "danger"
            )
            return redirect(url_for("orders.add"))

        if customer_id and not db.session.get(Customer, customer_id):
            flash("Khách hàng không tồn tại!", "danger")
            return redirect(url_for("orders.add"))

        if employee_id and not db.session.get(Employee, employee_id):
            flash("Nhân viên không tồn tại!", "danger")
            return redirect(url_for("orders.add"))

        product_ids = request.form.getlist("product_id")
        selected_items = []
        total = 0

        for product_id in product_ids:
            try:
                product_id = int(product_id)
                quantity = int(
                    request.form.get(f"quantity_{product_id}", "0")
                )
            except (ValueError, TypeError):
                flash("Sản phẩm hoặc số lượng không hợp lệ!", "danger")
                return redirect(url_for("orders.add"))

            product = db.session.get(Product, product_id)

            if not product or not product.active:
                flash(
                    "Sản phẩm không tồn tại hoặc đã ngừng kinh doanh!",
                    "danger"
                )
                return redirect(url_for("orders.add"))

            if quantity <= 0:
                flash(
                    "Số lượng sản phẩm phải lớn hơn 0!",
                    "danger"
                )
                return redirect(url_for("orders.add"))

            subtotal = product.price * quantity
            total += subtotal

            selected_items.append({
                "product": product,
                "quantity": quantity,
                "unit_price": product.price
            })

        if not selected_items:
            flash("Vui lòng chọn ít nhất một sản phẩm!", "danger")
            return redirect(url_for("orders.add"))

        try:
            order = Order(
                customer_id=customer_id,
                employee_id=employee_id,
                total=total,
                status="Chờ xử lý"
            )

            db.session.add(order)
            db.session.flush()

            for item in selected_items:
                order_item = OrderItem(
                    order_id=order.id,
                    product_id=item["product"].id,
                    quantity=item["quantity"],
                    unit_price=item["unit_price"]
                )
                db.session.add(order_item)

            db.session.commit()

            flash("Tạo đơn hàng thành công!", "success")
            return redirect(url_for("orders.index"))

        except Exception:
            db.session.rollback()
            flash("Có lỗi xảy ra khi lưu đơn hàng!", "danger")

    return render_template(
        "order_form.html",
        products=products,
        customers=customers,
        employees=employees
    )


# XEM CHI TIẾT ĐƠN HÀNG - TỐI ƯU TẢI DỮ LIỆU
@orders_bp.route("/<int:order_id>")
@login_required
def detail(order_id):
    order = Order.query.options(
        joinedload(Order.customer),
        joinedload(Order.employee),
        selectinload(Order.items).joinedload(OrderItem.product)
    ).filter(
        Order.id == order_id
    ).first_or_404()

    return render_template(
        "order_detail.html",
        order=order
    )


# CẬP NHẬT TRẠNG THÁI ĐƠN HÀNG
@orders_bp.route("/<int:order_id>/status", methods=["POST"])
@login_required
def update_status(order_id):
    order = Order.query.get_or_404(order_id)

    status = request.form.get("status", "").strip()

    if status not in ALLOWED_STATUSES:
        flash("Trạng thái đơn hàng không hợp lệ!", "danger")
    else:
        try:
            order.status = status
            db.session.commit()
            flash(
                "Cập nhật trạng thái đơn hàng thành công!",
                "success"
            )
        except Exception:
            db.session.rollback()
            flash("Không thể cập nhật trạng thái đơn hàng!", "danger")

    return redirect(
        url_for("orders.detail", order_id=order.id)
    )


# XUẤT DANH SÁCH ĐƠN HÀNG RA FILE CSV THEO ĐIỀU KIỆN LỌC
@orders_bp.route("/export")
@login_required
def export():
    query, keyword, status, from_date, to_date = filter_orders()

    orders = query.order_by(
        Order.created_at.desc()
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
            order.customer.name if order.customer else "Khách lẻ",
            order.customer.phone if order.customer else "",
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
        status_counts=status_counts,
        daily_revenue=daily_revenue
    )

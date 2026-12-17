
import calendar
from datetime import datetime, date, time, timedelta

from flask import Blueprint, render_template, request
from sqlalchemy import func

from extensions import db
from models import Order, OrderItem, Product
from utils import login_required

reports_bp = Blueprint(
    "reports",
    __name__,
    url_prefix="/reports"
)


@reports_bp.route("/")
@login_required
def index():
    today = date.today()

    # Lấy bộ lọc thời gian
    period = request.args.get("period", "custom")

    def subtract_months(source_date, months):
        month_index = source_date.month - 1 - months
        year = source_date.year + month_index // 12
        month = month_index % 12 + 1
        day = min(
            source_date.day,
            calendar.monthrange(year, month)[1]
        )
        return date(year, month, day)

    def subtract_years(source_date, years):
        year = source_date.year - years
        day = min(
            source_date.day,
            calendar.monthrange(year, source_date.month)[1]
        )
        return date(year, source_date.month, day)

    if period == "today":
        start_date = today
        end_date = today

    elif period == "yesterday":
        start_date = today - timedelta(days=1)
        end_date = start_date

    elif period == "last3":
        start_date = today - timedelta(days=2)
        end_date = today

    elif period == "last7":
        start_date = today - timedelta(days=6)
        end_date = today

    elif period == "last_month":
        start_date = subtract_months(today, 1)
        end_date = today

    elif period == "last_year":
        start_date = subtract_years(today, 1)
        end_date = today

    else:
        period = "custom"
        start_text = request.args.get("start_date", "").strip()
        end_text = request.args.get("end_date", "").strip()

        try:
            start_date = (
                datetime.strptime(start_text, "%Y-%m-%d").date()
                if start_text else today.replace(day=1)
            )
            end_date = (
                datetime.strptime(end_text, "%Y-%m-%d").date()
                if end_text else today
            )
        except ValueError:
            start_date = today.replace(day=1)
            end_date = today

    if start_date > end_date:
        start_date, end_date = end_date, start_date

    start_datetime = datetime.combine(start_date, time.min)
    end_datetime = datetime.combine(
        end_date + timedelta(days=1),
        time.min
    )

    # Chỉ thống kê đơn hàng hoàn thành
    completed_orders = Order.query.filter(
        Order.status == "Hoàn thành"
    )

    period_orders = completed_orders.filter(
        Order.created_at >= start_datetime,
        Order.created_at < end_datetime
    )

    # Tổng quan
    total_revenue = (
        period_orders.with_entities(
            func.coalesce(func.sum(Order.total), 0)
        ).scalar() or 0
    )

    order_count = period_orders.count()

    average_order = (
        total_revenue / order_count
        if order_count else 0
    )

    # Doanh thu hôm nay
    today_start = datetime.combine(today, time.min)
    tomorrow_start = today_start + timedelta(days=1)

    today_revenue = (
        completed_orders.filter(
            Order.created_at >= today_start,
            Order.created_at < tomorrow_start
        ).with_entities(
            func.coalesce(func.sum(Order.total), 0)
        ).scalar() or 0
    )

    # Doanh thu theo ngày
    daily_rows = (
        db.session.query(
            func.date(Order.created_at).label("sale_date"),
            func.sum(Order.total).label("revenue")
        )
        .filter(
            Order.status == "Hoàn thành",
            Order.created_at >= start_datetime,
            Order.created_at < end_datetime
        )
        .group_by(func.date(Order.created_at))
        .order_by(func.date(Order.created_at))
        .all()
    )

    daily_labels = [
        row.sale_date.strftime("%d/%m")
        if hasattr(row.sale_date, "strftime")
        else str(row.sale_date)
        for row in daily_rows
    ]

    daily_values = [
        float(row.revenue or 0)
        for row in daily_rows
    ]

    # Sản phẩm bán chạy
    best_sellers = (
        db.session.query(
            Product.name.label("product_name"),
            func.sum(OrderItem.quantity).label("total_quantity"),
            func.sum(
                OrderItem.quantity * OrderItem.unit_price
            ).label("revenue")
        )
        .join(OrderItem, OrderItem.product_id == Product.id)
        .join(Order, Order.id == OrderItem.order_id)
        .filter(
            Order.status == "Hoàn thành",
            Order.created_at >= start_datetime,
            Order.created_at < end_datetime
        )
        .group_by(Product.id, Product.name)
        .order_by(func.sum(OrderItem.quantity).desc())
        .limit(10)
        .all()
    )

    # Đơn hàng gần đây trong khoảng đã chọn
    recent_orders = (
        period_orders
        .order_by(Order.created_at.desc())
        .limit(10)
        .all()
    )

    return render_template(
        "reports.html",
        today=today,
        start_date=start_date,
        end_date=end_date,
        active_period=period,
        total_revenue=total_revenue,
        today_revenue=today_revenue,
        order_count=order_count,
        average_order=average_order,
        daily_labels=daily_labels,
        daily_values=daily_values,
        best_sellers=best_sellers,
        recent_orders=recent_orders
    )

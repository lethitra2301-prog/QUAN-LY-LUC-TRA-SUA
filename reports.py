
import csv
import io
from datetime import datetime, date, time, timedelta

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    Response
)
from sqlalchemy import func, cast, Date

from extensions import db
from models import Order, OrderItem, Product, Employee
from utils import login_required


def build_product_sales_chart_data(best_sellers):
    total_quantity = sum(
        item.total_quantity or 0
        for item in best_sellers
    )

    labels = []
    quantities = []
    percentages = []

    for item in best_sellers:
        quantity = item.total_quantity or 0

        labels.append(item.product_name)
        quantities.append(quantity)

        percentage = (
            round(quantity / total_quantity * 100, 2)
            if total_quantity > 0 else 0
        )
        percentages.append(percentage)

    return {
        "labels": labels,
        "quantities": quantities,
        "percentages": percentages
    }
reports_bp = Blueprint(
    "reports",
    __name__,
    url_prefix="/reports"
)


def get_report_dates():
    """Lấy khoảng ngày người dùng chọn."""

    today = date.today()
    period = request.args.get("period", "").strip()

    if period == "today":
        return today, today
    
    if period == "yesterday":
        yesterday = today - timedelta(days=1)
        return yesterday, yesterday
    
    if period == "7days":
        start_date = today - timedelta(days=6)
        return start_date, today
    
    if period == "1month":
        previous_month = today.replace(day=1) - timedelta(days=1)
        start_date = previous_month.replace(
            day=min(today.day, previous_month.day)
        )
        return start_date, today
    if period == "1year":
        try:
            start_date = today.replace(year=today.year - 1)
        except ValueError:
            start_date = today.replace(
                year=today.year - 1,
                day=28
            )
        return start_date, today

    start_text = request.args.get(
        "start_date",
        ""
    ).strip()

    end_text = request.args.get(
        "end_date",
        ""
    ).strip()

    try:
        start_date = (
            datetime.strptime(start_text, "%Y-%m-%d").date()
            if start_text
            else today.replace(day=1)
        )

        end_date = (
            datetime.strptime(end_text, "%Y-%m-%d").date()
            if end_text
            else today
        )

    except ValueError:
        flash(
            "Ngày lọc không hợp lệ. Đã sử dụng khoảng ngày mặc định!",
            "danger"
        )

        start_date = today.replace(day=1)
        end_date = today

    if start_date > end_date:
        flash(
            "Ngày bắt đầu không được sau ngày kết thúc!",
            "danger"
        )

        start_date, end_date = end_date, start_date

    return start_date, end_date


def get_report_data(start_date, end_date):
    """Tính toán dữ liệu báo cáo."""

    start_datetime = datetime.combine(
        start_date,
        time.min
    )

    end_datetime = datetime.combine(
        end_date + timedelta(days=1),
        time.min
    )

    # Tất cả đơn hàng trong khoảng thời gian
    period_orders = Order.query.filter(
        Order.created_at >= start_datetime,
        Order.created_at < end_datetime
    )

    # Đơn hàng đã hoàn thành
    completed_orders = period_orders.filter(
        Order.status == "Hoàn thành"
    )

    # Tổng số đơn hàng
    total_orders = period_orders.count()

    # Tổng số đơn hoàn thành
    completed_count = completed_orders.count()

    # Tổng doanh thu từ đơn hoàn thành
    total_revenue = (
        completed_orders.with_entities(
            func.coalesce(func.sum(Order.total), 0)
        ).scalar() or 0
    )

    # Giá trị trung bình mỗi đơn hoàn thành
    average_order = (
        float(total_revenue) / completed_count
        if completed_count else 0
    )

    # Số đơn bị hủy
    cancelled_count = period_orders.filter(
        Order.status == "Đã hủy"
    ).count()

    # Doanh thu hôm nay
    today = date.today()

    today_start = datetime.combine(
        today,
        time.min
    )

    tomorrow_start = today_start + timedelta(days=1)

    today_revenue = (
        Order.query.filter(
            Order.status == "Hoàn thành",
            Order.created_at >= today_start,
            Order.created_at < tomorrow_start
        )
        .with_entities(
            func.coalesce(func.sum(Order.total), 0)
        )
        .scalar() or 0
    )

    # Thống kê số lượng đơn theo trạng thái
    status_rows = (
        db.session.query(
            Order.status,
            func.count(Order.id)
        )
        .filter(
            Order.created_at >= start_datetime,
            Order.created_at < end_datetime
        )
        .group_by(Order.status)
        .all()
    )

    status_counts = {
        status: count
        for status, count in status_rows
    }

    # Doanh thu theo ngày
    sale_date = cast(
        Order.created_at,
        Date
    )

    daily_rows = (
        db.session.query(
            sale_date.label("sale_date"),
            func.sum(Order.total).label("revenue")
        )
        .filter(
            Order.status == "Hoàn thành",
            Order.created_at >= start_datetime,
            Order.created_at < end_datetime
        )
        .group_by(sale_date)
        .order_by(sale_date)
        .all()
    )

    daily_revenue = [
        {
            "date": (
                row.sale_date.strftime("%d/%m/%Y")
                if hasattr(row.sale_date, "strftime")
                else str(row.sale_date)
            ),
            "revenue": float(row.revenue or 0)
        }
        for row in daily_rows
    ]

    max_revenue = max(
        (item["revenue"] for item in daily_revenue),
        default=0
    )

    for item in daily_revenue:
        item["width"] = (
            item["revenue"] / max_revenue * 100
            if max_revenue > 0 else 0
        )

    # Top 10 sản phẩm bán chạy
    best_sellers = (
        db.session.query(
            Product.name.label("product_name"),
            func.sum(
                OrderItem.quantity
            ).label("total_quantity"),
            func.sum(
                OrderItem.quantity * OrderItem.unit_price
            ).label("revenue")
        )
        .join(
            OrderItem,
            OrderItem.product_id == Product.id
        )
        .join(
            Order,
            Order.id == OrderItem.order_id
        )
        .filter(
            Order.status == "Hoàn thành",
            Order.created_at >= start_datetime,
            Order.created_at < end_datetime
        )
        .group_by(
            Product.id,
            Product.name
        )
        .order_by(
            func.sum(OrderItem.quantity).desc()
        )
        .limit(10)
        .all()
    )

    # Doanh thu theo nhân viên
    employee_revenue = (
        db.session.query(
            Employee.name.label("employee_name"),
            func.count(Order.id).label("order_count"),
            func.sum(Order.total).label("revenue")
        )
        .outerjoin(
            Order,
            Order.employee_id == Employee.id
        )
        .filter(
            Order.status == "Hoàn thành",
            Order.created_at >= start_datetime,
            Order.created_at < end_datetime
        )
        .group_by(
            Employee.id,
            Employee.name
        )
        .order_by(
            func.sum(Order.total).desc()
        )
        .all()
    )

    # Đơn hàng gần đây
    recent_orders = (
        completed_orders
        .order_by(Order.created_at.desc())
        .limit(10)
        .all()
    )

    return {
        "total_orders": total_orders,
        "completed_count": completed_count,
        "cancelled_count": cancelled_count,
        "total_revenue": total_revenue,
        "average_order": average_order,
        "today_revenue": today_revenue,
        "status_counts": status_counts,
        "daily_revenue": daily_revenue,
        "best_sellers": best_sellers,
        "employee_revenue": employee_revenue,
        "recent_orders": recent_orders
    }


@reports_bp.route("/")
@login_required
def index():

    start_date, end_date = get_report_dates()

    data = get_report_data(
        start_date,
        end_date
    )

    return render_template(
        "reports.html",
        start_date=start_date,
        end_date=end_date,
        today=date.today(),
        **data
    )


@reports_bp.route("/export")
@login_required
def export():

    start_date, end_date = get_report_dates()

    data = get_report_data(
        start_date,
        end_date
    )

    output = io.StringIO()
    output.write("\ufeff")

    writer = csv.writer(output)

    writer.writerow([
        "BAO CAO DOANH THU QUAN TRA SUA"
    ])

    writer.writerow([
        "Tu ngay",
        start_date.strftime("%d/%m/%Y")
    ])

    writer.writerow([
        "Den ngay",
        end_date.strftime("%d/%m/%Y")
    ])

    writer.writerow([])

    writer.writerow([
        "Tong so don",
        data["total_orders"]
    ])

    writer.writerow([
        "Don hoan thanh",
        data["completed_count"]
    ])

    writer.writerow([
        "Don da huy",
        data["cancelled_count"]
    ])

    writer.writerow([
        "Tong doanh thu",
        data["total_revenue"]
    ])

    writer.writerow([
        "Gia tri don trung binh",
        data["average_order"]
    ])

    writer.writerow([])

    writer.writerow([
        "SAN PHAM BAN CHAY"
    ])

    writer.writerow([
        "San pham",
        "So luong ban",
        "Doanh thu"
    ])

    for item in data["best_sellers"]:
        writer.writerow([
            item.product_name,
            item.total_quantity,
            item.revenue
        ])

    writer.writerow([])

    writer.writerow([
        "DOANH THU THEO NHAN VIEN"
    ])

    writer.writerow([
        "Nhan vien",
        "So don hoan thanh",
        "Doanh thu"
    ])

    for item in data["employee_revenue"]:
        writer.writerow([
            item.employee_name,
            item.order_count,
            item.revenue
        ])

    response = Response(
        output.getvalue(),
        content_type="text/csv; charset=utf-8"
    )

    response.headers["Content-Disposition"] = (
        "attachment; filename=bao_cao_quan_tra_sua.csv"
    )

    return response

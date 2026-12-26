import csv
import io
import calendar
from datetime import datetime, date, time, timedelta

from flask import (
    Blueprint, render_template, request, flash, Response
)
from sqlalchemy import case, func

from extensions import db
from models import (
    Employee,
    Order,
    OrderIngredientMovement,
    OrderItem,
    Product,
)
from utils import login_required, admin_required


reports_bp = Blueprint("reports", __name__, url_prefix="/reports")


COMPLETED_STATUS = "Hoàn thành"
CANCELLED_STATUS = "Đã hủy"


def build_product_sales_chart_data(best_sellers):
    total_quantity = sum(item.total_quantity or 0 for item in best_sellers)

    labels = []
    quantities = []
    percentages = []

    for item in best_sellers:
        quantity = item.total_quantity or 0
        labels.append(item.product_name)
        quantities.append(quantity)
        percentages.append(
            round(quantity / total_quantity * 100, 2)
            if total_quantity else 0
        )

    return {
        "labels": labels,
        "quantities": quantities,
        "percentages": percentages
    }


def get_report_dates():
    today = date.today()
    period = request.args.get("period", "").strip()

    if period == "today":
        return today, today

    if period == "yesterday":
        yesterday = today - timedelta(days=1)
        return yesterday, yesterday

    if period == "7days":
        return today - timedelta(days=6), today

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
            start_date = today.replace(year=today.year - 1, day=28)
        return start_date, today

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
        flash(
            "NgÃ y lá»c khÃ´ng há»£p lá»‡. Ä£ sá» dá»¥ng khoáº£ng ngÃ y máº·c Ä‘á»‹nh!",
            "danger"
        )
        return today.replace(day=1), today

    if start_date > end_date:
        flash(
            "NgÃ y báº¯t Ä‘áº§u khÃ´ng Ä‘Æ°á»£c sau ngÃ y káº¿t thÃºc!",
            "danger"
        )
        start_date, end_date = end_date, start_date

    return start_date, end_date


def build_revenue_chart_data():
    """Tạo dữ liệu doanh thu tuần, tháng và năm hiện tại."""
    today = date.today()

    week_start = today - timedelta(days=today.weekday())
    month_start = today.replace(day=1)
    year_start = today.replace(month=1, day=1)

    week_end = week_start + timedelta(days=7)
    month_end = (
        date(today.year + 1, 1, 1)
        if today.month == 12
        else date(today.year, today.month + 1, 1)
    )
    year_end = date(today.year + 1, 1, 1)

    orders = (
        Order.query.filter(
            Order.status == COMPLETED_STATUS,
            Order.created_at >= datetime.combine(year_start, time.min),
            Order.created_at < datetime.combine(year_end, time.min)
        )
        .with_entities(Order.created_at, Order.total)
        .all()
    )

    daily_totals = {}

    for created_at, total in orders:
        if created_at:
            order_date = created_at.date()
            daily_totals[order_date] = (
                daily_totals.get(order_date, 0) + float(total or 0)
            )

    week_labels = []
    week_values = []

    for offset in range(7):
        current = week_start + timedelta(days=offset)
        week_labels.append(current.strftime("%d/%m"))
        week_values.append(daily_totals.get(current, 0))

    month_labels = []
    month_values = []

    days_in_month = calendar.monthrange(today.year, today.month)[1]

    for day_number in range(1, days_in_month + 1):
        current = date(today.year, today.month, day_number)
        month_labels.append(str(day_number))
        month_values.append(daily_totals.get(current, 0))

    year_labels = []
    year_values = []

    for month_number in range(1, 13):
        year_labels.append("Tháng " + str(month_number))
        monthly_total = sum(
            amount
            for order_date, amount in daily_totals.items()
            if order_date.year == today.year
            and order_date.month == month_number
        )
        year_values.append(monthly_total)

    return {
        "week": {
            "labels": week_labels,
            "values": week_values
        },
        "month": {
            "labels": month_labels,
            "values": month_values
        },
        "year": {
            "labels": year_labels,
            "values": year_values
        }
    }


def get_report_data(start_date, end_date):
    start_datetime = datetime.combine(start_date, time.min)
    end_datetime = datetime.combine(end_date + timedelta(days=1), time.min)

    period_orders = Order.query.filter(
        Order.created_at >= start_datetime,
        Order.created_at < end_datetime
    )

    completed_orders = period_orders.filter(
        Order.status == COMPLETED_STATUS
    )

    total_orders = period_orders.count()
    completed_count = completed_orders.count()

    total_revenue = (
        completed_orders.with_entities(
            func.coalesce(func.sum(Order.total), 0)
        ).scalar() or 0
    )

    completed_order_ids = completed_orders.with_entities(Order.id).statement
    ingredient_cost = (
        db.session.query(
            func.coalesce(
                func.sum(
                    case(
                        (
                            OrderIngredientMovement.movement_type == "OUT",
                            OrderIngredientMovement.cost_amount,
                        ),
                        else_=-OrderIngredientMovement.cost_amount,
                    )
                ),
                0,
            )
        )
        .filter(
            OrderIngredientMovement.order_id.in_(completed_order_ids),
            OrderIngredientMovement.cost_amount.isnot(None),
        )
        .scalar()
        or 0
    )
    uncosted_order_count = (
        db.session.query(
            func.count(func.distinct(OrderIngredientMovement.order_id))
        )
        .filter(
            OrderIngredientMovement.order_id.in_(completed_order_ids),
            OrderIngredientMovement.movement_type == "OUT",
            OrderIngredientMovement.cost_amount.is_(None),
        )
        .scalar()
        or 0
    )
    orders_with_outflow = db.session.query(
        OrderIngredientMovement.order_id
    ).filter(
        OrderIngredientMovement.movement_type == "OUT",
        OrderIngredientMovement.order_id.in_(completed_order_ids),
    )
    orders_without_outflow = completed_orders.filter(
        ~Order.id.in_(orders_with_outflow)
    ).count()
    cost_missing_orders = uncosted_order_count + orders_without_outflow
    cost_data_complete = cost_missing_orders == 0
    gross_profit = (
        total_revenue - ingredient_cost
        if cost_data_complete else None
    )

    average_order = (
        float(total_revenue) / completed_count
        if completed_count else 0
    )

    cancelled_count = period_orders.filter(
        Order.status == CANCELLED_STATUS
    ).count()

    today = date.today()
    today_start = datetime.combine(today, time.min)
    tomorrow_start = today_start + timedelta(days=1)

    today_revenue = (
        Order.query.filter(
            Order.status == COMPLETED_STATUS,
            Order.created_at >= today_start,
            Order.created_at < tomorrow_start
        )
        .with_entities(func.coalesce(func.sum(Order.total), 0))
        .scalar() or 0
    )

    status_rows = (
        db.session.query(Order.status, func.count(Order.id))
        .filter(
            Order.created_at >= start_datetime,
            Order.created_at < end_datetime
        )
        .group_by(Order.status)
        .all()
    )

    status_counts = {
        status: count for status, count in status_rows
    }

    completed_period_orders = (
        completed_orders
        .with_entities(Order.created_at, Order.total)
        .all()
    )

    daily_totals = {}

    for created_at, total in completed_period_orders:
        if created_at:
            order_date = created_at.date()
            daily_totals[order_date] = (
                daily_totals.get(order_date, 0) + float(total or 0)
            )

    daily_revenue = []

    current_date = start_date
    while current_date <= end_date:
        daily_revenue.append({
            "date": current_date.strftime("%d/%m/%Y"),
            "revenue": daily_totals.get(current_date, 0)
        })
        current_date += timedelta(days=1)

    max_revenue = max(
        (item["revenue"] for item in daily_revenue),
        default=0
    )

    for item in daily_revenue:
        item["width"] = (
            item["revenue"] / max_revenue * 100
            if max_revenue else 0
        )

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
            Order.status == COMPLETED_STATUS,
            Order.created_at >= start_datetime,
            Order.created_at < end_datetime
        )
        .group_by(Product.id, Product.name)
        .order_by(func.sum(OrderItem.quantity).desc())
        .limit(10)
        .all()
    )

    employee_revenue = (
        db.session.query(
            Employee.name.label("employee_name"),
            func.count(Order.id).label("order_count"),
            func.sum(Order.total).label("revenue")
        )
        .join(Order, Order.employee_id == Employee.id)
        .filter(
            Order.status == COMPLETED_STATUS,
            Order.created_at >= start_datetime,
            Order.created_at < end_datetime
        )
        .group_by(Employee.id, Employee.name)
        .order_by(func.sum(Order.total).desc())
        .all()
    )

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
        "ingredient_cost": ingredient_cost,
        "gross_profit": gross_profit,
        "cost_missing_orders": cost_missing_orders,
        "cost_data_complete": cost_data_complete,
        "average_order": average_order,
        "today_revenue": today_revenue,
        "status_counts": status_counts,
        "daily_revenue": daily_revenue,
        "best_sellers": best_sellers,
        "employee_revenue": employee_revenue,
        "recent_orders": recent_orders
    }


@reports_bp.route("/")
@admin_required
def index():
    start_date, end_date = get_report_dates()

    data = get_report_data(start_date, end_date)

    product_sales_chart = build_product_sales_chart_data(
        data["best_sellers"]
    )

    revenue_charts = build_revenue_chart_data()

    return render_template(
        "reports.html",
        start_date=start_date,
        end_date=end_date,
        today=date.today(),
        product_sales_chart=product_sales_chart,
        revenue_charts=revenue_charts,
        **data
    )


@reports_bp.route("/export")
@admin_required
def export():
    start_date, end_date = get_report_dates()
    data = get_report_data(start_date, end_date)

    output = io.StringIO()
    output.write("\ufeff")

    writer = csv.writer(output)

    writer.writerow(["BAO CAO DOANH THU QUAN TRA SUA"])
    writer.writerow(["Tu ngay", start_date.strftime("%d/%m/%Y")])
    writer.writerow(["Den ngay", end_date.strftime("%d/%m/%Y")])
    writer.writerow([])
    writer.writerow(["Tong so don", data["total_orders"]])
    writer.writerow(["Don hoan thanh", data["completed_count"]])
    writer.writerow(["Don da huy", data["cancelled_count"]])
    writer.writerow(["Tong doanh thu", data["total_revenue"]])
    writer.writerow(["Chi phi nguyen lieu", data["ingredient_cost"]])
    writer.writerow([
        "Lai gop",
        data["gross_profit"]
        if data["gross_profit"] is not None
        else "Chua du du lieu gia von",
    ])
    writer.writerow(["Don thieu du lieu gia von", data["cost_missing_orders"]])
    writer.writerow(["Gia tri don trung binh", data["average_order"]])
    writer.writerow([])

    writer.writerow(["SAN PHAM BAN CHAY"])
    writer.writerow(["San pham", "So luong ban", "Doanh thu"])

    for item in data["best_sellers"]:
        writer.writerow([
            item.product_name,
            item.total_quantity,
            item.revenue
        ])

    writer.writerow([])
    writer.writerow(["DOANH THU THEO NHAN VIEN"])
    writer.writerow(["Nhan vien", "So don hoan thanh", "Doanh thu"])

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

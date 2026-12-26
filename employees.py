
import re
from datetime import date

from flask import Blueprint, render_template, request, redirect, url_for, flash
from sqlalchemy.orm import joinedload

from extensions import db
from models import Employee, EmployeePayroll, Order, ShiftAssignment
from shifts import to_vietnam_datetime
from utils import admin_required


employees_bp = Blueprint("employees", __name__, url_prefix="/employees")


def get_payroll_period():
    """Lấy tháng và năm được chọn."""
    today = date.today()

    try:
        month = int(request.values.get("month", today.month))
        year = int(request.values.get("year", today.year))

        if month < 1 or month > 12 or year < 2000 or year > 2100:
            raise ValueError

    except (ValueError, TypeError):
        month = today.month
        year = today.year
        flash("Tháng hoặc năm không hợp lệ!", "error")

    return month, year


def get_employee_statistics():
    total_active = Employee.query.filter_by(active=True).count()
    total_inactive = Employee.query.filter_by(active=False).count()

    total_salary = db.session.query(
        db.func.coalesce(db.func.sum(Employee.salary), 0)
    ).scalar()

    return total_active, total_inactive, total_salary


def get_positions():
    return [
        item[0]
        for item in db.session.query(Employee.position)
        .filter(Employee.position.isnot(None))
        .filter(Employee.position != "")
        .distinct()
        .order_by(Employee.position.asc())
        .all()
    ]


def render_employee_page(
    employees,
    employee=None,
    active="",
    sort="newest",
    position="",
    tab="employees",
    month=None,
    year=None,
):
    total_active, total_inactive, total_salary = get_employee_statistics()

    if month is None or year is None:
        month, year = get_payroll_period()

    payrolls = (
        EmployeePayroll.query
        .filter_by(month=month, year=year)
        .join(Employee)
        .order_by(Employee.name.asc())
        .all()
    )

    total_payroll = sum(item.net_salary for item in payrolls)
    paid_total = sum(item.net_salary for item in payrolls if item.is_paid)
    unpaid_total = sum(item.net_salary for item in payrolls if not item.is_paid)

    return render_template(
        "employees.html",
        employees=employees,
        employee=employee,
        active_filter=active,
        sort_by=sort,
        position_filter=position,
        positions=get_positions(),
        total_active=total_active,
        total_inactive=total_inactive,
        total_salary=total_salary,
        current_tab=tab,
        payrolls=payrolls,
        payroll_month=month,
        payroll_year=year,
        total_payroll=total_payroll,
        paid_total=paid_total,
        unpaid_total=unpaid_total,
        payroll_count=len(payrolls),
    )


# =========================================================
# DANH SÁCH NHÂN VIÊN VÀ QUẢN LÝ BẢNG LƯƠNG
# =========================================================

@employees_bp.route("/")
@admin_required
def index():
    q = request.args.get("q", "").strip()
    active = request.args.get("active", "").strip()
    sort = request.args.get("sort", "newest").strip()
    position = request.args.get("position", "").strip()
    tab = request.args.get("tab", "employees").strip()

    month, year = get_payroll_period()

    query = Employee.query

    if q:
        query = query.filter(
            db.or_(
                Employee.name.contains(q),
                Employee.phone.contains(q),
                Employee.position.contains(q)
            )
        )

    if active == "1":
        query = query.filter(Employee.active.is_(True))
    elif active == "0":
        query = query.filter(Employee.active.is_(False))

    if position:
        query = query.filter(Employee.position == position)

    sort_options = {
        "newest": Employee.id.desc(),
        "name": Employee.name.asc(),
        "salary_asc": Employee.salary.asc(),
        "salary_desc": Employee.salary.desc()
    }

    if sort not in sort_options:
        sort = "newest"

    employees = query.order_by(sort_options[sort]).all()

    return render_employee_page(
        employees=employees,
        active=active,
        sort=sort,
        position=position,
        tab=tab,
        month=month,
        year=year,
    )


# =========================================================
# CHI TIẾT HỒ SƠ VÀ LỊCH SỬ LÀM VIỆC
# =========================================================

@employees_bp.route("/<int:item_id>/detail")
@admin_required
def detail(item_id):
    employee = db.get_or_404(Employee, item_id)

    today = date.today()

    try:
        month = int(request.args.get("month", today.month))
        year = int(request.args.get("year", today.year))

        if month < 1 or month > 12 or year < 2000 or year > 2100:
            raise ValueError

    except (ValueError, TypeError):
        month = today.month
        year = today.year
        flash("Tháng hoặc năm không hợp lệ!", "error")

    start_date = date(year, month, 1)

    if month == 12:
        end_date = date(year + 1, 1, 1)
    else:
        end_date = date(year, month + 1, 1)

    assignments = (
        ShiftAssignment.query
        .options(
            joinedload(ShiftAssignment.shift),
            joinedload(ShiftAssignment.attendance),
        )
        .filter(
            ShiftAssignment.employee_id == employee.id,
            ShiftAssignment.work_date >= start_date,
            ShiftAssignment.work_date < end_date,
        )
        .order_by(
            ShiftAssignment.work_date.desc(),
            ShiftAssignment.id.desc(),
        )
        .all()
    )

    total_shifts = len(assignments)

    completed_shifts = sum(
        1 for item in assignments
        if item.attendance and item.attendance.check_out_at
    )

    working_shifts = sum(
        1 for item in assignments
        if item.attendance and not item.attendance.check_out_at
    )

    unchecked_shifts = sum(
        1 for item in assignments
        if not item.attendance
    )

    return render_template(
        "employee_detail.html",
        employee=employee,
        assignments=assignments,
        selected_month=month,
        selected_year=year,
        total_shifts=total_shifts,
        completed_shifts=completed_shifts,
        working_shifts=working_shifts,
        unchecked_shifts=unchecked_shifts,
        to_vietnam_datetime=to_vietnam_datetime,
    )


# =========================================================
# THÊM VÀ SỬA NHÂN VIÊN
# =========================================================

@employees_bp.route("/add", methods=["GET", "POST"])
@employees_bp.route("/<int:item_id>/edit", methods=["GET", "POST"])
@admin_required
def form(item_id=None):
    employee = db.get_or_404(Employee, item_id) if item_id else Employee()

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        phone = request.form.get("phone", "").strip()
        position = request.form.get("position", "").strip()

        try:
            salary = int(request.form.get("salary", "0"))
        except (ValueError, TypeError):
            salary = -1

        active = request.form.get("active") == "on"

        if not name:
            flash("Vui lòng nhập tên nhân viên!", "error")

        elif len(name) > 120:
            flash("Tên nhân viên không được vượt quá 120 ký tự!", "error")

        elif len(position) > 80:
            flash("Chức vụ không được vượt quá 80 ký tự!", "error")

        elif phone and not re.fullmatch(r"0\d{9,10}", phone):
            flash(
                "Số điện thoại phải có 10 hoặc 11 chữ số và bắt đầu bằng số 0!",
                "error"
            )

        elif salary < 0:
            flash("Lương phải là số nguyên không âm!", "error")

        else:
            duplicate_query = Employee.query.filter(
                Employee.phone == phone
            ) if phone else None

            if duplicate_query is not None and employee.id is not None:
                duplicate_query = duplicate_query.filter(
                    Employee.id != employee.id
                )

            existing = duplicate_query.first() if duplicate_query is not None else None

            if existing:
                flash(
                    "Số điện thoại này đã được sử dụng bởi nhân viên khác!",
                    "error"
                )
            else:
                employee.name = name
                employee.phone = phone or None
                employee.position = position or "Nhân viên"
                employee.salary = salary
                employee.active = active

                db.session.add(employee)
                db.session.commit()

                flash("Lưu thông tin nhân viên thành công!", "success")
                return redirect(url_for("employees.index"))

    employees = Employee.query.order_by(Employee.id.desc()).all()

    return render_employee_page(
        employees=employees,
        employee=employee,
    )


# =========================================================
# XÓA NHÂN VIÊN
# =========================================================

@employees_bp.route("/<int:item_id>/delete", methods=["POST"])
@admin_required
def delete(item_id):
    employee = db.get_or_404(Employee, item_id)

    order = Order.query.filter_by(employee_id=employee.id).first()

    payroll = EmployeePayroll.query.filter_by(
        employee_id=employee.id
    ).first()

    if order:
        flash("Không thể xóa nhân viên đã có đơn hàng!", "error")

    elif payroll:
        flash(
            "Không thể xóa nhân viên đã có lịch sử bảng lương! "
            "Bà hãy chuyển trạng thái nhân viên sang đã nghỉ.",
            "error"
        )

    else:
        db.session.delete(employee)
        db.session.commit()
        flash("Đã xóa nhân viên thành công!", "success")

    return redirect(url_for("employees.index"))


# =========================================================
# TẠO BẢNG LƯƠNG THEO THÁNG
# =========================================================

@employees_bp.route("/payroll/create", methods=["POST"])
@admin_required
def payroll_create():
    month, year = get_payroll_period()

    employees = Employee.query.filter_by(active=True).all()

    created_count = 0

    try:
        for employee in employees:
            existing = EmployeePayroll.query.filter_by(
                employee_id=employee.id,
                month=month,
                year=year
            ).first()

            if existing:
                continue

            base_salary = employee.salary or 0

            payroll = EmployeePayroll(
                employee_id=employee.id,
                month=month,
                year=year,
                base_salary=base_salary,
                bonus=0,
                allowance=0,
                deduction=0,
                net_salary=base_salary,
                is_paid=False,
            )

            db.session.add(payroll)
            created_count += 1

        db.session.commit()

        if created_count:
            flash(
                f"Đã tạo bảng lương cho {created_count} nhân viên!",
                "success"
            )
        else:
            flash(
                "Bảng lương tháng này đã được tạo trước đó hoặc chưa có nhân viên đang làm việc.",
                "error"
            )

    except Exception:
        db.session.rollback()
        flash("Không thể tạo bảng lương. Bà vui lòng kiểm tra lại!", "error")

    return redirect(
        url_for("employees.index", tab="payroll", month=month, year=year)
    )


# =========================================================
# CẬP NHẬT CÁC KHOẢN LƯƠNG
# =========================================================

@employees_bp.route("/payroll/<int:payroll_id>/update", methods=["POST"])
@admin_required
def payroll_update(payroll_id):
    payroll = db.get_or_404(EmployeePayroll, payroll_id)

    try:
        bonus = int(request.form.get("bonus", "0"))
        allowance = int(request.form.get("allowance", "0"))
        deduction = int(request.form.get("deduction", "0"))

        if bonus < 0 or allowance < 0 or deduction < 0:
            raise ValueError

        gross_salary = payroll.base_salary + bonus + allowance

        if deduction > gross_salary:
            flash(
                "Khoản khấu trừ không được lớn hơn tổng lương trước khấu trừ!",
                "error"
            )
            return redirect(
                url_for(
                    "employees.index",
                    tab="payroll",
                    month=payroll.month,
                    year=payroll.year
                )
            )

        if payroll.is_paid:
            flash(
                "Không thể sửa bảng lương đã thanh toán!",
                "error"
            )
        else:
            payroll.bonus = bonus
            payroll.allowance = allowance
            payroll.deduction = deduction
            payroll.net_salary = gross_salary - deduction

            db.session.commit()
            flash("Cập nhật bảng lương thành công!", "success")

    except (ValueError, TypeError):
        db.session.rollback()
        flash("Các khoản tiền phải là số nguyên không âm!", "error")

    except Exception:
        db.session.rollback()
        flash("Không thể cập nhật bảng lương!", "error")

    return redirect(
        url_for(
            "employees.index",
            tab="payroll",
            month=payroll.month,
            year=payroll.year
        )
    )


# =========================================================
# THAY ĐỔI TRẠNG THÁI THANH TOÁN
# =========================================================

@employees_bp.route("/payroll/<int:payroll_id>/toggle-paid", methods=["POST"])
@admin_required
def payroll_toggle_paid(payroll_id):
    payroll = db.get_or_404(EmployeePayroll, payroll_id)

    payroll.is_paid = not payroll.is_paid
    db.session.commit()

    if payroll.is_paid:
        flash("Đã đánh dấu bảng lương là đã thanh toán!", "success")
    else:
        flash("Đã chuyển trạng thái về chưa thanh toán!", "success")

    return redirect(
        url_for(
            "employees.index",
            tab="payroll",
            month=payroll.month,
            year=payroll.year
        )
    )

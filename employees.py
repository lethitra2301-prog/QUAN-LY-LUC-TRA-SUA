
import re

from flask import Blueprint, render_template, request, redirect, url_for, flash
from extensions import db
from models import Employee, Order
from utils import login_required

employees_bp = Blueprint("employees", __name__, url_prefix="/employees")


# Hiển thị, tìm kiếm, lọc và sắp xếp nhân viên
@employees_bp.route("/")
@login_required
def index():
    q = request.args.get("q", "").strip()
    active = request.args.get("active", "").strip()
    sort = request.args.get("sort", "newest").strip()
    position = request.args.get("position", "").strip()

    query = Employee.query

    # Tìm kiếm nhân viên theo tên, số điện thoại hoặc chức vụ
    if q:
        query = query.filter(
            db.or_(
                Employee.name.contains(q),
                Employee.phone.contains(q),
                Employee.position.contains(q)
            )
        )

    # Lọc nhân viên theo trạng thái
    if active == "1":
        query = query.filter(Employee.active == True)
    elif active == "0":
        query = query.filter(Employee.active == False)

    # Lọc nhân viên theo chức vụ
    if position:
        query = query.filter(Employee.position == position)

    # Các lựa chọn sắp xếp được cho phép
    sort_options = {
        "newest": Employee.id.desc(),
        "name": Employee.name.asc(),
        "salary_asc": Employee.salary.asc(),
        "salary_desc": Employee.salary.desc()
    }

    # Nếu lựa chọn không hợp lệ, mặc định sắp xếp mới nhất
    if sort not in sort_options:
        sort = "newest"

    employees = query.order_by(sort_options[sort]).all()

    # Lấy danh sách chức vụ đang có trong cơ sở dữ liệu
    positions = [
        item[0]
        for item in db.session.query(Employee.position)
        .filter(Employee.position.isnot(None))
        .filter(Employee.position != "")
        .distinct()
        .order_by(Employee.position.asc())
        .all()
    ]

    # Thống kê số lượng nhân viên theo trạng thái
    total_active = Employee.query.filter_by(active=True).count()
    total_inactive = Employee.query.filter_by(active=False).count()

    # Tính tổng quỹ lương của toàn bộ nhân viên
    total_salary = db.session.query(
        db.func.coalesce(db.func.sum(Employee.salary), 0)
    ).scalar()

    return render_template(
        "employees.html",
        employees=employees,
        employee=None,
        active_filter=active,
        sort_by=sort,
        position_filter=position,
        positions=positions,
        total_active=total_active,
        total_inactive=total_inactive,
        total_salary=total_salary
    )


# Thêm và sửa thông tin nhân viên
@employees_bp.route("/add", methods=["GET", "POST"])
@employees_bp.route("/<int:item_id>/edit", methods=["GET", "POST"])
@login_required
def form(item_id=None):
    employee = Employee.query.get_or_404(item_id) if item_id else Employee()

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        phone = request.form.get("phone", "").strip()
        position = request.form.get("position", "").strip()

        try:
            salary = int(request.form.get("salary", "0"))
        except ValueError:
            salary = -1

        active = request.form.get("active") == "on"

        if not name:
            flash("Vui lòng nhập tên nhân viên!", "error")

        elif phone and not re.fullmatch(r"0\d{9,10}", phone):
            flash(
                "Số điện thoại phải có 10 hoặc 11 chữ số và bắt đầu bằng số 0!",
                "error"
            )

        elif salary < 0:
            flash("Lương phải là số nguyên không âm!", "error")

        else:
            # Kiểm tra số điện thoại đã được nhân viên khác sử dụng chưa
            if phone:
                duplicate_query = Employee.query.filter(
                    Employee.phone == phone
                )

                # Khi sửa, loại trừ chính nhân viên đang được chỉnh sửa
                if employee.id is not None:
                    duplicate_query = duplicate_query.filter(
                        Employee.id != employee.id
                    )

                existing = duplicate_query.first()
            else:
                existing = None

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

                flash(
                    "Lưu thông tin nhân viên thành công!",
                    "success"
                )
                return redirect(url_for("employees.index"))

    employees = Employee.query.order_by(Employee.id.desc()).all()

    # Lấy danh sách chức vụ trong cơ sở dữ liệu
    positions = [
        item[0]
        for item in db.session.query(Employee.position)
        .filter(Employee.position.isnot(None))
        .filter(Employee.position != "")
        .distinct()
        .order_by(Employee.position.asc())
        .all()
    ]

    # Thống kê số lượng nhân viên theo trạng thái
    total_active = Employee.query.filter_by(active=True).count()
    total_inactive = Employee.query.filter_by(active=False).count()

    # Tính tổng quỹ lương của toàn bộ nhân viên
    total_salary = db.session.query(
        db.func.coalesce(db.func.sum(Employee.salary), 0)
    ).scalar()

    return render_template(
        "employees.html",
        employees=employees,
        employee=employee,
        active_filter="",
        sort_by="newest",
        position_filter="",
        positions=positions,
        total_active=total_active,
        total_inactive=total_inactive,
        total_salary=total_salary
    )


# Xóa nhân viên
@employees_bp.route("/<int:item_id>/delete", methods=["POST"])
@login_required
def delete(item_id):
    employee = Employee.query.get_or_404(item_id)

    # Không xóa nhân viên đã lập đơn hàng
    order = Order.query.filter_by(employee_id=employee.id).first()

    if order:
        flash(
            "Không thể xóa nhân viên đã có đơn hàng!",
            "error"
        )
    else:
        db.session.delete(employee)
        db.session.commit()

        flash(
            "Đã xóa nhân viên thành công!",
            "success"
        )

    return redirect(url_for("employees.index"))

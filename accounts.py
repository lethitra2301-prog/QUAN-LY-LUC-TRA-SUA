from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import joinedload

from extensions import db
from models import Employee, User
from utils import admin_required


accounts_bp = Blueprint("accounts", __name__, url_prefix="/accounts")


def _employee_for_form(user_id=None):
    employee_value = request.form.get("employee_id", "").strip()
    if not employee_value:
        return None

    try:
        employee_id = int(employee_value)
    except ValueError:
        raise ValueError("Nhân viên được chọn không hợp lệ.")

    employee = db.session.get(Employee, employee_id)
    if employee is None or not employee.active:
        raise ValueError("Chỉ được liên kết tài khoản với nhân viên đang làm.")

    existing_account = User.query.filter(
        User.employee_id == employee.id,
        User.id != user_id if user_id is not None else db.true(),
    ).first()
    if existing_account:
        raise ValueError("Nhân viên này đã được liên kết với tài khoản khác.")

    return employee


@accounts_bp.get("/")
@admin_required
def index():
    users = User.query.options(joinedload(User.employee)).order_by(
        User.id.desc()
    ).all()
    employees = Employee.query.filter_by(active=True).order_by(
        Employee.name
    ).all()
    return render_template(
        "accounts.html",
        users=users,
        employees=employees,
    )


@accounts_bp.post("/add")
@admin_required
def add():
    username = request.form.get("username", "").strip()
    full_name = request.form.get("full_name", "").strip()
    password = request.form.get("password", "")
    role = request.form.get("role", "staff").strip()

    if not username or len(username) > 50:
        flash("Tên đăng nhập phải có từ 1 đến 50 ký tự.", "danger")
        return redirect(url_for("accounts.index"))
    if not full_name or len(full_name) > 120:
        flash("Họ tên phải có từ 1 đến 120 ký tự.", "danger")
        return redirect(url_for("accounts.index"))
    if len(password) < 6:
        flash("Mật khẩu phải có ít nhất 6 ký tự.", "danger")
        return redirect(url_for("accounts.index"))
    if role not in {"admin", "staff"}:
        flash("Vai trò tài khoản không hợp lệ.", "danger")
        return redirect(url_for("accounts.index"))
    if User.query.filter_by(username=username).first():
        flash("Tên đăng nhập đã tồn tại.", "danger")
        return redirect(url_for("accounts.index"))

    try:
        employee = _employee_for_form()
    except ValueError as error:
        flash(str(error), "danger")
        return redirect(url_for("accounts.index"))

    user = User(
        username=username,
        full_name=full_name,
        role=role,
        active=True,
        employee=employee,
    )
    user.set_password(password)
    db.session.add(user)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        flash("Tên đăng nhập hoặc nhân viên đã được liên kết.", "danger")
        return redirect(url_for("accounts.index"))

    flash("Đã tạo tài khoản.", "success")
    return redirect(url_for("accounts.index"))


@accounts_bp.post("/<int:user_id>/employee")
@admin_required
def link_employee(user_id):
    user = db.get_or_404(User, user_id)
    try:
        user.employee = _employee_for_form(user_id=user.id)
        db.session.commit()
    except ValueError as error:
        db.session.rollback()
        flash(str(error), "danger")
        return redirect(url_for("accounts.index"))
    except IntegrityError:
        db.session.rollback()
        flash("Nhân viên này đã được liên kết với tài khoản khác.", "danger")
        return redirect(url_for("accounts.index"))

    flash("Đã cập nhật nhân viên liên kết.", "success")
    return redirect(url_for("accounts.index"))


@accounts_bp.post("/<int:user_id>/toggle-active")
@admin_required
def toggle_active(user_id):
    user = db.get_or_404(User, user_id)
    if user.active and user.id == session.get("user_id"):
        flash("Không thể khóa tài khoản đang đăng nhập.", "warning")
        return redirect(url_for("accounts.index"))

    if user.active and user.role == "admin":
        active_admins = User.query.filter_by(role="admin", active=True).count()
        if active_admins <= 1:
            flash("Không thể khóa quản trị viên đang hoạt động cuối cùng.", "warning")
            return redirect(url_for("accounts.index"))

    user.active = not user.active
    db.session.commit()
    flash(
        "Đã khóa tài khoản." if not user.active else "Đã mở khóa tài khoản.",
        "success",
    )
    return redirect(url_for("accounts.index"))


@accounts_bp.post("/<int:user_id>/reset-password")
@admin_required
def reset_password(user_id):
    user = db.get_or_404(User, user_id)
    password = request.form.get("password", "")
    if len(password) < 6:
        flash("Mật khẩu mới phải có ít nhất 6 ký tự.", "danger")
        return redirect(url_for("accounts.index"))

    user.set_password(password)
    db.session.commit()
    flash("Đã đặt lại mật khẩu.", "success")
    return redirect(url_for("accounts.index"))

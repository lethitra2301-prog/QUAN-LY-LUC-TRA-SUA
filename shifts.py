
from datetime import date, datetime, time, timedelta

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
)

from extensions import db
from models import Employee, WorkShift, ShiftAssignment
from utils import admin_required


shifts_bp = Blueprint(
    "shifts",
    __name__,
    url_prefix="/shifts"
)


def get_week_start(value=None):
    """Lấy ngày thứ Hai đầu tuần."""
    if value:
        try:
            selected_date = date.fromisoformat(value)
        except ValueError:
            selected_date = date.today()
    else:
        selected_date = date.today()

    return selected_date - timedelta(days=selected_date.weekday())


def get_week_days(week_start):
    """Tạo danh sách 7 ngày trong tuần."""
    return [
        week_start + timedelta(days=offset)
        for offset in range(7)
    ]


def parse_time(value):
    """Chuyển chuỗi HH:MM thành kiểu time."""
    return datetime.strptime(value, "%H:%M").time()


def has_time_overlap(start1, end1, start2, end2):
    """Kiểm tra hai ca có trùng giờ không."""
    return start1 < end2 and start2 < end1


def validate_shift_time(start_time, end_time):
    return start_time < end_time


def get_assignment_status(assignment, current_time=None):
    """
    Tính trạng thái ca làm:
    - Sắp tới ca: còn tối đa 30 phút trước giờ bắt đầu.
    - Đang làm việc: đang trong thời gian của ca.
    - Đã kết thúc ca: đã qua giờ kết thúc.
    """
    if current_time is None:
        current_time = datetime.now()

    start_at = datetime.combine(
        assignment.work_date,
        assignment.shift.start_time
    )

    end_at = datetime.combine(
        assignment.work_date,
        assignment.shift.end_time
    )

    if current_time >= end_at:
        return "Đã kết thúc ca"

    if start_at <= current_time < end_at:
        return "Đang làm việc"

    if timedelta(0) < (start_at - current_time) <= timedelta(minutes=30):
        return "Sắp tới ca"

    # Không hiển thị trạng thái Chưa tới ca.
    return None


@shifts_bp.route("/", methods=["GET", "POST"])
@admin_required
def index():
    if request.method == "POST":
        action = request.form.get("action", "")

        # Thêm ca làm mới
        if action == "add_shift":
            name = request.form.get("name", "").strip()
            start_value = request.form.get("start_time", "")
            end_value = request.form.get("end_time", "")

            if not name or not start_value or not end_value:
                flash("Vui lòng nhập đầy đủ thông tin ca làm!", "error")
                return redirect(url_for("shifts.index"))

            try:
                start_time = parse_time(start_value)
                end_time = parse_time(end_value)
            except ValueError:
                flash("Định dạng giờ không hợp lệ!", "error")
                return redirect(url_for("shifts.index"))

            if not validate_shift_time(start_time, end_time):
                flash("Giờ kết thúc phải sau giờ bắt đầu!", "error")
                return redirect(url_for("shifts.index"))

            existing_shift = WorkShift.query.filter_by(name=name).first()

            if existing_shift:
                flash("Tên ca làm đã tồn tại!", "error")
                return redirect(url_for("shifts.index"))

            shift = WorkShift(
                name=name,
                start_time=start_time,
                end_time=end_time,
                active=True
            )

            db.session.add(shift)
            db.session.commit()

            flash("Đã thêm ca làm mới!", "success")
            return redirect(url_for("shifts.index"))

        # Chỉnh sửa ca làm
        elif action == "edit_shift":
            shift_id = request.form.get("shift_id", type=int)
            shift = db.session.get(WorkShift, shift_id)

            if shift is None:
                flash("Không tìm thấy ca làm!", "error")
                return redirect(url_for("shifts.index"))

            name = request.form.get("name", "").strip()
            start_value = request.form.get("start_time", "")
            end_value = request.form.get("end_time", "")

            if not name or not start_value or not end_value:
                flash("Vui lòng nhập đầy đủ thông tin!", "error")
                return redirect(url_for("shifts.index"))

            try:
                start_time = parse_time(start_value)
                end_time = parse_time(end_value)
            except ValueError:
                flash("Định dạng giờ không hợp lệ!", "error")
                return redirect(url_for("shifts.index"))

            if not validate_shift_time(start_time, end_time):
                flash("Giờ kết thúc phải sau giờ bắt đầu!", "error")
                return redirect(url_for("shifts.index"))

            duplicate = WorkShift.query.filter(
                WorkShift.name == name,
                WorkShift.id != shift.id
            ).first()

            if duplicate:
                flash("Tên ca làm đã được sử dụng!", "error")
                return redirect(url_for("shifts.index"))

            assignments = ShiftAssignment.query.filter_by(
                shift_id=shift.id
            ).all()

            for assignment in assignments:
                other_assignments = ShiftAssignment.query.filter(
                    ShiftAssignment.employee_id == assignment.employee_id,
                    ShiftAssignment.work_date == assignment.work_date,
                    ShiftAssignment.shift_id != shift.id
                ).all()

                for other in other_assignments:
                    other_shift = db.session.get(
                        WorkShift,
                        other.shift_id
                    )

                    if other_shift and has_time_overlap(
                        start_time,
                        end_time,
                        other_shift.start_time,
                        other_shift.end_time
                    ):
                        flash(
                            "Không thể sửa giờ ca vì sẽ trùng với lịch "
                            "đã phân công của nhân viên!",
                            "error"
                        )
                        return redirect(url_for("shifts.index"))

            shift.name = name
            shift.start_time = start_time
            shift.end_time = end_time

            db.session.commit()

            flash("Đã cập nhật ca làm!", "success")
            return redirect(url_for("shifts.index"))

        # Ngừng sử dụng ca
        elif action == "deactivate_shift":
            shift_id = request.form.get("shift_id", type=int)
            shift = db.session.get(WorkShift, shift_id)

            if shift is None:
                flash("Không tìm thấy ca làm!", "error")
            else:
                shift.active = False
                db.session.commit()
                flash(
                    "Đã ngừng sử dụng ca. Lịch phân công cũ vẫn được giữ!",
                    "success"
                )

            return redirect(url_for("shifts.index"))

        # Kích hoạt lại ca
        elif action == "activate_shift":
            shift_id = request.form.get("shift_id", type=int)
            shift = db.session.get(WorkShift, shift_id)

            if shift is None:
                flash("Không tìm thấy ca làm!", "error")
            else:
                shift.active = True
                db.session.commit()
                flash("Đã kích hoạt lại ca làm!", "success")

            return redirect(url_for("shifts.index"))

        # Đăng ký lịch làm việc theo tuần
        elif action == "assign_week":
            employee_id = request.form.get("employee_id", type=int)
            week_start_value = request.form.get("week_start", "")

            employee = db.session.get(Employee, employee_id)

            if employee is None or not employee.active:
                flash(
                    "Nhân viên không tồn tại hoặc đã nghỉ việc!",
                    "error"
                )
                return redirect(url_for("shifts.index"))

            week_start = get_week_start(week_start_value)
            week_days = get_week_days(week_start)

            active_shifts = {
                shift.id: shift
                for shift in WorkShift.query.filter_by(active=True).all()
            }

            new_schedule = {}

            for day in week_days:
                selected_ids = request.form.getlist(
                    "day_" + day.isoformat()
                )

                selected_ids = list(dict.fromkeys(
                    int(value)
                    for value in selected_ids
                    if value.isdigit()
                ))

                if len(selected_ids) > 2:
                    flash(
                        f"Ngày {day.strftime('%d/%m/%Y')} "
                        "không được đăng ký quá 2 ca!",
                        "error"
                    )
                    return redirect(url_for(
                        "shifts.index",
                        week=week_start.isoformat(),
                        employee=employee.id
                    ))

                selected_shifts = []

                for shift_id in selected_ids:
                    shift = active_shifts.get(shift_id)

                    if shift is None:
                        flash(
                            "Có ca không tồn tại hoặc đã ngừng sử dụng!",
                            "error"
                        )
                        return redirect(url_for(
                            "shifts.index",
                            week=week_start.isoformat(),
                            employee=employee.id
                        ))

                    selected_shifts.append(shift)

                if len(selected_shifts) == 2:
                    first, second = selected_shifts

                    if has_time_overlap(
                        first.start_time,
                        first.end_time,
                        second.start_time,
                        second.end_time
                    ):
                        flash(
                            f"Hai ca ngày {day.strftime('%d/%m/%Y')} "
                            "bị trùng giờ!",
                            "error"
                        )
                        return redirect(url_for(
                            "shifts.index",
                            week=week_start.isoformat(),
                            employee=employee.id
                        ))

                new_schedule[day] = selected_shifts

            try:
                for day, selected_shifts in new_schedule.items():
                    ShiftAssignment.query.filter_by(
                        employee_id=employee.id,
                        work_date=day
                    ).delete(synchronize_session=False)

                    for shift in selected_shifts:
                        db.session.add(
                            ShiftAssignment(
                                employee_id=employee.id,
                                shift_id=shift.id,
                                work_date=day
                            )
                        )

                db.session.commit()

                flash(
                    f"Đã lưu lịch làm việc tuần cho {employee.name}!",
                    "success"
                )

            except Exception:
                db.session.rollback()
                flash(
                    "Không thể lưu lịch phân ca. Vui lòng thử lại!",
                    "error"
                )

            return redirect(url_for(
                "shifts.index",
                week=week_start.isoformat(),
                employee=employee.id
            ))

        # Xóa một lịch phân công
        elif action == "delete_assignment":
            assignment_id = request.form.get("assignment_id", type=int)
            assignment = db.session.get(
                ShiftAssignment,
                assignment_id
            )

            if assignment is None:
                flash("Không tìm thấy lịch phân công!", "error")
            else:
                week_start = get_week_start(
                    assignment.work_date.isoformat()
                )

                db.session.delete(assignment)
                db.session.commit()

                flash("Đã xóa lịch phân công!", "success")

                return redirect(url_for(
                    "shifts.index",
                    week=week_start.isoformat()
                ))

            return redirect(url_for("shifts.index"))

    # Hiển thị trang quản lý ca
    week_start = get_week_start(request.args.get("week"))
    week_days = get_week_days(week_start)

    selected_employee_id = request.args.get("employee", type=int)

    employees = (
        Employee.query
        .filter_by(active=True)
        .order_by(Employee.name.asc())
        .all()
    )

    shifts = (
        WorkShift.query
        .order_by(WorkShift.start_time.asc())
        .all()
    )

    assignments = (
        ShiftAssignment.query
        .filter(
            ShiftAssignment.work_date >= week_start,
            ShiftAssignment.work_date <= week_days[-1]
        )
        .order_by(
            ShiftAssignment.work_date.asc(),
            ShiftAssignment.shift_id.asc()
        )
        .all()
    )

    assignment_map = {}

    for assignment in assignments:
        key = (
            assignment.employee_id,
            assignment.work_date
        )

        assignment_map.setdefault(key, []).append(assignment)

    selected_employee = db.session.get(
        Employee,
        selected_employee_id
    ) if selected_employee_id else None

    # Tính trạng thái cho từng lịch phân ca
    current_time = datetime.now()

    assignment_statuses = {
        assignment.id: get_assignment_status(
            assignment,
            current_time
        )
        for assignment in assignments
    }

    return render_template(
        "shifts.html",
        employees=employees,
        shifts=shifts,
        assignments=assignments,
        assignment_map=assignment_map,
        assignment_statuses=assignment_statuses,
        week_start=week_start,
        week_days=week_days,
        selected_employee=selected_employee,
        selected_employee_id=selected_employee_id,
    )

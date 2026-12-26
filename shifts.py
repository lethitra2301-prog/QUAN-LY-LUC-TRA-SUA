
from datetime import date, datetime, time, timedelta, timezone

from flask import (
    Blueprint,
    abort,
    render_template,
    request,
    redirect,
    session,
    url_for,
    flash,
)
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import joinedload

from extensions import db
from models import Employee, ShiftAttendance, ShiftAssignment, User, WorkShift, utc_now
from utils import admin_required, login_required


shifts_bp = Blueprint(
    "shifts",
    __name__,
    url_prefix="/shifts"
)

VIETNAM_TIMEZONE = timezone(timedelta(hours=7))
SHIFT_LATE_GRACE_MINUTES = 10
SHIFT_EARLY_CHECK_IN_MINUTES = 30


def _current_vietnam_time():
    return utc_now().replace(tzinfo=timezone.utc).astimezone(VIETNAM_TIMEZONE)


def _assignment_bounds_utc(assignment):
    start_local = datetime.combine(
        assignment.work_date,
        assignment.shift.start_time
    ).replace(tzinfo=VIETNAM_TIMEZONE)
    end_local = datetime.combine(
        assignment.work_date,
        assignment.shift.end_time
    ).replace(tzinfo=VIETNAM_TIMEZONE)
    return (
        start_local.astimezone(timezone.utc).replace(tzinfo=None),
        end_local.astimezone(timezone.utc).replace(tzinfo=None),
    )


def get_attendance_late_minutes(attendance):
    start_at, _ = _assignment_bounds_utc(attendance.assignment)
    delay_seconds = (attendance.check_in_at - start_at).total_seconds()
    return max(0, int(delay_seconds // 60))


def get_attendance_status(attendance):
    late_minutes = get_attendance_late_minutes(attendance)
    if attendance.check_out_at:
        return (
            f"Đã kết thúc ca · đi trễ {late_minutes} phút"
            if late_minutes > SHIFT_LATE_GRACE_MINUTES
            else "Đã kết thúc ca"
        )
    if late_minutes > SHIFT_LATE_GRACE_MINUTES:
        return f"Đi trễ {late_minutes} phút"
    return "Đúng giờ"


def to_vietnam_datetime(value):
    if value is None:
        return None
    return value.replace(tzinfo=timezone.utc).astimezone(VIETNAM_TIMEZONE)


def _current_employee():
    user_id = session.get("user_id")
    user = db.session.get(User, user_id) if user_id else None
    if user is None or not user.active:
        flash("Tài khoản không còn hoạt động. Vui lòng đăng nhập lại.", "error")
        return None

    employee = db.session.get(Employee, user.employee_id)
    if employee is None or not employee.active:
        flash(
            "Tài khoản chưa được liên kết với nhân viên đang làm việc.",
            "warning",
        )
        return None
    return employee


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

                if assignment.attendance:
                    flash(
                        "Không thể xóa lịch đã có dữ liệu chấm công.",
                        "error",
                    )
                else:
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
    attendance_map = {
        attendance.assignment_id: attendance
        for attendance in ShiftAttendance.query.filter(
            ShiftAttendance.assignment_id.in_(
                [assignment.id for assignment in assignments]
            )
        ).all()
    } if assignments else {}
    attendance_statuses = {
        assignment_id: get_attendance_status(attendance)
        for assignment_id, attendance in attendance_map.items()
    }

    return render_template(
        "shifts.html",
        employees=employees,
        shifts=shifts,
        assignments=assignments,
        assignment_map=assignment_map,
        assignment_statuses=assignment_statuses,
        attendance_map=attendance_map,
        attendance_statuses=attendance_statuses,
        week_start=week_start,
        week_days=week_days,
        selected_employee=selected_employee,
        selected_employee_id=selected_employee_id,
        to_vietnam_datetime=to_vietnam_datetime,
    )


@shifts_bp.route("/my-attendance", methods=["GET", "POST"])
@login_required
def my_attendance():
    employee = _current_employee()
    if employee is None:
        return redirect(url_for("index"))

    now_utc = utc_now()
    today = _current_vietnam_time().date()
    assignments = (
        ShiftAssignment.query.options(joinedload(ShiftAssignment.shift))
        .filter_by(employee_id=employee.id, work_date=today)
        .order_by(ShiftAssignment.shift_id.asc())
        .all()
    )
    attendance_map = {
        attendance.assignment_id: attendance
        for attendance in ShiftAttendance.query.filter(
            ShiftAttendance.assignment_id.in_(
                [assignment.id for assignment in assignments]
            )
        ).all()
    } if assignments else {}

    if request.method == "POST":
        action = request.form.get("action", "").strip()
        if action == "check_in":
            eligible_assignments = []
            for assignment in assignments:
                start_at, end_at = _assignment_bounds_utc(assignment)
                earliest_check_in = start_at - timedelta(
                    minutes=SHIFT_EARLY_CHECK_IN_MINUTES
                )
                if earliest_check_in <= now_utc < end_at:
                    eligible_assignments.append((start_at, assignment))

            if not eligible_assignments:
                flash(
                    "Chỉ có thể chấm công từ 30 phút trước đến khi ca kết thúc.",
                    "warning",
                )
                return redirect(url_for("shifts.my_attendance"))

            assignment = min(
                eligible_assignments,
                key=lambda item: abs((item[0] - now_utc).total_seconds())
            )[1]
            if assignment.id in attendance_map:
                flash("Ca này đã được chấm công vào.", "warning")
                return redirect(url_for("shifts.my_attendance"))

            attendance = ShiftAttendance(
                assignment=assignment,
                check_in_at=now_utc,
            )
            db.session.add(attendance)
            try:
                db.session.commit()
                flash("Đã ghi nhận giờ vào ca.", "success")
            except IntegrityError:
                db.session.rollback()
                flash("Ca này đã được chấm công vào.", "warning")
            return redirect(url_for("shifts.my_attendance"))

        if action == "check_out":
            attendance_id = request.form.get("attendance_id", type=int)
            attendance = (
                ShiftAttendance.query.join(ShiftAssignment)
                .filter(
                    ShiftAttendance.id == attendance_id,
                    ShiftAssignment.employee_id == employee.id,
                    ShiftAssignment.work_date == today,
                )
                .first()
            )
            if attendance is None:
                abort(404)
            if attendance.check_out_at:
                flash("Ca này đã được chấm công ra.", "warning")
                return redirect(url_for("shifts.my_attendance"))
            if now_utc < attendance.check_in_at:
                flash("Giờ ra ca không hợp lệ.", "danger")
                return redirect(url_for("shifts.my_attendance"))

            attendance.check_out_at = now_utc
            db.session.commit()
            flash("Đã ghi nhận giờ ra ca.", "success")
            return redirect(url_for("shifts.my_attendance"))

        flash("Thao tác chấm công không hợp lệ.", "danger")
        return redirect(url_for("shifts.my_attendance"))

    now_local = _current_vietnam_time()
    check_in_allowed = set()
    for assignment in assignments:
        start_at, end_at = _assignment_bounds_utc(assignment)
        if (
            assignment.id not in attendance_map
            and start_at - timedelta(minutes=SHIFT_EARLY_CHECK_IN_MINUTES)
            <= now_utc < end_at
        ):
            check_in_allowed.add(assignment.id)

    return render_template(
        "my_attendance.html",
        employee=employee,
        assignments=assignments,
        attendance_map=attendance_map,
        attendance_statuses={
            assignment_id: get_attendance_status(attendance)
            for assignment_id, attendance in attendance_map.items()
        },
        check_in_allowed=check_in_allowed,
        now_local=now_local,
        to_vietnam_datetime=to_vietnam_datetime,
        late_grace_minutes=SHIFT_LATE_GRACE_MINUTES,
    )

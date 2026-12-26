from datetime import datetime, time, timedelta, timezone

import shifts
from extensions import db
from models import Employee, ShiftAssignment, ShiftAttendance, User, WorkShift


def _create_staff_schedule(app, client, now_utc, shift_start=time(9, 0)):
    work_date = now_utc.replace(
        tzinfo=timezone.utc
    ).astimezone(shifts.VIETNAM_TIMEZONE).date()

    with app.app_context():
        employee = Employee(name="Nhân viên chấm công", active=True)
        user = User(
            username="attendance-staff",
            full_name="Nhân viên chấm công",
            role="staff",
            active=True,
            employee=employee,
        )
        user.set_password("test1234")
        work_shift = WorkShift(
            name="Ca chấm công",
            start_time=shift_start,
            end_time=time(12, 0),
        )
        assignment = ShiftAssignment(
            employee=employee,
            shift=work_shift,
            work_date=work_date,
        )
        db.session.add_all([employee, user, work_shift, assignment])
        db.session.commit()
        user_id = user.id
        assignment_id = assignment.id

    with client.session_transaction() as session:
        session.clear()
        session["user_id"] = user_id
        session["role"] = "staff"

    return assignment_id


def test_check_in_within_grace_period_is_on_time(
    app, client, monkeypatch
):
    now_utc = datetime(2026, 6, 8, 2, 10)
    assignment_id = _create_staff_schedule(app, client, now_utc)
    monkeypatch.setattr(shifts, "utc_now", lambda: now_utc)

    response = client.post(
        "/shifts/my-attendance",
        data={"action": "check_in"},
    )

    assert response.status_code == 302
    with app.app_context():
        attendance = ShiftAttendance.query.filter_by(
            assignment_id=assignment_id
        ).one()
        assert attendance.check_in_at == now_utc
        assert shifts.get_attendance_late_minutes(attendance) == 10
        assert shifts.get_attendance_status(attendance) == "Đúng giờ"


def test_check_in_after_grace_period_is_marked_late(
    app, client, monkeypatch
):
    now_utc = datetime(2026, 6, 8, 2, 11)
    assignment_id = _create_staff_schedule(app, client, now_utc)
    monkeypatch.setattr(shifts, "utc_now", lambda: now_utc)

    response = client.post(
        "/shifts/my-attendance",
        data={"action": "check_in"},
    )

    assert response.status_code == 302
    with app.app_context():
        attendance = ShiftAttendance.query.filter_by(
            assignment_id=assignment_id
        ).one()
        assert shifts.get_attendance_status(attendance) == "Đi trễ 11 phút"


def test_check_in_before_allowed_window_is_rejected(
    app, client, monkeypatch
):
    now_utc = datetime(2026, 6, 8, 1, 29)
    assignment_id = _create_staff_schedule(app, client, now_utc)
    monkeypatch.setattr(shifts, "utc_now", lambda: now_utc)

    response = client.post(
        "/shifts/my-attendance",
        data={"action": "check_in"},
    )

    assert response.status_code == 302
    with app.app_context():
        assert ShiftAttendance.query.filter_by(
            assignment_id=assignment_id
        ).count() == 0


def test_my_attendance_page_shows_assigned_shift(
    app, client, monkeypatch
):
    now_utc = datetime(2026, 6, 8, 2, 0)
    _create_staff_schedule(app, client, now_utc)
    monkeypatch.setattr(shifts, "utc_now", lambda: now_utc)

    response = client.get("/shifts/my-attendance")

    assert response.status_code == 200
    assert "Ca chấm công".encode() in response.data


def test_admin_schedule_displays_attendance_column(
    app, client, login_admin
):
    login_admin()
    work_date = datetime.now().date()

    with app.app_context():
        employee = Employee(name="Nhân viên lịch", active=True)
        work_shift = WorkShift(
            name="Ca lịch hiển thị",
            start_time=time(9, 0),
            end_time=time(12, 0),
        )
        db.session.add_all([employee, work_shift])
        db.session.flush()
        assignment = ShiftAssignment(
            employee=employee,
            shift=work_shift,
            work_date=work_date,
        )
        db.session.add(assignment)
        db.session.commit()
        employee_id = employee.id

    response = client.get(
        "/shifts/",
        query_string={
            "week": (
                work_date - timedelta(days=work_date.weekday())
            ).isoformat(),
            "employee": employee_id,
        },
    )

    assert response.status_code == 200
    assert "Điểm danh".encode() in response.data


def test_staff_cannot_check_out_another_employee_attendance(
    app, client, monkeypatch
):
    first_now = datetime(2026, 6, 8, 2, 0)
    assignment_id = _create_staff_schedule(app, client, first_now)
    monkeypatch.setattr(shifts, "utc_now", lambda: first_now)
    client.post("/shifts/my-attendance", data={"action": "check_in"})

    with app.app_context():
        attendance = ShiftAttendance.query.filter_by(
            assignment_id=assignment_id
        ).one()
        attendance_id = attendance.id
        other_employee = Employee(name="Nhân viên khác", active=True)
        other_user = User(
            username="other-attendance-staff",
            full_name="Nhân viên khác",
            role="staff",
            active=True,
            employee=other_employee,
        )
        other_user.set_password("test1234")
        db.session.add_all([other_employee, other_user])
        db.session.commit()
        other_user_id = other_user.id

    with client.session_transaction() as session:
        session["user_id"] = other_user_id
    monkeypatch.setattr(
        shifts,
        "utc_now",
        lambda: first_now + timedelta(hours=2),
    )

    response = client.post(
        "/shifts/my-attendance",
        data={
            "action": "check_out",
            "attendance_id": attendance_id,
        },
    )

    assert response.status_code == 404
    with app.app_context():
        assert db.session.get(
            ShiftAttendance, attendance_id
        ).check_out_at is None

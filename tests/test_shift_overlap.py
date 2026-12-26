from datetime import date, time, timedelta

from extensions import db
from models import Employee, ShiftAssignment, WorkShift
from shifts import has_time_overlap, validate_shift_time


def test_shift_overlap_uses_half_open_time_ranges():
    assert has_time_overlap(
        time(9, 0), time(12, 0), time(11, 30), time(14, 0)
    )
    assert not has_time_overlap(
        time(9, 0), time(12, 0), time(12, 0), time(14, 0)
    )
    assert not has_time_overlap(
        time(9, 0), time(12, 0), time(7, 0), time(9, 0)
    )


def test_shift_time_must_have_positive_duration():
    assert validate_shift_time(time(9, 0), time(17, 0))
    assert not validate_shift_time(time(9, 0), time(9, 0))
    assert not validate_shift_time(time(22, 0), time(6, 0))


def test_assign_week_rejects_overlapping_shifts(app, client, login_admin):
    login_admin()
    work_date = date.today() + timedelta(days=7)

    with app.app_context():
        employee = Employee(name="Nhân viên thử nghiệm", active=True)
        first = WorkShift(
            name="Ca kiểm thử 1",
            start_time=time(9, 0),
            end_time=time(13, 0),
        )
        second = WorkShift(
            name="Ca kiểm thử 2",
            start_time=time(12, 0),
            end_time=time(16, 0),
        )
        db.session.add_all([employee, first, second])
        db.session.commit()
        employee_id = employee.id
        first_id = first.id
        second_id = second.id

    response = client.post(
        "/shifts/",
        data={
            "action": "assign_week",
            "employee_id": employee_id,
            "week_start": (
                work_date - timedelta(days=work_date.weekday())
            ).isoformat(),
            f"day_{work_date.isoformat()}": [first_id, second_id],
        },
    )

    assert response.status_code == 302
    with app.app_context():
        assert ShiftAssignment.query.filter_by(
            employee_id=employee_id,
            work_date=work_date,
        ).count() == 0


def test_assign_week_allows_adjacent_shifts(app, client, login_admin):
    login_admin()
    work_date = date.today() + timedelta(days=7)

    with app.app_context():
        employee = Employee(name="Nhân viên thử nghiệm", active=True)
        first = WorkShift(
            name="Ca liền kề 1",
            start_time=time(9, 0),
            end_time=time(12, 0),
        )
        second = WorkShift(
            name="Ca liền kề 2",
            start_time=time(12, 0),
            end_time=time(16, 0),
        )
        db.session.add_all([employee, first, second])
        db.session.commit()
        employee_id = employee.id
        shift_ids = [first.id, second.id]

    response = client.post(
        "/shifts/",
        data={
            "action": "assign_week",
            "employee_id": employee_id,
            "week_start": (
                work_date - timedelta(days=work_date.weekday())
            ).isoformat(),
            f"day_{work_date.isoformat()}": shift_ids,
        },
    )

    assert response.status_code == 302
    with app.app_context():
        assert ShiftAssignment.query.filter_by(
            employee_id=employee_id,
            work_date=work_date,
        ).count() == 2

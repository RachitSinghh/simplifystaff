from datetime import UTC, date, datetime, time

import pytest
from fastapi.testclient import TestClient

from app.core.security import create_access_token
from app.db.session import SessionLocal
from app.main import app
from app.models import (
    AttendanceRecord,
    Company,
    Employee,
    Kpi,
    KpiProgressEntry,
    Location,
    Shift,
    Target,
)
from app.models.enums import AttendanceStatus, EmployeeRole, KpiDirection, ShiftStatus

client = TestClient(app)


@pytest.fixture
def seeded_dashboard_data():
    db = SessionLocal()
    now = datetime.now(UTC)
    company = Company(name="Dashboard Test Co", sector="restaurant")
    db.add(company)
    db.flush()

    location_a = Location(company_id=company.id, name="Branch A", address="A St", timezone="UTC")
    location_b = Location(company_id=company.id, name="Branch B", address="B St", timezone="UTC")
    db.add_all([location_a, location_b])
    db.flush()

    owner = Employee(
        company_id=company.id,
        employee_code="EMP-DASH-OWNER",
        first_name="Owner",
        last_name="O",
        phone="+10000000160",
        role=EmployeeRole.owner,
        start_date=date(2026, 1, 1),
    )
    manager_a = Employee(
        company_id=company.id,
        location_id=location_a.id,
        employee_code="EMP-DASH-MGR-A",
        first_name="Manager",
        last_name="A",
        phone="+10000000161",
        role=EmployeeRole.branch_manager,
        start_date=date(2026, 1, 1),
    )
    staff_a1 = Employee(
        company_id=company.id,
        location_id=location_a.id,
        employee_code="EMP-DASH-A1",
        first_name="Staff",
        last_name="A1",
        phone="+10000000162",
        role=EmployeeRole.staff,
        start_date=date(2026, 1, 1),
    )
    staff_a2 = Employee(
        company_id=company.id,
        location_id=location_a.id,
        employee_code="EMP-DASH-A2",
        first_name="Staff",
        last_name="A2",
        phone="+10000000163",
        role=EmployeeRole.staff,
        start_date=date(2026, 1, 1),
    )
    staff_b1 = Employee(
        company_id=company.id,
        location_id=location_b.id,
        employee_code="EMP-DASH-B1",
        first_name="Staff",
        last_name="B1",
        phone="+10000000164",
        role=EmployeeRole.staff,
        start_date=date(2026, 1, 1),
    )
    db.add_all([owner, manager_a, staff_a1, staff_a2, staff_b1])
    db.flush()

    shift_a1 = Shift(
        company_id=company.id,
        location_id=location_a.id,
        employee_id=staff_a1.id,
        shift_date=now.date(),
        start_time=time(9, 0),
        end_time=time(17, 0),
        status=ShiftStatus.published,
        created_by=manager_a.id,
    )
    shift_a2 = Shift(
        company_id=company.id,
        location_id=location_a.id,
        employee_id=staff_a2.id,
        shift_date=now.date(),
        start_time=time(9, 0),
        end_time=time(17, 0),
        status=ShiftStatus.published,
        created_by=manager_a.id,
    )
    db.add_all([shift_a1, shift_a2])
    db.flush()

    attendance_a1 = AttendanceRecord(
        company_id=company.id,
        employee_id=staff_a1.id,
        shift_id=shift_a1.id,
        clock_in_at=now,
        status=AttendanceStatus.on_time,
        minutes_late=0,
    )
    attendance_a2 = AttendanceRecord(
        company_id=company.id,
        employee_id=staff_a2.id,
        shift_id=shift_a2.id,
        clock_in_at=now,
        status=AttendanceStatus.late,
        minutes_late=15,
    )
    db.add_all([attendance_a1, attendance_a2])

    kpi = Kpi(
        company_id=company.id,
        name="On-time attendance",
        unit="%",
        direction=KpiDirection.higher_is_better,
    )
    db.add(kpi)
    db.flush()

    target_with_data = Target(
        company_id=company.id,
        employee_id=staff_a1.id,
        kpi_id=kpi.id,
        target_value=90,
        period_start=date(2026, 2, 1),
        period_end=date(2026, 2, 28),
        assigned_by=manager_a.id,
    )
    target_without_data = Target(
        company_id=company.id,
        employee_id=staff_a2.id,
        kpi_id=kpi.id,
        target_value=90,
        period_start=date(2026, 2, 1),
        period_end=date(2026, 2, 28),
        assigned_by=manager_a.id,
    )
    db.add_all([target_with_data, target_without_data])
    db.flush()

    progress_entry = KpiProgressEntry(
        company_id=company.id,
        target_id=target_with_data.id,
        value=95,
        recorded_at=now,
        recorded_by=manager_a.id,
    )
    db.add(progress_entry)
    db.commit()

    yield {
        "company": company,
        "location_a": location_a,
        "location_b": location_b,
        "owner": owner,
        "manager_a": manager_a,
    }

    db.query(KpiProgressEntry).filter(KpiProgressEntry.company_id == company.id).delete(
        synchronize_session=False
    )
    db.commit()
    db.query(Target).filter(Target.company_id == company.id).delete(synchronize_session=False)
    db.commit()
    db.query(Kpi).filter(Kpi.id == kpi.id).delete(synchronize_session=False)
    db.commit()
    db.query(AttendanceRecord).filter(AttendanceRecord.company_id == company.id).delete(
        synchronize_session=False
    )
    db.commit()
    db.query(Shift).filter(Shift.company_id == company.id).delete(synchronize_session=False)
    db.commit()
    db.delete(owner)
    db.delete(manager_a)
    db.delete(staff_a1)
    db.delete(staff_a2)
    db.delete(staff_b1)
    db.commit()
    db.query(Location).filter(Location.id.in_([location_a.id, location_b.id])).delete(
        synchronize_session=False
    )
    db.commit()
    db.delete(company)
    db.commit()
    db.close()


def auth_headers(employee_id):
    return {"Authorization": f"Bearer {create_access_token(str(employee_id))}"}


def test_owner_sees_both_branches_with_correct_numbers(seeded_dashboard_data):
    response = client.get(
        "/api/v1/dashboard", headers=auth_headers(seeded_dashboard_data["owner"].id)
    )

    assert response.status_code == 200
    branches = {row["location_name"]: row for row in response.json()["branches"]}

    assert set(branches.keys()) == {"Branch A", "Branch B"}

    branch_a = branches["Branch A"]
    assert branch_a["headcount"] == 3
    assert branch_a["attendance_rate"] == 0.5
    assert branch_a["late_arrivals_this_week"] == 1
    assert branch_a["kpi_status"] == {"on_track": 1, "at_risk": 0, "off_track": 0, "no_data": 1}

    branch_b = branches["Branch B"]
    assert branch_b["headcount"] == 1
    assert branch_b["attendance_rate"] is None
    assert branch_b["late_arrivals_this_week"] == 0
    assert branch_b["kpi_status"] == {"on_track": 0, "at_risk": 0, "off_track": 0, "no_data": 0}


def test_manager_sees_only_own_branch(seeded_dashboard_data):
    response = client.get(
        "/api/v1/dashboard", headers=auth_headers(seeded_dashboard_data["manager_a"].id)
    )

    assert response.status_code == 200
    branches = response.json()["branches"]
    assert len(branches) == 1
    assert branches[0]["location_name"] == "Branch A"

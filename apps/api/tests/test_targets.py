from datetime import date

import pytest
from fastapi.testclient import TestClient

from app.core.security import create_access_token
from app.db.session import SessionLocal
from app.main import app
from app.models import Company, Employee, Kpi, KpiProgressEntry, Location, Target
from app.models.enums import EmployeeRole, KpiDirection

client = TestClient(app)


@pytest.fixture
def two_branch_company_with_kpis():
    db = SessionLocal()
    company = Company(name="Targets Test Co", sector="restaurant")
    db.add(company)
    db.flush()

    location_a = Location(company_id=company.id, name="Branch A", address="A St", timezone="UTC")
    location_b = Location(company_id=company.id, name="Branch B", address="B St", timezone="UTC")
    db.add_all([location_a, location_b])
    db.flush()

    manager_a = Employee(
        company_id=company.id,
        location_id=location_a.id,
        employee_code="EMP-TGT-MGR-A",
        first_name="Manager",
        last_name="A",
        phone="+10000000150",
        role=EmployeeRole.branch_manager,
        start_date=date(2026, 1, 1),
    )
    staff_a = Employee(
        company_id=company.id,
        location_id=location_a.id,
        employee_code="EMP-TGT-STAFF-A",
        first_name="Staff",
        last_name="A",
        phone="+10000000151",
        role=EmployeeRole.staff,
        start_date=date(2026, 1, 1),
    )
    staff_b = Employee(
        company_id=company.id,
        location_id=location_b.id,
        employee_code="EMP-TGT-STAFF-B",
        first_name="Staff",
        last_name="B",
        phone="+10000000152",
        role=EmployeeRole.staff,
        start_date=date(2026, 1, 1),
    )
    db.add_all([manager_a, staff_a, staff_b])
    db.flush()

    active_kpi = Kpi(
        company_id=company.id,
        name="On-time attendance",
        unit="%",
        direction=KpiDirection.higher_is_better,
    )
    retired_kpi = Kpi(
        company_id=company.id,
        name="Retired KPI",
        unit="%",
        direction=KpiDirection.higher_is_better,
        is_active=False,
    )
    db.add_all([active_kpi, retired_kpi])
    db.commit()

    yield {
        "company": company,
        "manager_a": manager_a,
        "staff_a": staff_a,
        "staff_b": staff_b,
        "active_kpi": active_kpi,
        "retired_kpi": retired_kpi,
    }

    db.query(KpiProgressEntry).filter(KpiProgressEntry.company_id == company.id).delete(
        synchronize_session=False
    )
    db.commit()
    db.query(Target).filter(Target.company_id == company.id).delete(synchronize_session=False)
    db.commit()
    db.query(Kpi).filter(Kpi.id.in_([active_kpi.id, retired_kpi.id])).delete(
        synchronize_session=False
    )
    db.commit()
    db.delete(manager_a)
    db.delete(staff_a)
    db.delete(staff_b)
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


def test_manager_assigns_target_to_own_branch_staff(two_branch_company_with_kpis):
    response = client.post(
        "/api/v1/targets",
        headers=auth_headers(two_branch_company_with_kpis["manager_a"].id),
        json={
            "employee_id": str(two_branch_company_with_kpis["staff_a"].id),
            "kpi_id": str(two_branch_company_with_kpis["active_kpi"].id),
            "target_value": "95",
            "period_start": "2026-02-01",
            "period_end": "2026-02-28",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["assigned_by"] == str(two_branch_company_with_kpis["manager_a"].id)
    assert body["current_value"] is None
    assert body["progress_state"] is None


def test_manager_cannot_assign_to_another_branch_staff(two_branch_company_with_kpis):
    response = client.post(
        "/api/v1/targets",
        headers=auth_headers(two_branch_company_with_kpis["manager_a"].id),
        json={
            "employee_id": str(two_branch_company_with_kpis["staff_b"].id),
            "kpi_id": str(two_branch_company_with_kpis["active_kpi"].id),
            "target_value": "95",
            "period_start": "2026-02-01",
            "period_end": "2026-02-28",
        },
    )

    assert response.status_code == 403


def test_assigning_against_retired_kpi_is_rejected(two_branch_company_with_kpis):
    response = client.post(
        "/api/v1/targets",
        headers=auth_headers(two_branch_company_with_kpis["manager_a"].id),
        json={
            "employee_id": str(two_branch_company_with_kpis["staff_a"].id),
            "kpi_id": str(two_branch_company_with_kpis["retired_kpi"].id),
            "target_value": "95",
            "period_start": "2026-02-01",
            "period_end": "2026-02-28",
        },
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "That KPI is no longer available."


def test_progress_state_reflects_latest_entry_not_stale(two_branch_company_with_kpis):
    headers = auth_headers(two_branch_company_with_kpis["manager_a"].id)
    create_response = client.post(
        "/api/v1/targets",
        headers=headers,
        json={
            "employee_id": str(two_branch_company_with_kpis["staff_a"].id),
            "kpi_id": str(two_branch_company_with_kpis["active_kpi"].id),
            "target_value": "95",
            "period_start": "2026-02-01",
            "period_end": "2026-02-28",
        },
    )
    target_id = create_response.json()["id"]

    client.post(
        f"/api/v1/targets/{target_id}/progress-entries", headers=headers, json={"value": "40"}
    )
    first_read = client.get(f"/api/v1/targets/{target_id}", headers=headers).json()
    assert first_read["progress_state"] == "off_track"

    client.post(
        f"/api/v1/targets/{target_id}/progress-entries", headers=headers, json={"value": "96"}
    )
    second_read = client.get(f"/api/v1/targets/{target_id}", headers=headers).json()
    assert second_read["progress_state"] == "on_track"
    assert second_read["current_value"] == "96"


def test_staff_sees_only_own_targets(two_branch_company_with_kpis):
    headers = auth_headers(two_branch_company_with_kpis["manager_a"].id)
    client.post(
        "/api/v1/targets",
        headers=headers,
        json={
            "employee_id": str(two_branch_company_with_kpis["staff_a"].id),
            "kpi_id": str(two_branch_company_with_kpis["active_kpi"].id),
            "target_value": "95",
            "period_start": "2026-02-01",
            "period_end": "2026-02-28",
        },
    )

    response = client.get(
        "/api/v1/targets",
        headers=auth_headers(two_branch_company_with_kpis["staff_a"].id),
    )

    assert response.status_code == 200
    employee_ids = {row["employee_id"] for row in response.json()}
    assert employee_ids == {str(two_branch_company_with_kpis["staff_a"].id)}

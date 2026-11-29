from datetime import date

import pytest
from fastapi.testclient import TestClient

from app.core.security import create_access_token
from app.db.session import SessionLocal
from app.main import app
from app.models import Company, Employee, Kpi
from app.models.enums import EmployeeRole, KpiDirection

client = TestClient(app)


@pytest.fixture
def company_with_employees():
    db = SessionLocal()
    company = Company(name="KPI Test Co", sector="restaurant")
    db.add(company)
    db.flush()

    owner = Employee(
        company_id=company.id,
        employee_code="EMP-KPI-OWNER",
        first_name="Owner",
        last_name="O",
        phone="+10000000140",
        role=EmployeeRole.owner,
        start_date=date(2026, 1, 1),
    )
    staff = Employee(
        company_id=company.id,
        employee_code="EMP-KPI-STAFF",
        first_name="Staff",
        last_name="S",
        phone="+10000000141",
        role=EmployeeRole.staff,
        start_date=date(2026, 1, 1),
    )
    db.add_all([owner, staff])
    db.commit()

    yield {"company": company, "owner": owner, "staff": staff}

    db.delete(owner)
    db.delete(staff)
    db.commit()
    db.delete(company)
    db.commit()
    db.close()


def auth_headers(employee_id):
    return {"Authorization": f"Bearer {create_access_token(str(employee_id))}"}


def test_owner_can_create_kpi(company_with_employees):
    response = client.post(
        "/api/v1/kpis",
        headers=auth_headers(company_with_employees["owner"].id),
        json={"name": "On-time attendance", "unit": "%", "direction": "higher_is_better"},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["is_active"] is True

    db = SessionLocal()
    db.query(Kpi).filter(Kpi.id == body["id"]).delete(synchronize_session=False)
    db.commit()
    db.close()


def test_staff_cannot_create_kpi(company_with_employees):
    response = client.post(
        "/api/v1/kpis",
        headers=auth_headers(company_with_employees["staff"].id),
        json={"name": "Food waste", "unit": "kg", "direction": "lower_is_better"},
    )

    assert response.status_code == 403


def test_owner_can_retire_kpi(company_with_employees):
    db = SessionLocal()
    kpi = Kpi(
        company_id=company_with_employees["company"].id,
        name="Upsell rate",
        unit="%",
        direction=KpiDirection.higher_is_better,
    )
    db.add(kpi)
    db.commit()
    kpi_id = kpi.id
    db.close()

    response = client.patch(
        f"/api/v1/kpis/{kpi_id}",
        headers=auth_headers(company_with_employees["owner"].id),
        json={"is_active": False},
    )

    assert response.status_code == 200
    assert response.json()["is_active"] is False

    db = SessionLocal()
    db.query(Kpi).filter(Kpi.id == kpi_id).delete(synchronize_session=False)
    db.commit()
    db.close()

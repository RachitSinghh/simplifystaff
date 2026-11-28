from datetime import date

import pytest
from fastapi.testclient import TestClient

from app.core.security import create_access_token
from app.db.session import SessionLocal
from app.main import app
from app.models import Company, Employee, Location
from app.models.enums import EmployeeRole

client = TestClient(app)


@pytest.fixture
def two_branch_company():
    db = SessionLocal()
    company = Company(name="Photo Test Co", sector="restaurant")
    db.add(company)
    db.flush()

    location_a = Location(company_id=company.id, name="Branch A", address="A St", timezone="UTC")
    location_b = Location(company_id=company.id, name="Branch B", address="B St", timezone="UTC")
    db.add_all([location_a, location_b])
    db.flush()

    manager_a = Employee(
        company_id=company.id,
        location_id=location_a.id,
        employee_code="EMP-PH-MGR-A",
        first_name="Manager",
        last_name="A",
        phone="+10000000170",
        role=EmployeeRole.branch_manager,
        start_date=date(2026, 1, 1),
    )
    staff_a = Employee(
        company_id=company.id,
        location_id=location_a.id,
        employee_code="EMP-PH-STAFF-A",
        first_name="Staff",
        last_name="A",
        phone="+10000000171",
        role=EmployeeRole.staff,
        start_date=date(2026, 1, 1),
    )
    staff_b = Employee(
        company_id=company.id,
        location_id=location_b.id,
        employee_code="EMP-PH-STAFF-B",
        first_name="Staff",
        last_name="B",
        phone="+10000000172",
        role=EmployeeRole.staff,
        start_date=date(2026, 1, 1),
    )
    db.add_all([manager_a, staff_a, staff_b])
    db.commit()

    yield {
        "company": company,
        "manager_a": manager_a,
        "staff_a": staff_a,
        "staff_b": staff_b,
    }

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


def test_staff_can_presign_own_photo(two_branch_company):
    staff_a = two_branch_company["staff_a"]
    response = client.post(
        f"/api/v1/employees/{staff_a.id}/photo/presign",
        headers=auth_headers(staff_a.id),
        json={"content_type": "image/jpeg"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["upload_url"].startswith("https://")
    assert body["object_key"].startswith(f"employee-photos/{two_branch_company['company'].id}/")


def test_staff_cannot_presign_coworkers_photo(two_branch_company):
    response = client.post(
        f"/api/v1/employees/{two_branch_company['staff_b'].id}/photo/presign",
        headers=auth_headers(two_branch_company["staff_a"].id),
        json={"content_type": "image/jpeg"},
    )

    assert response.status_code == 403


def test_manager_can_presign_for_own_branch_staff(two_branch_company):
    response = client.post(
        f"/api/v1/employees/{two_branch_company['staff_a'].id}/photo/presign",
        headers=auth_headers(two_branch_company["manager_a"].id),
        json={"content_type": "image/png"},
    )

    assert response.status_code == 200
    assert response.json()["object_key"].endswith(".png")


def test_manager_cannot_presign_for_another_branch_staff(two_branch_company):
    response = client.post(
        f"/api/v1/employees/{two_branch_company['staff_b'].id}/photo/presign",
        headers=auth_headers(two_branch_company["manager_a"].id),
        json={"content_type": "image/jpeg"},
    )

    assert response.status_code == 403


def test_patch_then_get_returns_a_presigned_display_url(two_branch_company):
    staff_a = two_branch_company["staff_a"]
    headers = auth_headers(staff_a.id)

    presign_response = client.post(
        f"/api/v1/employees/{staff_a.id}/photo/presign",
        headers=headers,
        json={"content_type": "image/jpeg"},
    )
    object_key = presign_response.json()["object_key"]

    patch_response = client.patch(
        f"/api/v1/employees/{staff_a.id}", headers=headers, json={"photo_url": object_key}
    )
    assert patch_response.status_code == 200

    get_response = client.get(f"/api/v1/employees/{staff_a.id}", headers=headers)
    photo_url = get_response.json()["photo_url"]
    assert photo_url.startswith("https://")
    assert "X-Amz-Signature" in photo_url
    assert photo_url != object_key

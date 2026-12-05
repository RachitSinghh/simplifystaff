import re
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.deps import FORBIDDEN_MESSAGE
from app.core.security import create_access_token
from app.db.session import SessionLocal
from app.main import app
from app.models import Company, Employee, Location
from app.models.enums import EmployeeRole

client = TestClient(app)

ROLES_TS = Path(__file__).resolve().parents[2] / "web" / "lib" / "roles.ts"
ROLE_RANK = ["staff", "shift_supervisor", "branch_manager", "owner"]

GATED_ROUTE_ENDPOINTS = {
    "/today": ("GET", "/api/v1/shifts"),
    "/attendance": ("GET", "/api/v1/attendance"),
    "/my-team": ("POST", "/api/v1/employees"),
    "/schedule": ("POST", "/api/v1/shifts"),
    "/targets": ("POST", "/api/v1/targets"),
    "/team-dashboard": ("GET", "/api/v1/dashboard"),
    "/people": ("POST", "/api/v1/employees"),
    "/locations": ("POST", "/api/v1/locations"),
    "/kpi-library": ("POST", "/api/v1/kpis"),
}
ROUTES_WITHOUT_API_YET = {"/reports"}
ROUTES_SCOPED_INSTEAD_OF_FORBIDDEN = {"/people": {"branch_manager"}}


def gated_nav_items():
    source = ROLES_TS.read_text()
    items = re.findall(r'href: "([^"]+)",[^}]*?minRole: "(\w+)"', source)
    return {href: min_role for href, min_role in items if min_role != "staff"}


def roles_hidden_from(href):
    min_role = gated_nav_items()[href]
    hidden = ROLE_RANK[: ROLE_RANK.index(min_role)]
    return [role for role in hidden if role not in ROUTES_SCOPED_INSTEAD_OF_FORBIDDEN.get(href, set())]


@pytest.fixture(scope="module")
def employees_by_role():
    db = SessionLocal()
    company = Company(name="Role Map Co", sector="restaurant")
    db.add(company)
    db.flush()
    location = Location(company_id=company.id, name="Main", address="Main St", timezone="UTC")
    db.add(location)
    db.flush()
    employees = {
        role: Employee(
            company_id=company.id,
            location_id=None if role == "owner" else location.id,
            employee_code=f"EMP-ROLEMAP-{index}",
            first_name=role,
            last_name="R",
            phone=f"+1000000025{index}",
            role=EmployeeRole(role),
            start_date=date(2026, 1, 1),
        )
        for index, role in enumerate(ROLE_RANK)
    }
    db.add_all(employees.values())
    db.commit()

    yield {role: employee.id for role, employee in employees.items()}

    for employee in employees.values():
        db.delete(employee)
    db.commit()
    db.delete(location)
    db.commit()
    db.delete(company)
    db.commit()
    db.close()


def test_every_gated_nav_item_has_a_server_endpoint_mapped():
    assert set(gated_nav_items()) == set(GATED_ROUTE_ENDPOINTS) | ROUTES_WITHOUT_API_YET


@pytest.mark.parametrize("href", sorted(GATED_ROUTE_ENDPOINTS))
def test_roles_the_ui_hides_a_route_from_get_403_from_its_api(href, employees_by_role):
    method, path = GATED_ROUTE_ENDPOINTS[href]
    for role in roles_hidden_from(href):
        token = create_access_token(str(employees_by_role[role]))
        response = client.request(method, path, headers={"Authorization": f"Bearer {token}"}, json={})
        assert response.status_code == 403, f"{role} -> {method} {path} for {href}"
        assert response.json()["detail"] == FORBIDDEN_MESSAGE

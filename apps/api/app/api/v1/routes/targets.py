import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import (
    get_current_company,
    get_current_employee,
    get_db,
    require_role,
)
from app.models import Employee, Kpi, KpiProgressEntry, Target
from app.models.enums import EmployeeRole
from app.schemas.target import (
    ProgressEntryCreate,
    ProgressEntryOut,
    TargetCreate,
    TargetOut,
)
from app.services.kpi_service import compute_progress_state

router = APIRouter(prefix="/targets", tags=["targets"])

TARGET_NOT_FOUND_MESSAGE = "Target not found."
EMPLOYEE_NOT_FOUND_MESSAGE = "Employee not found."
KPI_NOT_FOUND_MESSAGE = "KPI not found."
RETIRED_KPI_MESSAGE = "That KPI is no longer available."
FORBIDDEN_MESSAGE = "You don't have access to do that."


def _can_assign_to(actor: Employee, target_employee: Employee) -> bool:
    if actor.role == EmployeeRole.owner:
        return True
    if actor.role == EmployeeRole.branch_manager:
        return actor.location_id == target_employee.location_id
    return False


def _can_view(actor: Employee, target: Target, target_employee: Employee) -> bool:
    return (
        actor.role == EmployeeRole.owner
        or actor.id == target.employee_id
        or (actor.role != EmployeeRole.staff and actor.location_id == target_employee.location_id)
    )


def _serialize(db: Session, target: Target) -> TargetOut:
    latest_entry = db.scalars(
        select(KpiProgressEntry)
        .where(KpiProgressEntry.target_id == target.id)
        .order_by(KpiProgressEntry.recorded_at.desc())
    ).first()

    current_value = None
    progress_state = None
    if latest_entry is not None:
        kpi = db.get(Kpi, target.kpi_id)
        current_value = latest_entry.value
        progress_state = compute_progress_state(kpi.direction, current_value, target.target_value)

    return TargetOut(
        id=target.id,
        employee_id=target.employee_id,
        kpi_id=target.kpi_id,
        target_value=target.target_value,
        period_start=target.period_start,
        period_end=target.period_end,
        assigned_by=target.assigned_by,
        created_at=target.created_at,
        current_value=current_value,
        progress_state=progress_state,
    )


@router.get("", response_model=list[TargetOut])
def list_targets(
    company_id: uuid.UUID = Depends(get_current_company),
    actor: Employee = Depends(get_current_employee),
    db: Session = Depends(get_db),
) -> list[TargetOut]:
    query = (
        select(Target)
        .join(Employee, Target.employee_id == Employee.id)
        .where(Target.company_id == company_id)
    )
    if actor.role == EmployeeRole.staff:
        query = query.where(Target.employee_id == actor.id)
    elif actor.role != EmployeeRole.owner:
        query = query.where(Employee.location_id == actor.location_id)

    targets = db.scalars(query).all()
    return [_serialize(db, target) for target in targets]


@router.post("", response_model=TargetOut, status_code=status.HTTP_201_CREATED)
def create_target(
    payload: TargetCreate,
    company_id: uuid.UUID = Depends(get_current_company),
    actor: Employee = Depends(require_role(EmployeeRole.owner, EmployeeRole.branch_manager)),
    db: Session = Depends(get_db),
) -> TargetOut:
    target_employee = db.get(Employee, payload.employee_id)
    if target_employee is None or target_employee.company_id != company_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, EMPLOYEE_NOT_FOUND_MESSAGE)

    if not _can_assign_to(actor, target_employee):
        raise HTTPException(status.HTTP_403_FORBIDDEN, FORBIDDEN_MESSAGE)

    kpi = db.get(Kpi, payload.kpi_id)
    if kpi is None or kpi.company_id != company_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, KPI_NOT_FOUND_MESSAGE)
    if not kpi.is_active:
        raise HTTPException(status.HTTP_409_CONFLICT, RETIRED_KPI_MESSAGE)

    target = Target(company_id=company_id, assigned_by=actor.id, **payload.model_dump())
    db.add(target)
    db.commit()
    return _serialize(db, target)


@router.post(
    "/{target_id}/progress-entries",
    response_model=ProgressEntryOut,
    status_code=status.HTTP_201_CREATED,
)
def add_progress_entry(
    target_id: uuid.UUID,
    payload: ProgressEntryCreate,
    company_id: uuid.UUID = Depends(get_current_company),
    actor: Employee = Depends(require_role(EmployeeRole.owner, EmployeeRole.branch_manager)),
    db: Session = Depends(get_db),
) -> KpiProgressEntry:
    target = db.get(Target, target_id)
    if target is None or target.company_id != company_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, TARGET_NOT_FOUND_MESSAGE)

    target_employee = db.get(Employee, target.employee_id)
    if not _can_assign_to(actor, target_employee):
        raise HTTPException(status.HTTP_403_FORBIDDEN, FORBIDDEN_MESSAGE)

    entry = KpiProgressEntry(
        company_id=company_id,
        target_id=target_id,
        value=payload.value,
        recorded_at=datetime.now(UTC),
        recorded_by=actor.id,
    )
    db.add(entry)
    db.commit()
    return entry


@router.get("/{target_id}", response_model=TargetOut)
def get_target(
    target_id: uuid.UUID,
    company_id: uuid.UUID = Depends(get_current_company),
    actor: Employee = Depends(get_current_employee),
    db: Session = Depends(get_db),
) -> TargetOut:
    target = db.get(Target, target_id)
    if target is None or target.company_id != company_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, TARGET_NOT_FOUND_MESSAGE)

    target_employee = db.get(Employee, target.employee_id)
    if not _can_view(actor, target, target_employee):
        raise HTTPException(status.HTTP_404_NOT_FOUND, TARGET_NOT_FOUND_MESSAGE)

    return _serialize(db, target)

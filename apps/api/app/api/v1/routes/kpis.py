import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_company, get_db, require_role
from app.models import Employee, Kpi
from app.models.enums import EmployeeRole
from app.schemas.kpi import KpiCreate, KpiOut, KpiUpdate

router = APIRouter(prefix="/kpis", tags=["kpis"])

NOT_FOUND_MESSAGE = "KPI not found."


@router.get("", response_model=list[KpiOut])
def list_kpis(
    company_id: uuid.UUID = Depends(get_current_company),
    db: Session = Depends(get_db),
) -> list[Kpi]:
    return list(db.scalars(select(Kpi).where(Kpi.company_id == company_id)))


@router.post("", response_model=KpiOut, status_code=status.HTTP_201_CREATED)
def create_kpi(
    payload: KpiCreate,
    company_id: uuid.UUID = Depends(get_current_company),
    actor: Employee = Depends(require_role(EmployeeRole.owner)),
    db: Session = Depends(get_db),
) -> Kpi:
    kpi = Kpi(company_id=company_id, **payload.model_dump())
    db.add(kpi)
    db.commit()
    return kpi


@router.patch("/{kpi_id}", response_model=KpiOut)
def update_kpi(
    kpi_id: uuid.UUID,
    payload: KpiUpdate,
    company_id: uuid.UUID = Depends(get_current_company),
    actor: Employee = Depends(require_role(EmployeeRole.owner)),
    db: Session = Depends(get_db),
) -> Kpi:
    kpi = db.get(Kpi, kpi_id)
    if kpi is None or kpi.company_id != company_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NOT_FOUND_MESSAGE)

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(kpi, field, value)

    db.commit()
    return kpi

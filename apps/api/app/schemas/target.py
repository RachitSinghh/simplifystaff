import uuid
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from app.services.kpi_service import KpiProgressState


class TargetCreate(BaseModel):
    employee_id: uuid.UUID
    kpi_id: uuid.UUID
    target_value: Decimal
    period_start: date
    period_end: date


class ProgressEntryCreate(BaseModel):
    value: Decimal


class ProgressEntryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    target_id: uuid.UUID
    value: Decimal
    recorded_at: datetime
    recorded_by: uuid.UUID


class TargetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    employee_id: uuid.UUID
    kpi_id: uuid.UUID
    target_value: Decimal
    period_start: date
    period_end: date
    assigned_by: uuid.UUID
    created_at: datetime
    current_value: Decimal | None
    progress_state: KpiProgressState | None

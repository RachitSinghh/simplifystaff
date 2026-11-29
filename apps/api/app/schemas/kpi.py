import uuid

from pydantic import BaseModel, ConfigDict

from app.models.enums import KpiDirection


class KpiCreate(BaseModel):
    name: str
    unit: str
    direction: KpiDirection


class KpiUpdate(BaseModel):
    name: str | None = None
    unit: str | None = None
    direction: KpiDirection | None = None
    is_active: bool | None = None


class KpiOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    unit: str
    direction: KpiDirection
    is_active: bool

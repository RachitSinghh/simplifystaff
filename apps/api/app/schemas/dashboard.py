import uuid

from pydantic import BaseModel


class KpiStatusBreakdown(BaseModel):
    on_track: int
    at_risk: int
    off_track: int
    no_data: int


class BranchDashboardOut(BaseModel):
    location_id: uuid.UUID
    location_name: str
    headcount: int
    attendance_rate: float | None
    late_arrivals_this_week: int
    kpi_status: KpiStatusBreakdown


class DashboardOut(BaseModel):
    branches: list[BranchDashboardOut]

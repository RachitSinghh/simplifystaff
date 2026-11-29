import uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.deps import (
    get_accessible_location_ids,
    get_current_company,
    get_db,
    require_role,
)
from app.models import (
    AttendanceRecord,
    Employee,
    Kpi,
    KpiProgressEntry,
    Location,
    Shift,
    Target,
)
from app.models.enums import AttendanceStatus, EmployeeRole, ShiftStatus
from app.schemas.dashboard import BranchDashboardOut, DashboardOut, KpiStatusBreakdown
from app.services.kpi_service import compute_progress_state

router = APIRouter(prefix="/dashboard", tags=["dashboard"])

WINDOW_DAYS = 7


def _branch_dashboard(db: Session, company_id: uuid.UUID, location: Location) -> BranchDashboardOut:
    now = datetime.now(UTC)
    window_start = now - timedelta(days=WINDOW_DAYS)

    headcount = db.scalar(
        select(func.count())
        .select_from(Employee)
        .where(
            Employee.company_id == company_id,
            Employee.location_id == location.id,
            Employee.is_active.is_(True),
        )
    )

    expected_shift_ids = db.scalars(
        select(Shift.id).where(
            Shift.company_id == company_id,
            Shift.location_id == location.id,
            Shift.status == ShiftStatus.published,
            Shift.shift_date >= window_start.date(),
        )
    ).all()

    expected_count = len(expected_shift_ids)
    on_time_count = 0
    if expected_shift_ids:
        on_time_count = db.scalar(
            select(func.count())
            .select_from(AttendanceRecord)
            .where(
                AttendanceRecord.shift_id.in_(expected_shift_ids),
                AttendanceRecord.status == AttendanceStatus.on_time,
            )
        )
    attendance_rate = (on_time_count / expected_count) if expected_count else None

    late_arrivals_this_week = db.scalar(
        select(func.count())
        .select_from(AttendanceRecord)
        .join(Employee, AttendanceRecord.employee_id == Employee.id)
        .where(
            AttendanceRecord.company_id == company_id,
            Employee.location_id == location.id,
            AttendanceRecord.status == AttendanceStatus.late,
            AttendanceRecord.clock_in_at >= window_start,
        )
    )

    targets = db.scalars(
        select(Target)
        .join(Employee, Target.employee_id == Employee.id)
        .where(Target.company_id == company_id, Employee.location_id == location.id)
    ).all()

    breakdown = {"on_track": 0, "at_risk": 0, "off_track": 0, "no_data": 0}
    for target in targets:
        latest_entry = db.scalars(
            select(KpiProgressEntry)
            .where(KpiProgressEntry.target_id == target.id)
            .order_by(KpiProgressEntry.recorded_at.desc())
        ).first()
        if latest_entry is None:
            breakdown["no_data"] += 1
            continue
        kpi = db.get(Kpi, target.kpi_id)
        state = compute_progress_state(kpi.direction, latest_entry.value, target.target_value)
        breakdown[state.value] += 1

    return BranchDashboardOut(
        location_id=location.id,
        location_name=location.name,
        headcount=headcount,
        attendance_rate=attendance_rate,
        late_arrivals_this_week=late_arrivals_this_week,
        kpi_status=KpiStatusBreakdown(**breakdown),
    )


@router.get("", response_model=DashboardOut)
def get_dashboard(
    company_id: uuid.UUID = Depends(get_current_company),
    location_ids: list[uuid.UUID] | None = Depends(get_accessible_location_ids),
    actor: Employee = Depends(require_role(EmployeeRole.owner, EmployeeRole.branch_manager)),
    db: Session = Depends(get_db),
) -> DashboardOut:
    query = select(Location).where(Location.company_id == company_id)
    if location_ids is not None:
        query = query.where(Location.id.in_(location_ids))

    locations = db.scalars(query).all()
    branches = [_branch_dashboard(db, company_id, location) for location in locations]
    return DashboardOut(branches=branches)

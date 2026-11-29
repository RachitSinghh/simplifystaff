import random
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal

from app.db.session import SessionLocal
from app.models import (
    AttendanceRecord,
    Company,
    Employee,
    JobTitle,
    Kpi,
    KpiProgressEntry,
    Location,
    Shift,
    Target,
)
from app.models.enums import AttendanceStatus, EmployeeRole, KpiDirection, ShiftStatus

COMPANY_NAME = "Demo Restaurant"
WEEKS_OF_HISTORY = 4
RANDOM_SEED = 42

BRANCH_DEFS = [
    {"name": "Downtown", "address": "100 Main St", "timezone": "America/New_York"},
    {"name": "Westside", "address": "500 Ocean Ave", "timezone": "America/Los_Angeles"},
]

JOB_TITLE_NAMES = ["Owner", "Branch Manager", "Chef", "Waiter", "Cashier", "Kitchen Helper"]

KPI_DEFS = [
    ("On-time attendance", "%", KpiDirection.higher_is_better),
    ("Customer rating", "rating", KpiDirection.higher_is_better),
    ("Upsell rate", "%", KpiDirection.higher_is_better),
    ("Food waste", "kg", KpiDirection.lower_is_better),
]

FIRST_NAMES = [
    "Maria", "James", "Linda", "Robert", "Patricia", "Michael", "Jennifer", "David",
    "Elizabeth", "William", "Susan", "Richard", "Jessica", "Joseph", "Sarah", "Thomas",
    "Karen", "Charles", "Nancy", "Daniel", "Lisa", "Matthew", "Betty", "Anthony", "Sandra",
]
LAST_NAMES = [
    "Garcia", "Smith", "Johnson", "Martinez", "Brown", "Davis", "Rodriguez", "Miller",
    "Wilson", "Lopez", "Anderson", "Thomas", "Taylor", "Moore", "Jackson", "Martin",
    "Lee", "Perez", "Thompson", "White", "Harris", "Sanchez", "Clark", "Ramirez", "Lewis",
]

LINE_JOB_TITLES = ["Chef", "Waiter", "Cashier", "Kitchen Helper"]

BRANCH_ATTENDANCE_QUALITY = [0.9, 0.55]


def _wipe_existing(db):
    existing = db.query(Company).filter(Company.name == COMPANY_NAME).first()
    if existing is None:
        return

    company_id = existing.id
    db.query(KpiProgressEntry).filter(KpiProgressEntry.company_id == company_id).delete(
        synchronize_session=False
    )
    db.query(Target).filter(Target.company_id == company_id).delete(synchronize_session=False)
    db.query(AttendanceRecord).filter(AttendanceRecord.company_id == company_id).delete(
        synchronize_session=False
    )
    db.query(Shift).filter(Shift.company_id == company_id).delete(synchronize_session=False)
    db.query(Kpi).filter(Kpi.company_id == company_id).delete(synchronize_session=False)
    db.query(Employee).filter(Employee.company_id == company_id).delete(synchronize_session=False)
    db.query(JobTitle).filter(JobTitle.company_id == company_id).delete(synchronize_session=False)
    db.query(Location).filter(Location.company_id == company_id).delete(synchronize_session=False)
    db.query(Company).filter(Company.id == company_id).delete(synchronize_session=False)
    db.commit()


def _create_locations(db, company):
    locations = [
        Location(company_id=company.id, name=b["name"], address=b["address"], timezone=b["timezone"])
        for b in BRANCH_DEFS
    ]
    db.add_all(locations)
    db.flush()
    return locations


def _create_job_titles(db, company):
    job_titles = {name: JobTitle(company_id=company.id, name=name) for name in JOB_TITLE_NAMES}
    db.add_all(job_titles.values())
    db.flush()
    return job_titles


def _build_roster(locations, job_titles):
    roster = []
    roster.append(
        {"role": EmployeeRole.owner, "location": None, "job_title": job_titles["Owner"]}
    )
    for location in locations:
        roster.append(
            {
                "role": EmployeeRole.branch_manager,
                "location": location,
                "job_title": job_titles["Branch Manager"],
            }
        )
    for location in locations:
        roster.append(
            {
                "role": EmployeeRole.shift_supervisor,
                "location": location,
                "job_title": job_titles[LINE_JOB_TITLES[0]],
            }
        )

    staff_per_branch = [12, 8]
    for location, count in zip(locations, staff_per_branch, strict=True):
        for i in range(count):
            roster.append(
                {
                    "role": EmployeeRole.staff,
                    "location": location,
                    "job_title": job_titles[LINE_JOB_TITLES[i % len(LINE_JOB_TITLES)]],
                }
            )

    return roster


def _create_employees(db, company, roster):
    employees = []
    for index, slot in enumerate(roster, start=1):
        employee = Employee(
            company_id=company.id,
            location_id=slot["location"].id if slot["location"] else None,
            job_title_id=slot["job_title"].id,
            employee_code=f"EMP-{index:04d}",
            first_name=FIRST_NAMES[index - 1],
            last_name=LAST_NAMES[index - 1],
            phone=f"+15550{index:03d}0000",
            role=slot["role"],
            start_date=date(2025, 6, 1),
        )
        employees.append(employee)
    db.add_all(employees)
    db.flush()
    return employees


def _branch_quality(employee, locations):
    if employee.location_id is None:
        return 1.0
    branch_index = next(i for i, loc in enumerate(locations) if loc.id == employee.location_id)
    return BRANCH_ATTENDANCE_QUALITY[branch_index]


def _create_shift_history(db, company, employees, locations):
    today = datetime.now(UTC).date()
    history_start = today - timedelta(weeks=WEEKS_OF_HISTORY)

    shifts = []
    attendance_records = []

    for employee in employees:
        if employee.role == EmployeeRole.owner:
            continue

        quality = _branch_quality(employee, locations)
        day = history_start
        while day < today:
            if day.weekday() < 5:
                shift = Shift(
                    company_id=company.id,
                    location_id=employee.location_id,
                    employee_id=employee.id,
                    shift_date=day,
                    start_time=time(9, 0),
                    end_time=time(17, 0),
                    status=ShiftStatus.published,
                    created_by=employee.id,
                )
                shifts.append(shift)
                attendance_records.append(_attendance_for_shift(company, employee, shift, quality))
            day += timedelta(days=1)

    db.add_all(shifts)
    db.flush()
    db.add_all(attendance_records)
    db.flush()


def _attendance_for_shift(company, employee, shift, quality):
    roll = random.random()
    shift_start_at = datetime.combine(shift.shift_date, shift.start_time, tzinfo=UTC)

    if roll < quality * 0.85:
        clock_in_at = shift_start_at + timedelta(minutes=random.randint(-5, 9))
        return AttendanceRecord(
            company_id=company.id,
            employee_id=employee.id,
            shift_id=shift.id,
            clock_in_at=clock_in_at,
            status=AttendanceStatus.on_time,
            minutes_late=0,
        )

    if roll < quality:
        minutes_late = random.randint(11, 45)
        clock_in_at = shift_start_at + timedelta(minutes=minutes_late)
        return AttendanceRecord(
            company_id=company.id,
            employee_id=employee.id,
            shift_id=shift.id,
            clock_in_at=clock_in_at,
            status=AttendanceStatus.late,
            minutes_late=minutes_late,
        )

    return AttendanceRecord(
        company_id=company.id,
        employee_id=employee.id,
        shift_id=shift.id,
        clock_in_at=None,
        status=AttendanceStatus.absent,
        minutes_late=0,
    )


def _create_kpis(db, company):
    kpis = {
        name: Kpi(company_id=company.id, name=name, unit=unit, direction=direction)
        for name, unit, direction in KPI_DEFS
    }
    db.add_all(kpis.values())
    db.flush()
    return kpis


def _create_targets_and_progress(db, company, employees, managers, kpis):
    staff = [e for e in employees if e.role == EmployeeRole.staff]
    subset = staff[::2]

    today = datetime.now(UTC).date()
    attendance_kpi = kpis["On-time attendance"]

    for employee in subset:
        manager = next(m for m in managers if m.location_id == employee.location_id)
        target = Target(
            company_id=company.id,
            employee_id=employee.id,
            kpi_id=attendance_kpi.id,
            target_value=Decimal(90),
            period_start=today - timedelta(weeks=WEEKS_OF_HISTORY),
            period_end=today,
            assigned_by=manager.id,
        )
        db.add(target)
        db.flush()

        for weeks_ago in (3, 2, 1, 0):
            recorded_at = datetime.now(UTC) - timedelta(weeks=weeks_ago)
            value = Decimal(random.randint(60, 98))
            db.add(
                KpiProgressEntry(
                    company_id=company.id,
                    target_id=target.id,
                    value=value,
                    recorded_at=recorded_at,
                    recorded_by=manager.id,
                )
            )
    db.flush()


def run():
    random.seed(RANDOM_SEED)
    db = SessionLocal()

    _wipe_existing(db)

    company = Company(name=COMPANY_NAME, sector="restaurant")
    db.add(company)
    db.flush()

    locations = _create_locations(db, company)
    job_titles = _create_job_titles(db, company)
    roster = _build_roster(locations, job_titles)
    employees = _create_employees(db, company, roster)
    db.commit()

    managers = [e for e in employees if e.role == EmployeeRole.branch_manager]
    _create_shift_history(db, company, employees, locations)
    db.commit()

    kpis = _create_kpis(db, company)
    _create_targets_and_progress(db, company, employees, managers, kpis)
    db.commit()

    print(f"Seeded company {company.name} ({company.id})")
    print(f"  {len(locations)} locations, {len(employees)} employees")
    print(f"  {len(job_titles)} job titles, {len(kpis)} KPIs")

    db.close()


if __name__ == "__main__":
    run()

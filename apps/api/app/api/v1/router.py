from fastapi import APIRouter

from app.api.v1.routes import (
    attendance,
    auth,
    dashboard,
    employees,
    job_titles,
    kpis,
    locations,
    shifts,
    targets,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(employees.router)
api_router.include_router(locations.router)
api_router.include_router(job_titles.router)
api_router.include_router(shifts.router)
api_router.include_router(attendance.router)
api_router.include_router(kpis.router)
api_router.include_router(targets.router)
api_router.include_router(dashboard.router)

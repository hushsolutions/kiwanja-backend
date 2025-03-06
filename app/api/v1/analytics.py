from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from sqlalchemy.orm import Session
from uuid import UUID
from datetime import date
from typing import Optional, List

from app.core.deps import get_db
from app.services.analytics import AnalyticsService
from app.schemas.analytics import (
    TimeFrame, MetricType, ReportConfig, ReportFilters,
    ProjectMetrics, StaffMetrics, LocationMetrics, PerformanceMetrics
)
from app.middleware.auth import require_project_manager, get_current_active_staff
from app.models.staff import Staff

router = APIRouter()


@router.get("/projects/{project_id}/metrics", response_model=ProjectMetrics)
async def get_project_metrics(
    project_id: UUID,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db: Session = Depends(get_db),
    is_project_manager: bool = Depends(require_project_manager)
):
    return await AnalyticsService.get_project_metrics(db, project_id, start_date, end_date)


@router.get("/staff/metrics", response_model=StaffMetrics)
async def get_staff_metrics(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db: Session = Depends(get_db),
    is_project_manager: bool = Depends(require_project_manager),
    current_staff: Staff = Depends(get_current_active_staff)
):
    return await AnalyticsService.get_staff_metrics(db, start_date, end_date)


@router.get("/locations/metrics", response_model=LocationMetrics)
def get_location_metrics(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db: Session = Depends(get_db),
    is_project_manager: bool = Depends(require_project_manager),
    current_staff: Staff = Depends(get_current_active_staff)
):
    return AnalyticsService.get_location_metrics(db, current_staff, start_date, end_date)


@router.get("/performance/metrics", response_model=PerformanceMetrics)
async def get_performance_metrics(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db: Session = Depends(get_db),
    is_project_manager: bool = Depends(require_project_manager),
    current_staff: Staff = Depends(get_current_active_staff)
):
    return await AnalyticsService.get_performance_metrics(db, start_date, end_date)


@router.post("/reports")
async def generate_report(
    config: ReportConfig,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    is_project_manager: bool = Depends(require_project_manager)
):
    # Generate report asynchronously if scheduled or email delivery requested
    if config.schedule or config.recipient_emails:
        background_tasks.add_task(
            AnalyticsService.generate_report,
            db,
            config.filters
        )
        return {"message": "Report generation scheduled", "report_id": "generated_id"}

    # Generate report immediately
    return await AnalyticsService.generate_report(db, config.filters)


@router.get("/reports/{report_id}")
async def get_report(
    report_id: UUID,
    db: Session = Depends(get_db),
    is_project_manager: bool = Depends(require_project_manager)
):
    report = await AnalyticsService.get_report(db, report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return report


@router.post("/reports/export")
async def export_report(
    report_id: UUID,
    format: str = Query(..., enum=["csv", "excel", "pdf"]),
    db: Session = Depends(get_db),
    is_project_manager: bool = Depends(require_project_manager)
):
    export_file = await AnalyticsService.export_report(db, report_id, format)
    if not export_file:
        raise HTTPException(status_code=404, detail="Report not found")
    return export_file


@router.get("/dashboard")
def get_dashboard_metrics(
    db: Session = Depends(get_db),
    is_project_manager: bool = Depends(require_project_manager)
):
    return AnalyticsService.get_dashboard_metrics(db)

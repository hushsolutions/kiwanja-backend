from typing import Optional, Dict, List
from datetime import datetime, date, timedelta
from uuid import UUID
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.models.project import Project
from app.models.task import Task
from app.models.staff import Staff
from app.models.location import LocationPoint
from app.schemas.analytics import (
    ProjectMetrics, StaffMetrics, LocationMetrics,
    PerformanceMetrics, ReportFilters, AnalyticsSnapshot
)


class AnalyticsService:
    @staticmethod
    async def get_project_metrics(
        db: Session,
        project_id: Optional[UUID] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> ProjectMetrics:
        query = db.query(Task)
        if project_id:
            query = query.filter(Task.project_id == project_id)
        if start_date:
            query = query.filter(Task.created_at >= start_date)
        if end_date:
            query = query.filter(Task.created_at <= end_date)

        total_tasks = await query.count()
        completed_tasks = await query.filter(Task.status == "completed").count()
        pending_tasks = await query.filter(Task.status == "pending").count()
        blocked_tasks = await query.filter(Task.status == "blocked").count()

        completion_rate = (completed_tasks / total_tasks *
                           100) if total_tasks > 0 else 0

        return ProjectMetrics(
            total_tasks=total_tasks,
            completed_tasks=completed_tasks,
            pending_tasks=pending_tasks,
            blocked_tasks=blocked_tasks,
            completion_rate=completion_rate,
            average_task_duration=0.0,  # Calculate from task history
            active_staff=0,  # Get from staff queries
            overdue_tasks=0,  # Calculate from due dates
            progress=0.0  # Calculate weighted progress
        )

    @staticmethod
    async def get_staff_metrics(
        db: Session,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> StaffMetrics:
        query = db.query(Staff)
        if start_date:
            query = query.filter(Staff.created_at >= start_date)
        if end_date:
            query = query.filter(Staff.created_at <= end_date)

        total_staff = await query.count()
        active_staff = await query.filter(Staff.status == "active").count()
        inactive_staff = total_staff - active_staff

        # Calculate task metrics
        task_query = db.query(func.count(Task.id)).join(Staff)
        total_tasks = await task_query.scalar() or 0
        avg_tasks = total_tasks / total_staff if total_staff > 0 else 0

        return StaffMetrics(
            total_staff=total_staff,
            active_staff=active_staff,
            inactive_staff=inactive_staff,
            average_tasks_per_staff=avg_tasks,
            completion_rate=0.0,  # Calculate from task completion history
            average_response_time=0.0,  # Calculate from task updates
            field_time=0.0,  # Calculate from location history
            attendance_rate=0.0  # Calculate from attendance records
        )

    @staticmethod
    def get_location_metrics(
        db: Session,
        current_staff: Staff,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> LocationMetrics:
        
        if not current_staff.managed_projects:
            return LocationMetrics(
                total_sites=0,
                active_sites=0,
                total_geofences=0,
                staff_in_field=0,
                geofence_violations=0,
                average_field_time=0.0,
                site_coverage=0.0
            )
        
        project_ids = [project.id for project in current_staff.managed_projects]

        site_query = db.query(Project).filter(Project.id.in_(project_ids))

        # Get active sites
        active_sites = site_query.filter(Project.status == "active").count()

        # Get staff in field
        staff_query = db.query(Staff).filter(
            Staff.current_location.isnot(None))
        staff_in_field = staff_query.count()

        # Get geofence data
        geofence_query = db.query(func.count(LocationPoint.id)).filter(
            LocationPoint.is_inside_geofence == False
        )
        if start_date:
            geofence_query = geofence_query.filter(
                LocationPoint.timestamp >= start_date)
        if end_date:
            geofence_query = geofence_query.filter(
                LocationPoint.timestamp <= end_date)

        violations = geofence_query.scalar() or 0

        return LocationMetrics(
            total_sites=0,  # Get from project locations
            active_sites=active_sites,
            total_geofences=0,  # Get from geofence count
            staff_in_field=staff_in_field,
            geofence_violations=violations,
            average_field_time=0.0,  # Calculate from location history
            site_coverage=0.0  # Calculate from geofence coverage
        )

    @staticmethod
    async def get_performance_metrics(
        db: Session,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> PerformanceMetrics:
        # Calculate project completion rate
        projects: List[Project] = await db.query(Project).all()
        total_progress = sum(project.progress for project in projects)
        avg_progress = total_progress / len(projects) if projects else 0

        # Calculate task completion rate
        tasks: List[Task] = await db.query(Task).all()
        completed_tasks = len([t for t in tasks if t.status == "completed"])
        task_completion = completed_tasks / len(tasks) if tasks else 0

        # Calculate staff utilization
        staff: List[Staff] = await db.query(Staff).all()
        active_staff = len([s for s in staff if s.status == "active"])
        staff_utilization = active_staff / len(staff) if staff else 0

        return PerformanceMetrics(
            project_completion_rate=avg_progress,
            task_completion_rate=task_completion,
            staff_utilization=staff_utilization,
            field_coverage=0.0,  # Calculate from location coverage
            response_times={},  # Calculate from task response times
            efficiency_score=0.0  # Calculate composite score
        )

    @staticmethod
    def get_dashboard_metrics(db: Session):
        """Return metrics in format expected by the dashboard"""
        return {
            "project_stats": {
                "total": db.query(Project).count(),
                "active": db.query(Project).filter(Project.status == "active").count(),
                "completed": db.query(Project).filter(Project.status == "completed").count(),
                "delayed": db.query(Project).filter(Project.status == "delayed").count(),
            },
            "task_stats": {
                "total": db.query(Task).count(),
                "completed": db.query(Task).filter(Task.status == "completed").count(),
                "pending": db.query(Task).filter(Task.status == "pending").count(),
                "in_progress": db.query(Task).filter(Task.status == "in_progress").count(),
            },
            "staff_stats": {
                "total": db.query(Staff).count(),
                "active": db.query(Staff).filter(Staff.status == "active").count(),
            },
            "location_stats": {
                "active_sites": db.query(Project).filter(Project.status == "active").count(),
                "staff_in_field": db.query(Staff).filter(Staff.current_location.isnot(None)).count(),
            }
        }

    @staticmethod
    async def create_analytics_snapshot(
        db: Session,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None
    ) -> AnalyticsSnapshot:
        project_metrics = await AnalyticsService.get_project_metrics(db, None, start_date, end_date)
        staff_metrics = await AnalyticsService.get_staff_metrics(db, start_date, end_date)
        location_metrics = await AnalyticsService.get_location_metrics(db, start_date, end_date)
        performance_metrics = await AnalyticsService.get_performance_metrics(db, start_date, end_date)

        return AnalyticsSnapshot(
            timestamp=datetime.now(),
            project_metrics=project_metrics,
            staff_metrics=staff_metrics,
            location_metrics=location_metrics,
            performance_metrics=performance_metrics
        )

    @staticmethod
    async def generate_report(
        db: Session,
        filters: ReportFilters
    ) -> Dict:
        snapshot = await AnalyticsService.create_analytics_snapshot(
            db,
            filters.start_date,
            filters.end_date
        )

        # Filter metrics based on requested types
        metrics = {}
        for metric_type in filters.metrics:
            if metric_type == "count":
                metrics["counts"] = {
                    "total_tasks": snapshot.project_metrics.total_tasks,
                    "total_staff": snapshot.staff_metrics.total_staff,
                    "active_sites": snapshot.location_metrics.active_sites
                }
            elif metric_type == "percentage":
                metrics["percentages"] = {
                    "completion_rate": snapshot.project_metrics.completion_rate,
                    "staff_utilization": snapshot.performance_metrics.staff_utilization
                }
            # Add other metric types...

        return {
            "time_frame": filters.time_frame,
            "metrics": metrics,
            "generated_at": datetime.now()
        }

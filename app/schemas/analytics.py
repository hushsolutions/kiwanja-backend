from pydantic import BaseModel, Field
from typing import List, Optional, Dict
from datetime import datetime, date
from enum import Enum
from uuid import UUID


class TimeFrame(str, Enum):
    DAY = "day"
    WEEK = "week"
    MONTH = "month"
    QUARTER = "quarter"
    YEAR = "year"


class MetricType(str, Enum):
    COUNT = "count"
    AVERAGE = "average"
    SUM = "sum"
    PERCENTAGE = "percentage"


class ProjectMetrics(BaseModel):
    total_tasks: int
    completed_tasks: int
    pending_tasks: int
    blocked_tasks: int
    completion_rate: float
    average_task_duration: float
    active_staff: int
    overdue_tasks: int
    progress: float


class StaffMetrics(BaseModel):
    total_staff: int
    active_staff: int
    inactive_staff: int
    average_tasks_per_staff: float
    completion_rate: float
    average_response_time: float
    field_time: float
    attendance_rate: float


class LocationMetrics(BaseModel):
    total_sites: int
    active_sites: int
    total_geofences: int
    staff_in_field: int
    geofence_violations: int
    average_field_time: float
    site_coverage: float


class PerformanceMetrics(BaseModel):
    project_completion_rate: float
    task_completion_rate: float
    staff_utilization: float
    field_coverage: float
    response_times: Dict[str, float]
    efficiency_score: float


class ReportFilters(BaseModel):
    start_date: Optional[date]
    end_date: Optional[date]
    project_id: Optional[UUID]
    time_frame: TimeFrame
    metrics: List[MetricType]


class AnalyticsSnapshot(BaseModel):
    timestamp: datetime
    project_metrics: ProjectMetrics
    staff_metrics: StaffMetrics
    location_metrics: LocationMetrics
    performance_metrics: PerformanceMetrics


class ExportFormat(str, Enum):
    CSV = "csv"
    EXCEL = "excel"
    PDF = "pdf"
    JSON = "json"


class ReportConfig(BaseModel):
    title: str
    description: Optional[str]
    filters: ReportFilters
    format: ExportFormat
    include_charts: bool = True
    recipient_emails: Optional[List[str]]
    schedule: Optional[Dict] = None  # For scheduled reports

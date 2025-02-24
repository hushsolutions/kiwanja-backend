from sqlalchemy import Column, String, JSON, Enum as SQLEnum, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.models.base import BaseModel
from app.schemas.analytics import TimeFrame, MetricType


class AnalyticsSnapshot(BaseModel):
    __tablename__ = "analytics_snapshots"

    project_id = Column(UUID(as_uuid=True), ForeignKey(
        "projects.id"), nullable=True)
    time_frame = Column(SQLEnum(TimeFrame), nullable=False)
    metrics = Column(JSON, nullable=False)

    # Relationships
    project = relationship("Project", back_populates="analytics")


class Report(BaseModel):
    __tablename__ = "reports"

    title = Column(String, nullable=False)
    description = Column(String, nullable=True)
    format = Column(String, nullable=False)  # csv, excel, pdf
    config = Column(JSON, nullable=False)  # Report configuration
    metrics = Column(JSON, nullable=False)  # Report data
    creator_id = Column(UUID(as_uuid=True), ForeignKey(
        "users.id"), nullable=False)

    # Relationships
    creator = relationship("User", back_populates="reports")


class PerformanceMetric(BaseModel):
    __tablename__ = "performance_metrics"

    metric_type = Column(SQLEnum(MetricType), nullable=False)
    value = Column(JSON, nullable=False)  # Metric value and metadata
    project_id = Column(UUID(as_uuid=True), ForeignKey(
        "projects.id"), nullable=True)
    staff_id = Column(UUID(as_uuid=True), ForeignKey(
        "staffs.id"), nullable=True)

    # Relationships
    project = relationship("Project", back_populates="metrics")
    staff = relationship("Staff", back_populates="metrics")

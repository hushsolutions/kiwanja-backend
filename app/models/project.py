from sqlalchemy import Column, String, Float, Date, ForeignKey, DateTime, Table, Enum as SQLEnum
from sqlalchemy.sql import func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import enum
from .base import BaseModel, PriorityLevel
from .project_members import project_members


class ProjectStatus(str, enum.Enum):
    ACTIVE = "active"
    ON_HOLD = "on_hold"
    COMPLETED = "completed"
    DELAYED = "delayed"


class Project(BaseModel):
    __tablename__ = "projects"

    name = Column(String, nullable=False)
    description = Column(String)
    status = Column(SQLEnum(ProjectStatus), nullable=False,
                    default=ProjectStatus.ACTIVE)
    progress = Column(Float, nullable=False, default=0.0)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    priority = Column(SQLEnum(PriorityLevel), nullable=False,
                      default=PriorityLevel.MEDIUM)
    location = Column(String)
    manager_id = Column(UUID(as_uuid=True), ForeignKey(
        'users.id'), nullable=False)

    # Relationships
    manager = relationship(
        "User", back_populates="managed_projects", foreign_keys=[manager_id])
    members = relationship(
        "User", secondary=project_members, back_populates="projects")
    tasks = relationship("Task", back_populates="project",
                         cascade="all, delete-orphan")
    geofences = relationship(
        "Geofence", back_populates="project", cascade="all, delete-orphan")

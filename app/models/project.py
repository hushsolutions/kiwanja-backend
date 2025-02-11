from sqlalchemy import Column, String, Float, Date, DateTime, ForeignKey, Boolean, Integer, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import enum

from app.models.base import BaseModel


class ProjectStatus(str, enum.Enum):
    ACTIVE = "active"
    ON_HOLD = "on_hold"
    COMPLETED = "completed"
    DELAYED = "delayed"


class PriorityLevel(str, enum.Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class TaskStatus(str, enum.Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    BLOCKED = "blocked"


class ConnectionStatus(str, enum.Enum):
    ONLINE = "online"
    OFFLINE = "offline"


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
    manager_id = Column(UUID(as_uuid=True), nullable=False)

    # Relationships
    members = relationship(
        "ProjectMember", back_populates="project", cascade="all, delete-orphan")
    tasks = relationship("Task", back_populates="project",
                         cascade="all, delete-orphan")
    geofences = relationship(
        "Geofence", back_populates="project", cascade="all, delete-orphan")


class ProjectMember(BaseModel):
    __tablename__ = "project_members"

    project_id = Column(UUID(as_uuid=True), ForeignKey(
        "projects.id"), nullable=False)
    user_id = Column(UUID(as_uuid=True), nullable=False)
    role = Column(String, nullable=False)

    # Relationships
    project = relationship("Project", back_populates="members")
    location_points = relationship(
        "LocationPoint", back_populates="project_member", cascade="all, delete-orphan")


class Task(BaseModel):
    __tablename__ = "tasks"

    project_id = Column(UUID(as_uuid=True), ForeignKey(
        "projects.id"), nullable=False)
    title = Column(String, nullable=False)
    description = Column(String)
    status = Column(SQLEnum(TaskStatus), nullable=False,
                    default=TaskStatus.PENDING)
    priority = Column(SQLEnum(PriorityLevel), nullable=False,
                      default=PriorityLevel.MEDIUM)
    due_date = Column(Date, nullable=False)
    location = Column(String)
    latitude = Column(Float)
    longitude = Column(Float)

    # Relationships
    project = relationship("Project", back_populates="tasks")
    assignments = relationship(
        "TaskAssignment", back_populates="task", cascade="all, delete-orphan")
    comments = relationship(
        "TaskComment", back_populates="task", cascade="all, delete-orphan")


class TaskAssignment(BaseModel):
    __tablename__ = "task_assignments"

    task_id = Column(UUID(as_uuid=True), ForeignKey(
        "tasks.id"), nullable=False)
    user_id = Column(UUID(as_uuid=True), nullable=False)
    completed_at = Column(DateTime)

    # Relationships
    task = relationship("Task", back_populates="assignments")


class TaskComment(BaseModel):
    __tablename__ = "task_comments"

    task_id = Column(UUID(as_uuid=True), ForeignKey(
        "tasks.id"), nullable=False)
    user_id = Column(UUID(as_uuid=True), nullable=False)
    content = Column(String, nullable=False)

    # Relationships
    task = relationship("Task", back_populates="comments")


class Geofence(BaseModel):
    __tablename__ = "geofences"

    project_id = Column(UUID(as_uuid=True), ForeignKey(
        "projects.id"), nullable=False)
    name = Column(String, nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    radius = Column(Float, nullable=False)

    # Relationships
    project = relationship("Project", back_populates="geofences")


class LocationPoint(BaseModel):
    __tablename__ = "location_points"

    user_id = Column(UUID(as_uuid=True), nullable=False)
    project_member_id = Column(UUID(as_uuid=True), ForeignKey(
        "project_members.id"), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    accuracy = Column(Float)
    battery_level = Column(Integer)
    is_check_in = Column(Boolean, default=False)
    check_in_type = Column(String)
    connection_status = Column(SQLEnum(ConnectionStatus), nullable=False)
    synced = Column(Boolean, default=False)
    notes = Column(String)

    # Relationships
    project_member = relationship(
        "ProjectMember", back_populates="location_points")

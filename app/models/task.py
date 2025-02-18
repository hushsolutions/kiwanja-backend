from sqlalchemy import Column, String, Float, Date, DateTime, ForeignKey, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import enum
from .base import BaseModel, PriorityLevel


class TaskStatus(str, enum.Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    BLOCKED = "blocked"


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
    user_id = Column(UUID(as_uuid=True), ForeignKey(
        "users.id"), nullable=False)
    completed_at = Column(DateTime)

    # Relationships
    task = relationship("Task", back_populates="assignments")
    user = relationship("User", back_populates="task_assignments")


class TaskComment(BaseModel):
    __tablename__ = "task_comments"

    task_id = Column(UUID(as_uuid=True), ForeignKey(
        "tasks.id"), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey(
        "users.id"), nullable=False)
    content = Column(String, nullable=False)

    # Relationships
    task = relationship("Task", back_populates="comments")
    user = relationship("User", back_populates="task_comments")

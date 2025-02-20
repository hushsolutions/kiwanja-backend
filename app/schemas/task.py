from typing import List, Optional
from datetime import date, datetime
from pydantic import BaseModel, Field, UUID4
from .base import BaseSchema
from enum import Enum


class TaskPriority(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class TaskAssignmentStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


class TaskStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    UNDER_REVIEW = "under_review"
    COMPLETED = "completed"
    BLOCKED = "blocked"


class TaskBase(BaseModel):
    title: str = Field(..., min_length=1)
    description: Optional[str] = None
    status: TaskStatus = TaskStatus.PENDING
    priority: TaskPriority = TaskPriority.MEDIUM
    due_date: date
    location: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None


class TaskCreate(TaskBase):
    project_id: UUID4
    assigned_users: Optional[List[UUID4]] = None


class TaskUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1)
    description: Optional[str] = None
    status: Optional[TaskStatus] = None
    priority: Optional[TaskPriority] = None
    due_date: Optional[date] = None
    location: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None


class TaskAssignmentResponse(BaseModel):
    id: UUID4
    task_id: UUID4
    user_id: UUID4
    completed_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class TaskResponse(TaskBase, BaseSchema):
    project_id: UUID4
    assignments: List[TaskAssignmentResponse] = []

    class Config:
        from_attributes = True


class TaskAssignmentCreate(BaseModel):
    task_id: UUID4
    user_id: UUID4


class BulkTaskAssignment(BaseModel):
    task_id: UUID4
    user_ids: List[UUID4]


class TaskAssignmentUpdate(BaseModel):
    status: Optional[TaskAssignmentStatus] = None
    progress: Optional[float] = Field(None, ge=0, le=100)
    completion_notes: Optional[str] = None
    actual_hours: Optional[float] = None


class TaskAssignmentResponse(BaseSchema):
    task_id: UUID4
    user_id: UUID4
    completed_at: Optional[datetime] = None

    class Config:
        from_attributes = True

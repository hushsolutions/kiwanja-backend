from typing import List, Optional
from datetime import date, datetime
from pydantic import BaseModel, Field, UUID4
from enum import Enum


class TaskPriority(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class TaskStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    UNDER_REVIEW = "under_review"
    COMPLETED = "completed"
    BLOCKED = "blocked"


class TaskAssignmentStatus(str, Enum):
    ASSIGNED = "assigned"
    ACCEPTED = "accepted"
    DECLINED = "declined"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


class TaskAssignmentCreate(BaseModel):
    task_id: UUID4
    user_id: UUID4
    due_date: Optional[date] = None
    priority: Optional[TaskPriority] = TaskPriority.MEDIUM
    notes: Optional[str] = None


class BulkTaskAssignment(BaseModel):
    task_id: UUID4
    user_ids: List[UUID4]
    due_date: Optional[date] = None
    priority: Optional[TaskPriority] = TaskPriority.MEDIUM
    notes: Optional[str] = None


class TaskAssignmentUpdate(BaseModel):
    status: Optional[TaskAssignmentStatus] = None
    progress: Optional[float] = Field(None, ge=0, le=100)
    completion_notes: Optional[str] = None
    actual_hours: Optional[float] = None


class TaskAssignmentResponse(BaseModel):
    id: UUID4
    task_id: UUID4
    user_id: UUID4
    status: TaskAssignmentStatus
    priority: TaskPriority
    assigned_at: datetime
    due_date: Optional[date]
    progress: float = 0
    completed_at: Optional[datetime] = None
    actual_hours: Optional[float] = None
    notes: Optional[str] = None
    completion_notes: Optional[str] = None

    class Config:
        from_attributes = True

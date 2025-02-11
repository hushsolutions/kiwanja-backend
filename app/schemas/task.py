from pydantic import BaseModel, UUID4, Field
from datetime import date, datetime
from typing import Optional, List
from app.schemas.project import PriorityLevel
from enum import Enum


class TaskStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    BLOCKED = "blocked"


class TaskBase(BaseModel):
    title: str = Field(..., min_length=1)
    description: Optional[str] = None
    priority: PriorityLevel
    due_date: date
    location: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None


class TaskCreate(TaskBase):
    project_id: UUID4


class TaskUpdate(TaskBase):
    status: Optional[TaskStatus] = None


class TaskAssignmentCreate(BaseModel):
    user_id: UUID4
    task_id: UUID4


class TaskAssignmentResponse(TaskAssignmentCreate):
    id: UUID4
    completed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class TaskResponse(TaskBase):
    id: UUID4
    project_id: UUID4
    status: TaskStatus
    assignments: List[TaskAssignmentResponse]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

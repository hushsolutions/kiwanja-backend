from pydantic import BaseModel, Field, UUID4
from typing import Optional, List
from datetime import date, datetime
from enum import Enum
from .project import PriorityLevel
from .base import BaseSchema


class TaskStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    BLOCKED = "blocked"


class TaskBase(BaseModel):
    title: str = Field(..., min_length=1)
    description: Optional[str] = None
    status: TaskStatus = TaskStatus.PENDING
    priority: PriorityLevel = PriorityLevel.MEDIUM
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
    priority: Optional[PriorityLevel] = None
    due_date: Optional[date] = None
    location: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None


class TaskAssignmentBase(BaseModel):
    task_id: UUID4
    user_id: UUID4


class TaskAssignmentCreate(TaskAssignmentBase):
    pass


class TaskAssignmentUpdate(BaseModel):
    completed_at: datetime


class TaskAssignmentResponse(TaskAssignmentBase, BaseSchema):
    completed_at: Optional[datetime] = None


class TaskCommentBase(BaseModel):
    content: str = Field(..., min_length=1)


class TaskCommentCreate(TaskCommentBase):
    task_id: UUID4
    user_id: UUID4


class TaskCommentResponse(TaskCommentBase, BaseSchema):
    task_id: UUID4
    user_id: UUID4


class TaskResponse(TaskBase, BaseSchema):
    project_id: UUID4
    assignments: List[TaskAssignmentResponse] = []
    comments: List[TaskCommentResponse] = []

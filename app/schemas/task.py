from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import date
from enum import Enum
from uuid import UUID
from datetime import datetime


class TaskStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    BLOCKED = "blocked"


class TaskPriority(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class TaskCommentBase(BaseModel):
    content: str = Field(..., min_length=1)


class TaskCommentCreate(TaskCommentBase):
    pass


class TaskCommentResponse(TaskCommentBase):
    id: UUID
    task_id: UUID
    user_id: UUID
    created_at: str
    user_name: str  # Will be populated from user data

    class Config:
        from_attributes = True


class TaskBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    status: TaskStatus = TaskStatus.PENDING
    priority: TaskPriority = TaskPriority.MEDIUM
    due_date: date


class TaskCreate(TaskBase):
    project_id: UUID
    assigned_to: List[UUID] = []


class TaskUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    status: Optional[TaskStatus] = None
    priority: Optional[TaskPriority] = None
    due_date: Optional[date] = None
    assigned_to: Optional[List[UUID]] = None


class TaskAssigneeResponse(BaseModel):
    user_id: UUID
    user_name: str
    user_email: str
    assigned_at: str

    class Config:
        from_attributes = True
        json_encoders = {datetime: lambda v: v.isoformat()} 



class TaskResponse(TaskBase):
    id: UUID
    project_id: UUID
    created_at: str
    updated_at: str
    assignees: List[TaskAssigneeResponse] = []
    comments: List[TaskCommentResponse] = []

    class Config:
        from_attributes = True
        json_encoders = {datetime: lambda v: v.isoformat()} 

# For filtering and searching


class TaskFilters(BaseModel):
    search: Optional[str] = None
    status: Optional[TaskStatus] = None
    priority: Optional[TaskPriority] = None
    due_date: Optional[date] = None
    project_id: Optional[UUID] = None
    assigned_to: Optional[UUID] = None

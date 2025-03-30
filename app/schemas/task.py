from pydantic import BaseModel, Field, HttpUrl
from typing import Optional, List, Union
from datetime import date
from enum import Enum
from uuid import UUID
from datetime import datetime
from fastapi import UploadFile, File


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


class ContactCreate(BaseModel):
    name: str
    phone_number: str


class ContactResponse(BaseModel):
    id: UUID
    task_id: UUID
    name: str
    phone_number: str
    created_at: str
    
    class Config:
        from_attributes = True


class PhotoResponse(BaseModel):
    id: UUID
    task_id: UUID
    image_url: str
    created_at: str
    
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
    contacts: Optional[List[ContactCreate]] = None


class TaskUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    status: Optional[TaskStatus] = None
    priority: Optional[TaskPriority] = None
    due_date: Optional[date] = None
    assigned_to: Optional[List[UUID]] = None
    contacts: Optional[List[ContactCreate]] = None


class TaskCompleteUpdate(BaseModel):
    status: TaskStatus = TaskStatus.COMPLETED
    comment: Optional[TaskCommentCreate] = None
    contacts: Optional[List[ContactCreate]] = None


class TaskAssigneeResponse(BaseModel):
    user_id: UUID
    user_name: str
    user_email: str
    assigned_at: str

    class Config:
        json_encoders = {datetime: lambda v: v.isoformat()} 


class TaskResponse(TaskBase):
    id: UUID
    project_id: UUID
    created_at: str = None
    updated_at: str = None
    assignees: List[TaskAssigneeResponse] = []
    comments: List[TaskCommentResponse] = []
    photos: List[PhotoResponse] = []
    contacts: List[ContactResponse] = []

    class Config:
        from_attributes = True
        populate_by_name = True  # This helps with aliased fields
        alias_generator = lambda field_name: field_name + "_str" if field_name in ["created_at", "updated_at"] else field_name
        
        # Add JSON serializers for complex types
        json_encoders = {
            UUID: lambda v: str(v),
            datetime: lambda v: v.isoformat() if v else None
        }


# For filtering and searching
class TaskFilters(BaseModel):
    search: Optional[str] = None
    status: Optional[TaskStatus] = None
    priority: Optional[TaskPriority] = None
    due_date: Optional[date] = None
    project_id: Optional[UUID] = None
    assigned_to: Optional[UUID] = None
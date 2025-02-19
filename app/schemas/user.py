from pydantic import BaseModel, EmailStr, Field, UUID4
from typing import Optional, List
from datetime import datetime
from .project import ProjectResponse
from .task import TaskAssignmentResponse
from .base import BaseSchema


class UserBase(BaseModel):
    email: EmailStr
    full_name: str
    role: str = Field(..., pattern="^(admin|project_manager|field_staff)$")
    department: Optional[str] = None
    contact_info: Optional[str] = None


class UserCreate(UserBase):
    password: str = Field(..., min_length=6)


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    role: Optional[str] = Field(
        None, pattern="^(admin|project_manager|field_staff)$")
    department: Optional[str] = None
    contact_info: Optional[str] = None
    password: Optional[str] = Field(None, min_length=6)


class UserResponse(UserBase, BaseSchema):
    managed_projects: List[UUID4] = []
    project_memberships: List[UUID4] = []
    last_login: Optional[datetime] = None
    is_active: bool


class UserDetailResponse(UserResponse):
    managed_projects: List[ProjectResponse] = []
    task_assignments: List[TaskAssignmentResponse] = []

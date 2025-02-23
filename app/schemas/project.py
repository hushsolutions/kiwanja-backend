from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import date
from enum import Enum
from uuid import UUID


class ProjectStatus(str, Enum):
    ACTIVE = "active"
    ON_HOLD = "on_hold"
    COMPLETED = "completed"
    DELAYED = "delayed"


class ProjectPriority(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class ProjectMemberRole(str, Enum):
    MANAGER = "manager"
    MEMBER = "member"


class ProjectBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    status: ProjectStatus = ProjectStatus.ACTIVE
    priority: ProjectPriority = ProjectPriority.MEDIUM
    start_date: date
    end_date: date
    location: Optional[str] = None


class ProjectCreate(ProjectBase):
    manager_id: UUID
    members: Optional[List[UUID]] = []


class ProjectUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    status: Optional[ProjectStatus] = None
    priority: Optional[ProjectPriority] = None
    progress: Optional[float] = Field(None, ge=0, le=100)
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    location: Optional[str] = None


class ProjectMemberCreate(BaseModel):
    user_id: UUID
    role: ProjectMemberRole = ProjectMemberRole.MEMBER


class ProjectMemberUpdate(BaseModel):
    role: ProjectMemberRole


class ProjectMemberResponse(BaseModel):
    id: UUID
    user_id: UUID
    project_id: UUID
    role: ProjectMemberRole
    user_name: str  # Will be populated from user data
    user_email: str  # Will be populated from user data

    class Config:
        from_attributes = True


class ProjectResponse(ProjectBase):
    id: UUID
    progress: float = 0.0
    manager_id: UUID
    created_at: str
    updated_at: str
    members: List[ProjectMemberResponse] = []
    total_tasks: int = 0
    completed_tasks: int = 0

    class Config:
        from_attributes = True

# For filtering and searching


class ProjectFilters(BaseModel):
    search: Optional[str] = None
    status: Optional[ProjectStatus] = None
    priority: Optional[ProjectPriority] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    manager_id: Optional[UUID] = None

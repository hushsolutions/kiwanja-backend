from pydantic import BaseModel, Field, UUID4
from typing import Optional, List
from datetime import date
from enum import Enum
from .base import BaseSchema


class ProjectStatus(str, Enum):
    ACTIVE = "active"
    ON_HOLD = "on_hold"
    COMPLETED = "completed"
    DELAYED = "delayed"


class PriorityLevel(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class ProjectMemberBase(BaseModel):
    user_id: UUID4
    role: str = Field(..., pattern="^(manager|member|viewer)$")


class ProjectBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    status: ProjectStatus = ProjectStatus.ACTIVE
    progress: float = Field(0.0, ge=0, le=100)
    start_date: date
    end_date: date
    priority: PriorityLevel = PriorityLevel.MEDIUM
    location: Optional[str] = None


class ProjectCreate(ProjectBase):
    manager_id: UUID4
    members: Optional[List[ProjectMemberBase]] = None


class ProjectUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    status: Optional[ProjectStatus] = None
    progress: Optional[float] = Field(None, ge=0, le=100)
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    priority: Optional[PriorityLevel] = None
    location: Optional[str] = None


class ProjectResponse(ProjectBase, BaseSchema):
    manager_id: UUID4
    members: List[ProjectMemberBase] = []

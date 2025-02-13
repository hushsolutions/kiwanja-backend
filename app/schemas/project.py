from pydantic import BaseModel, UUID4, Field
from datetime import date, datetime
from typing import Optional, List
from enum import Enum


class ProjectStatus(str, Enum):
    ACTIVE = "active"
    ON_HOLD = "on_hold"
    COMPLETED = "completed"
    DELAYED = "delayed"


class PriorityLevel(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class ProjectBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    start_date: date
    end_date: date
    priority: PriorityLevel
    location: Optional[str] = None


class ProjectCreate(ProjectBase):
    manager_id: UUID4


class ProjectUpdate(ProjectBase):
    status: Optional[ProjectStatus] = None
    progress: Optional[float] = Field(None, ge=0, le=100)


class ProjectResponse(ProjectBase):
    id: UUID4
    status: ProjectStatus
    progress: float
    manager_id: UUID4
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

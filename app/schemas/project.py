from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field, validator
from uuid import UUID

# Base Project schema
class ProjectBase(BaseModel):
    name: str
    description: Optional[str] = None
    status: str = "active"  # active, on_hold, completed, delayed
    priority: str = "medium"  # high, medium, low
    location: Optional[str] = None
    start_date: datetime
    end_date: datetime

    # Validate status
    @validator('status')
    def validate_status(cls, v):
        allowed_statuses = ["active", "on_hold", "completed", "delayed"]
        if v not in allowed_statuses:
            raise ValueError(f"Status must be one of {', '.join(allowed_statuses)}")
        return v

    # Validate priority
    @validator('priority')
    def validate_priority(cls, v):
        allowed_priorities = ["high", "medium", "low"]
        if v not in allowed_priorities:
            raise ValueError(f"Priority must be one of {', '.join(allowed_priorities)}")
        return v

# Schema for creating a Project
class ProjectCreate(ProjectBase):
    pass

# Schema for updating a Project
class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    priority: Optional[str] = None
    location: Optional[str] = None
    progress: Optional[float] = Field(None, ge=0, le=100)
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None

    # Validate status if provided
    @validator('status')
    def validate_status(cls, v):
        if v is not None:
            allowed_statuses = ["active", "on_hold", "completed", "delayed"]
            if v not in allowed_statuses:
                raise ValueError(f"Status must be one of {', '.join(allowed_statuses)}")
        return v

    # Validate priority if provided
    @validator('priority')
    def validate_priority(cls, v):
        if v is not None:
            allowed_priorities = ["high", "medium", "low"]
            if v not in allowed_priorities:
                raise ValueError(f"Priority must be one of {', '.join(allowed_priorities)}")
        return v

# Schema for user reference in projects
class UserInProject(BaseModel):
    id: UUID
    email: str
    full_name: str

    class Config:
        orm_mode = True

# Schema for Project response
class ProjectResponse(ProjectBase):
    id: UUID
    progress: float = 0
    manager_id: UUID
    members: List[UserInProject] = []
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True

# Schema for Project List response
class ProjectListResponse(BaseModel):
    items: List[ProjectResponse]
    total: int
    skip: int
    limit: int

# Schema for project filtering parameters
class ProjectFilters(BaseModel):
    """Schema for project filtering parameters"""
    status: Optional[str] = None
    priority: Optional[str] = None
    search: Optional[str] = None
    sort_by: Optional[str] = "created_at"
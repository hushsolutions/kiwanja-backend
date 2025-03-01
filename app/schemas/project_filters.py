from typing import Optional
from pydantic import BaseModel

class ProjectFilters(BaseModel):
    """Schema for project filtering parameters"""
    status: Optional[str] = None
    priority: Optional[str] = None
    search: Optional[str] = None
    sort_by: Optional[str] = "created_at"
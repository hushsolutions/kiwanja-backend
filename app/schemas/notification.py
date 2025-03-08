from pydantic import BaseModel, Field
from typing import Optional, Dict, List
from datetime import datetime
from enum import Enum
from uuid import UUID


class RelatedType(str, Enum):
    TASK = "task"
    PROJECT = "project"
    COMMENT = "comment"
    OTHER = "other"


class NotificationType(str, Enum):
    TASK_UPDATE = "task_update"
    GEOFENCE_ALERT = "geofence_alert"
    PROJECT_UPDATE = "project_update"
    STAFF_UPDATE = "staff_update"
    SYSTEM = "system"


class NotificationPriority(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class NotificationCreate(BaseModel):
    type: NotificationType
    user_id: UUID
    title: str = Field(..., max_length=200)
    message: str
    priority: NotificationPriority = NotificationPriority.MEDIUM
    related_id: Optional[UUID] = None  # ID of related task/project/etc
    metadata: Optional[Dict] = None


class NotificationUpdate(BaseModel):
    read: Optional[bool] = None
    archived: Optional[bool] = None


class NotificationResponse(BaseModel):
    id: UUID
    type: NotificationType
    user_id: UUID
    title: str
    message: str
    priority: NotificationPriority
    read: bool
    archived: bool
    related_id: Optional[UUID]
    metadata: Optional[Dict]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class NotificationFilters(BaseModel):
    user_id: Optional[UUID] = None
    type: Optional[NotificationType] = None
    priority: Optional[NotificationPriority] = None
    read: Optional[bool] = None
    archived: Optional[bool] = None
    from_date: Optional[datetime] = None
    to_date: Optional[datetime] = None

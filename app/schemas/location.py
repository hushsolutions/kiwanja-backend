from enum import Enum
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, UUID4
from .base import BaseSchema


class ConnectionStatus(str, Enum):
    ONLINE = "online"
    OFFLINE = "offline"
    UNSTABLE = "unstable"


class LocationAccuracy(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class LocationPointCreate(BaseModel):
    user_id: UUID4
    project_id: UUID4
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    accuracy: float = Field(..., ge=0)  # In meters
    accuracy_level: LocationAccuracy
    battery_level: Optional[int] = Field(None, ge=0, le=100)
    connection_status: ConnectionStatus = ConnectionStatus.ONLINE
    speed: Optional[float] = Field(None, ge=0)  # In meters per second
    heading: Optional[float] = Field(None, ge=0, le=360)  # In degrees
    altitude: Optional[float] = None
    is_moving: bool = False
    is_inside_geofence: Optional[bool] = None
    nearest_geofence_id: Optional[UUID4] = None
    device_info: Optional[dict] = None
    network_info: Optional[dict] = None


class LocationUpdateBatch(BaseModel):
    locations: List[LocationPointCreate]


class LocationPointResponse(LocationPointCreate, BaseSchema):
    timestamp: datetime
    # Distance from last point in meters
    distance_from_last: Optional[float] = None
    # Time since last update in seconds
    time_since_last: Optional[float] = None


class UserLocationStatus(BaseModel):
    user_id: UUID4
    latest_location: Optional[LocationPointResponse] = None
    connection_status: ConnectionStatus
    last_seen: datetime
    is_active: bool
    current_project_id: Optional[UUID4] = None
    current_task_id: Optional[UUID4] = None
    battery_level: Optional[int] = None
    is_inside_geofence: Optional[bool] = None
    nearest_geofence_name: Optional[str] = None
    distance_to_site: Optional[float] = None  # In meters


class ProjectLocationSummary(BaseModel):
    project_id: UUID4
    active_users: int
    total_users: int
    users_inside_geofence: int
    users_outside_geofence: int
    offline_users: int
    user_statuses: List[UserLocationStatus]

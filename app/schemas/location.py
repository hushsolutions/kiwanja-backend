from pydantic import BaseModel, Field, conint
from typing import Optional, List, Dict
from datetime import datetime
from enum import Enum
from uuid import UUID

# Enums


class LocationAccuracy(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class ConnectionStatus(str, Enum):
    ONLINE = "ONLINE"
    OFFLINE = "OFFLINE"
    UNSTABLE = "UNSTABLE"


class GeofenceType(str, Enum):
    WORK_SITE = "work_site"
    RESTRICTED = "restricted"
    CHECKPOINT = "checkpoint"


class AlertType(str, Enum):
    ENTRY_EXIT = "entry_exit"
    ENTRY = "entry"
    EXIT = "exit"
    NONE = "none"

# Base Location Schemas


class Coordinates(BaseModel):
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)


class LocationMetadata(BaseModel):
    accuracy: float
    accuracy_level: LocationAccuracy
    battery_level: Optional[int] = Field(None, ge=0, le=100)
    connection_status: ConnectionStatus
    speed: Optional[float] = None
    heading: Optional[float] = None
    altitude: Optional[float] = None
    is_moving: Optional[bool] = None

# Location Update Schemas


class LocationUpdate(BaseModel):
    staff_id: UUID
    coordinates: Coordinates
    metadata: LocationMetadata
    timestamp: datetime
    project_id: Optional[UUID] = None
    task_id: Optional[UUID] = None
    device_info: Optional[Dict] = None
    network_info: Optional[Dict] = None


class LocationResponse(LocationUpdate):
    id: UUID
    distance_from_last: Optional[float] = None
    time_since_last: Optional[float] = None
    is_inside_geofence: Optional[bool] = None
    nearest_geofence_id: Optional[UUID] = None

    class Config:
        from_attributes = True

# Geofence Schemas


class GeofenceBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    type: GeofenceType
    description: Optional[str] = None
    radius: float = Field(..., gt=0)  # in meters
    alert_type: AlertType = AlertType.ENTRY_EXIT


class GeofenceCreate(GeofenceBase):
    project_id: UUID
    coordinates: Coordinates


class GeofenceUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    type: Optional[GeofenceType] = None
    description: Optional[str] = None
    radius: Optional[float] = Field(None, gt=0)
    alert_type: Optional[AlertType] = None
    is_active: Optional[bool] = None
    coordinates: Optional[Coordinates] = None


class GeofenceResponse(GeofenceBase):
    id: UUID
    project_id: UUID
    coordinates: Coordinates
    is_active: bool
    created_at: datetime
    updated_at: datetime
    current_occupants: Optional[int] = None

    class Config:
        from_attributes = True

# Alert Schemas


class GeofenceAlert(BaseModel):
    id: UUID
    geofence_id: UUID
    staff_id: UUID
    alert_type: str  # "entry" or "exit"
    timestamp: datetime
    coordinates: Coordinates
    metadata: Optional[Dict] = None

# Analytics Schemas


class RoutePoint(BaseModel):
    timestamp: datetime
    coordinates: Coordinates
    metadata: Optional[LocationMetadata] = None


class StaffRoute(BaseModel):
    staff_id: UUID
    points: List[RoutePoint]
    start_time: datetime
    end_time: datetime
    total_distance: float  # in meters
    average_speed: Optional[float] = None


class GeofenceAnalytics(BaseModel):
    geofence_id: UUID
    period_start: datetime
    period_end: datetime
    total_entries: int
    total_exits: int
    average_stay_duration: float  # in minutes
    peak_occupancy: int
    current_occupants: int
    entry_exit_logs: List[GeofenceAlert]

# Filter Schemas


class LocationFilters(BaseModel):
    staff_id: Optional[UUID] = None
    project_id: Optional[UUID] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    geofence_id: Optional[UUID] = None
    min_accuracy: Optional[float] = None


class GeofenceFilters(BaseModel):
    project_id: Optional[UUID] = None
    type: Optional[GeofenceType] = None
    active_only: bool = True
    search: Optional[str] = None

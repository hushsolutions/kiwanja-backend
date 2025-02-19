from enum import Enum
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, UUID4
from .base import BaseSchema


class ConnectionStatus(str, Enum):
    ONLINE = "online"
    OFFLINE = "offline"


class LocationPointBase(BaseModel):
    user_id: UUID4
    project_id: UUID4
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    accuracy: Optional[float] = None
    battery_level: Optional[int] = Field(None, ge=0, le=100)
    is_check_in: bool = False
    check_in_type: Optional[str] = None
    connection_status: ConnectionStatus = ConnectionStatus.ONLINE
    synced: bool = False
    notes: Optional[str] = None


class LocationPointCreate(LocationPointBase):
    pass


class LocationPointResponse(LocationPointBase, BaseSchema):
    pass


class GeofenceBase(BaseModel):
    name: str = Field(..., min_length=1)
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    radius: float = Field(..., gt=0)


class GeofenceCreate(GeofenceBase):
    project_id: UUID4


class GeofenceUpdate(GeofenceBase):
    pass


class GeofenceResponse(GeofenceBase, BaseSchema):
    project_id: UUID4

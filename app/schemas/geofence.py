from pydantic import BaseModel, UUID4, Field
from datetime import datetime


class GeofenceBase(BaseModel):
    name: str = Field(..., min_length=1)
    latitude: float
    longitude: float
    radius: float = Field(..., gt=0)


class GeofenceCreate(GeofenceBase):
    project_id: UUID4


class GeofenceUpdate(GeofenceBase):
    pass


class GeofenceResponse(GeofenceBase):
    id: UUID4
    project_id: UUID4
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

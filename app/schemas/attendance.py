from pydantic import BaseModel, UUID4
from datetime import datetime
from typing import Optional
from app.models.attendance import AttendanceStatus


class AttendanceBase(BaseModel):
    user_id: UUID4
    check_in_time: datetime
    status: AttendanceStatus
    location_point_id: Optional[UUID4] = None
    notes: Optional[str] = None


class AttendanceCreate(AttendanceBase):
    pass


class AttendanceUpdate(BaseModel):
    check_out_time: datetime
    total_hours: float


class AttendanceResponse(AttendanceBase):
    id: UUID4
    check_out_time: Optional[datetime] = None
    total_hours: Optional[float] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class AttendanceStatus(BaseModel):
    is_clocked_in: bool
    clock_in_time: Optional[datetime] = None
    last_location: Optional[dict] = None

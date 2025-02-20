from pydantic import BaseModel, UUID4, Field
from typing import Optional
from datetime import datetime
from enum import Enum
from .base import BaseSchema
from .location import LocationPointResponse


class AttendanceStatus(str, Enum):
    ON_TIME = "on_time"
    LATE = "late"
    EARLY_LEAVE = "early_leave"
    ABSENT = "absent"


class AttendanceClockIn(BaseModel):
    status: AttendanceStatus
    location_point_id: Optional[UUID4] = None
    notes: Optional[str] = None


class AttendanceClockOut(BaseModel):
    notes: Optional[str] = None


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
    total_hours: float = Field(..., ge=0)
    status: Optional[AttendanceStatus] = None


class AttendanceResponse(AttendanceBase, BaseSchema):
    check_out_time: Optional[datetime] = None
    total_hours: Optional[float] = None
    location_point: Optional[LocationPointResponse] = None


class AttendanceStatusCheck(BaseModel):
    is_clocked_in: bool
    current_status: Optional[AttendanceStatus] = None
    last_check_in: Optional[datetime] = None
    last_location: Optional[LocationPointResponse] = None

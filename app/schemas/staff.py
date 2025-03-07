from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List
from datetime import datetime
from enum import Enum
from uuid import UUID

class StaffStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    ON_LEAVE = "on_leave"


class LocationAccuracy(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"



class ConnectionStatus(str, Enum):
    ONLINE = "online"
    OFFLINE = "offline"
    UNSTABLE = "unstable"

class LocationPoint(BaseModel):
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    accuracy: float
    accuracy_level: LocationAccuracy
    timestamp: datetime
    battery_level: Optional[int] = Field(None, ge=0, le=100)
    is_moving: Optional[bool] = None
    connection_status: Optional[ConnectionStatus] = None
    speed: Optional[float] = None
    heading: Optional[float] = None
    altitude: Optional[float] = None    


class StaffBase(BaseModel):
    department: Optional[str] = None
    contact_info: Optional[str] = None


class StaffCreate(StaffBase):
    full_name: str
    email: EmailStr
    role: str
    password: str = "Pass@123"
    project_id: UUID


class StaffUpdate(StaffBase):
    status: Optional[StaffStatus] = None
    project_id: Optional[UUID] = None


class StaffLocation(BaseModel):
    staff_id: UUID
    location: LocationPoint
    project_id: Optional[UUID] = None
    task_id: Optional[UUID] = None


class StaffAssignment(BaseModel):
    project_id: UUID
    role: str
    start_date: datetime
    end_date: Optional[datetime] = None


class StaffStats(BaseModel):
    total_tasks_completed: int
    current_tasks: int
    active_time_today: float  # in hours
    last_active: datetime
    current_location: Optional[LocationPoint] = None


class StaffResponse(StaffBase):
    id: UUID
    user_id: UUID
    status: StaffStatus
    current_location: Optional[LocationPoint] = None
    current_task: Optional[UUID] = None
    created_at: datetime
    updated_at: datetime

    user_name: str
    user_email: str
    current_project: Optional[str] = None

    class Config:
        from_attributes = True 

class StaffListResponse(BaseModel):
    items: List[StaffResponse]
    total: int
    page: int
    page_size: int


class StaffFilters(BaseModel):
    search: Optional[str] = None
    status: Optional[StaffStatus] = None
    department: Optional[str] = None
    project_id: Optional[UUID] = None
    location_radius: Optional[float] = None  # in meters
    location_center: Optional[LocationPoint] = None

# Attendance tracking


class AttendanceStatus(str, Enum):
    PRESENT = "present"
    ABSENT = "absent"
    LATE = "late"
    HALF_DAY = "half_day"


class AttendanceRecord(BaseModel):
    staff_id: UUID
    date: datetime
    check_in: Optional[datetime] = None
    check_out: Optional[datetime] = None
    status: AttendanceStatus
    location: LocationPoint
    notes: Optional[str] = None

    class Config:
        from_attributes = True

from sqlalchemy import Column, DateTime, String, Boolean, Float, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import enum
from app.models.base import BaseModel


class AttendanceStatus(str, enum.Enum):
    ON_TIME = "on_time"
    LATE = "late"
    EARLY_LEAVE = "early_leave"
    ABSENT = "absent"


class Attendance(BaseModel):
    __tablename__ = "attendance"

    user_id = Column(UUID(as_uuid=True), nullable=False)
    check_in_time = Column(DateTime, nullable=False)
    check_out_time = Column(DateTime, nullable=True)
    status = Column(SQLEnum(AttendanceStatus), nullable=False)
    location_point_id = Column(UUID(as_uuid=True), nullable=True)
    total_hours = Column(Float, nullable=True)
    notes = Column(String, nullable=True)

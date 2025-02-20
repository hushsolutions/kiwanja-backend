from sqlalchemy import Column, DateTime, String, Float, ForeignKey, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import enum
from .base import BaseModel


class AttendanceStatus(str, enum.Enum):
    ON_TIME = "on_time"
    LATE = "late"
    EARLY_LEAVE = "early_leave"
    ABSENT = "absent"


class Attendance(BaseModel):
    __tablename__ = "attendances"

    user_id = Column(UUID(as_uuid=True), ForeignKey(
        "users.id"), nullable=False)
    check_in_time = Column(DateTime, nullable=False)
    check_out_time = Column(DateTime)
    status = Column(SQLEnum(AttendanceStatus), nullable=False)
    location_point_id = Column(
        UUID(as_uuid=True), ForeignKey("location_points.id"))
    total_hours = Column(Float)
    notes = Column(String)

    # Relationships
    user = relationship("User", back_populates="attendances")
    location_point = relationship("LocationPoint")

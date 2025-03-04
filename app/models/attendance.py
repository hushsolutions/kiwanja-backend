from datetime import datetime
from sqlalchemy import Column, ForeignKey, Enum as SQLAEnum, Date, DateTime, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.models.base import BaseModel

class Attendance(BaseModel):
    __tablename__ = "attendances"

    staff_id = Column(UUID(as_uuid=True), ForeignKey("staffs.id"), nullable=False)
    date = Column(Date, nullable=False)
    check_in = Column(DateTime, nullable=True)
    check_out = Column(DateTime, nullable=True)
    status = Column(SQLAEnum("present", "absent", "late", "half_day", name="attendance_status"), default="present")
    notes = Column(String, nullable=True)

    # Relationships
    staff = relationship("Staff", back_populates="attendance_records")
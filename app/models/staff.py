from geoalchemy2 import Geography
from sqlalchemy import Column, String, ForeignKey, Enum as SQLAEnum, UUID
from sqlalchemy.orm import relationship
from app.models.base import BaseModel
from app.models.attendance import Attendance

class Staff(BaseModel):
    __tablename__ = "staffs"

    user_id = Column(ForeignKey("users.id"), unique=True, nullable=False)
    department = Column(String, nullable=True)
    contact_info = Column(String, nullable=True)
    current_location = Column(Geography('POINT', srid=4326), nullable=True)
    status = Column(SQLAEnum("active", "inactive", "on_leave", name="staff_status"),
                    default="active")
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=True)
    current_task = Column(UUID(as_uuid=True), ForeignKey("tasks.id"), nullable=True)

    # Relationships
    user = relationship("User", back_populates="staff_profile")
    location_history = relationship("LocationHistory", back_populates="staff")
    attendance_records = relationship("Attendance", back_populates="staff")
    project = relationship("Project", foreign_keys=[project_id])
    task = relationship("Task", foreign_keys=[current_task])
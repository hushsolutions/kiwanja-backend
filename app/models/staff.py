from geoalchemy2 import Geography
from sqlalchemy import Column, String, ForeignKey, Enum as SQLAEnum, UUID
from sqlalchemy.orm import relationship
from app.models.base import BaseModel
from app.models.attendance import Attendance
from app.models.associate_tables import staff_tasks

class Staff(BaseModel):
    __tablename__ = "staffs"

    profile_id = Column(UUID(as_uuid=True), ForeignKey("profiles.id", unique=True), nullable=False)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=True)
    role = Column(SQLAEnum("admin", "project_manager", "field_staff",
                           name="staff_role"), nullable=False)
    department = Column(String, nullable=True)
    current_location = Column(Geography('POINT', srid=4326), nullable=True)
    status = Column(SQLAEnum("active", "inactive", "on_leave", name="staff_status"), default="active")


    # Relationships
    notifications = relationship("Notification", back_populates="staff")
    reports = relationship("Report", back_populates="staff")
    metrics = relationship("PerformanceMetric", back_populates="staff")
    assigned_tasks = relationship("Task", secondary=staff_tasks, back_populates="staff")
    profile = relationship("Profile", back_populates="staff", uselist=False)
    managed_projects = relationship("Project", foreign_keys=[project_id], back_populates="manager")
    comments = relationship("Comment", back_populates="staff")
    location_points = relationship("LocationPoint", back_populates="staff")
    attendance_records = relationship("Attendance", back_populates="staff")

    # Many-to-Many Relationships
    tasks = relationship("Task", secondary=staff_tasks, back_populates="staffs")
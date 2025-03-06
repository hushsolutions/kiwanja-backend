from geoalchemy2 import Geography
from sqlalchemy import Column, String, ForeignKey, Enum as SQLAEnum, UUID
from sqlalchemy.orm import relationship
from app.models.base import BaseModel
from app.models.attendance import Attendance
from app.models.associate_tables import staff_tasks, staff_projects

class Staff(BaseModel):
    __tablename__ = "staffs"

    profile_id = Column(UUID(as_uuid=True), ForeignKey("profiles.id"), nullable=False, unique=True)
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
    comments = relationship("Comment", back_populates="staff")
    location_points = relationship("LocationPoint", back_populates="staff")
    attendance_records = relationship("Attendance", back_populates="staff")

    # Many-to-Many Relationships
    projects = relationship("Project", secondary=staff_projects, back_populates="staffs")
    tasks = relationship("Task", secondary=staff_tasks, back_populates="staff")

    # One-to-Many (Staff can manage multiple projects)
    managed_projects = relationship("Project", back_populates="manager")

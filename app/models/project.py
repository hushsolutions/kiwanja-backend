from sqlalchemy import Column, String, ForeignKey, Enum as SQLAEnum, Float, Date, UUID
from sqlalchemy.orm import relationship
from app.models.base import BaseModel
from app.models.associate_tables import staff_projects

class Project(BaseModel):
    __tablename__ = "projects"

    name = Column(String, nullable=False)
    description = Column(String)
    status = Column(SQLAEnum("active", "on_hold", "completed", "delayed",
                             name="project_status"), default="active")
    priority = Column(SQLAEnum("high", "medium", "low",
                               name="priority_level"), default="medium")
    progress = Column(Float, default=0.0)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    location = Column(String)
    manager_id = Column(UUID(as_uuid=True), ForeignKey("staffs.id"), nullable=False)

    # Relationships
    manager = relationship("Staff", back_populates="managed_projects")
    tasks = relationship("Task", back_populates="project")
    geofence = relationship("Geofence", back_populates="project", uselist=False)
    
    # Many-to-Many: A project can have multiple staff members, and a staff can be part of multiple projects 
    staffs = relationship("Staff", secondary=staff_projects, back_populates="projects")



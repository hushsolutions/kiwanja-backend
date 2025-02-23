from sqlalchemy import Column, String, ForeignKey, Enum as SQLAEnum, Float, Date
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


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
    manager_id = Column(ForeignKey("users.id"), nullable=False)

    # Relationships
    manager = relationship("User", back_populates="managed_projects")
    tasks = relationship("Task", back_populates="project")
    members = relationship("ProjectMember", back_populates="project")
    geofences = relationship("Geofence", back_populates="project")


class ProjectMember(BaseModel):
    __tablename__ = "project_members"

    project_id = Column(ForeignKey("projects.id"), nullable=False)
    user_id = Column(ForeignKey("users.id"), nullable=False)
    role = Column(SQLAEnum("manager", "member", name="project_member_role"),
                  default="member")

    # Relationships
    project = relationship("Project", back_populates="members")
    user = relationship("User")

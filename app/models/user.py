from sqlalchemy import Column, String, DateTime, CheckConstraint, ForeignKey, Table
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
from .base import BaseModel, Base

# Association table for user-project relationship
project_members = Table(
    'project_members',
    Base.metadata,
    Column('user_id', UUID(as_uuid=True),
           ForeignKey('users.id'), primary_key=True),
    Column('project_id', UUID(as_uuid=True),
           ForeignKey('projects.id'), primary_key=True),
    Column('role', String, nullable=False),
    Column('created_at', DateTime(timezone=True), server_default=func.now()),
)


class User(BaseModel):
    __tablename__ = "users"

    email = Column(String, unique=True, nullable=False, index=True)
    password_hash = Column(String, nullable=False)
    full_name = Column(String, nullable=False)
    role = Column(
        String,
        CheckConstraint("role IN ('admin', 'project_manager', 'field_staff')"),
        nullable=False,
        default="field_staff"
    )
    department = Column(String(100))
    contact_info = Column(String(255))
    last_login = Column(DateTime)
    deleted_at = Column(DateTime)

    # Relationships
    projects = relationship(
        "Project", secondary=project_members, back_populates="members")
    managed_projects = relationship(
        "Project", back_populates="manager", foreign_keys="Project.manager_id")
    task_assignments = relationship("TaskAssignment", back_populates="user")
    attendances = relationship("Attendance", back_populates="user")
    task_comments = relationship("TaskComment", back_populates="user")
    location_points = relationship("LocationPoint", back_populates="user")

    @property
    def is_active(self):
        return self.deleted_at is None

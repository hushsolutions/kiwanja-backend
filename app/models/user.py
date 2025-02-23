from typing import Optional
from sqlalchemy import Column, String, Boolean, Enum as SQLAEnum
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class User(BaseModel):
    __tablename__ = "users"

    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    full_name = Column(String)
    role = Column(SQLAEnum("admin", "project_manager", "field_staff",
                           name="user_role"), nullable=False)
    is_active = Column(Boolean, default=True)

    # Relationships
    staff_profile = relationship("Staff", back_populates="user", uselist=False)
    managed_projects = relationship("Project", back_populates="manager")
    assigned_tasks = relationship("TaskAssignment", back_populates="user")

from typing import Optional
from sqlalchemy import Column, String, Boolean, Enum as SQLAEnum
from sqlalchemy.orm import relationship
from app.models.base import BaseModel


class Profile(BaseModel):
    __tablename__ = "profiles"

    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    full_name = Column(String)
    contact_info = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)

    # Relationships
    staff = relationship("Staff", back_populates="profile", uselist=False)

from sqlalchemy import Column, Integer, String, DateTime, CheckConstraint, Index
from datetime import datetime
from app.db import Base  # Ensure you have a Base class in db.py

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, nullable=False, index=True)  # Add index for faster lookups
    password_hash = Column(String, nullable=False)
    
    # Ensure role is restricted to specific values
    role = Column(
    String, 
    CheckConstraint("role IN ('admin', 'project_manager', 'field_staff')", name="role_check"), 
    nullable=False, 
    default="field_staff"
)

    
    department = Column(String(100), nullable=True)  # Set max length for department name
    contact_info = Column(String(255), nullable=True)  # Set max length for contact info
    created_at = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime, nullable=True)
    
    # Soft delete: we add deleted_at to keep track of deleted records
    deleted_at = Column(DateTime, nullable=True)
    
    # Index on created_at for performance in queries related to user creation times
    __table_args__ = (
        Index('ix_users_created_at', 'created_at'),
    )

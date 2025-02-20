from sqlalchemy import Column, ForeignKey, String, DateTime, Table
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from .base import Base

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

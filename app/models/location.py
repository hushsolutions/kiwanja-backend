from sqlalchemy import Column, Float, Integer, String, Boolean, ForeignKey, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import enum
from .base import BaseModel


class ConnectionStatus(str, enum.Enum):
    ONLINE = "online"
    OFFLINE = "offline"


class LocationPoint(BaseModel):
    __tablename__ = "location_points"

    user_id = Column(UUID(as_uuid=True), ForeignKey(
        "users.id"), nullable=False)
    project_id = Column(UUID(as_uuid=True), ForeignKey(
        "projects.id"), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    accuracy = Column(Float)
    battery_level = Column(Integer)
    is_check_in = Column(Boolean, default=False)
    check_in_type = Column(String)
    connection_status = Column(SQLEnum(ConnectionStatus), nullable=False)
    synced = Column(Boolean, default=False)
    notes = Column(String)

    # Relationships
    user = relationship("User", back_populates="location_points")
    project = relationship("Project")


class Geofence(BaseModel):
    __tablename__ = "geofences"

    project_id = Column(UUID(as_uuid=True), ForeignKey(
        "projects.id"), nullable=False)
    name = Column(String, nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    radius = Column(Float, nullable=False)

    # Relationships
    project = relationship("Project", back_populates="geofences")

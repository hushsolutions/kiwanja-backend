from sqlalchemy import Column, Float, Integer, String, Boolean, ForeignKey, Enum as SQLEnum, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import enum
from .base import BaseModel


class ConnectionStatus(str, enum.Enum):
    ONLINE = "online"
    OFFLINE = "offline"
    UNSTABLE = "unstable"


class LocationAccuracy(str, enum.Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class LocationPoint(BaseModel):
    __tablename__ = "location_points"

    user_id = Column(UUID(as_uuid=True), ForeignKey(
        "users.id"), nullable=False)
    project_id = Column(UUID(as_uuid=True), ForeignKey(
        "projects.id"), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    accuracy = Column(Float, nullable=False)  # In meters
    accuracy_level = Column(SQLEnum(LocationAccuracy), nullable=False)
    battery_level = Column(Integer)
    connection_status = Column(SQLEnum(ConnectionStatus), nullable=False)
    speed = Column(Float)  # In meters per second
    heading = Column(Float)  # In degrees
    altitude = Column(Float)
    is_moving = Column(Boolean, default=False)
    is_inside_geofence = Column(Boolean)
    nearest_geofence_id = Column(
        UUID(as_uuid=True), ForeignKey("geofences.id"))
    device_info = Column(JSON)
    network_info = Column(JSON)
    distance_from_last = Column(Float)  # Distance from last point in meters
    time_since_last = Column(Float)  # Time since last update in seconds

    # Relationships
    user = relationship("User", back_populates="location_points")
    project = relationship("Project")
    nearest_geofence = relationship("Geofence")


class Geofence(BaseModel):
    __tablename__ = "geofences"

    project_id = Column(UUID(as_uuid=True), ForeignKey(
        "projects.id"), nullable=False)
    name = Column(String, nullable=False)
    description = Column(String)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    radius = Column(Float, nullable=False)  # In meters
    is_active = Column(Boolean, default=True)

    # Relationships
    project = relationship("Project", back_populates="geofences")

from sqlalchemy import Column, String, ForeignKey, Enum as SQLAEnum, Float, DateTime
from sqlalchemy.orm import relationship
from geoalchemy2 import Geography
from app.models.base import BaseModel


class LocationHistory(BaseModel):
    __tablename__ = "location_histories"

    staff_id = Column(ForeignKey("staff.id"), nullable=False)
    location = Column(Geography(geometry_type='POINT',
                      srid=4326), nullable=False)
    timestamp = Column(DateTime, nullable=False)

    # Relationships
    staff = relationship("Staff", back_populates="location_history")


class Geofence(BaseModel):
    __tablename__ = "geofences"

    project_id = Column(ForeignKey("projects.id"), nullable=False)
    name = Column(String, nullable=False)
    type = Column(SQLAEnum("work_site", "restricted", "checkpoint",
                           name="geofence_type"), nullable=False)
    center = Column(Geography(geometry_type='POINT',
                    srid=4326), nullable=False)
    radius = Column(Float, nullable=False)  # in meters
    alert_type = Column(SQLAEnum("entry_exit", "entry", "exit", "none",
                                 name="alert_type"), default="entry_exit")

    # Relationships
    project = relationship("Project", back_populates="geofences")


class Attendance(BaseModel):
    __tablename__ = "attendance"

    staff_id = Column(ForeignKey("staff.id"), nullable=False)
    check_in = Column(DateTime, nullable=False)
    check_out = Column(DateTime, nullable=True)
    location = Column(Geography(geometry_type='POINT',
                      srid=4326), nullable=False)
    status = Column(SQLAEnum("present", "absent", "late",
                             name="attendance_status"), nullable=False)

    # Relationships
    staff = relationship("Staff", back_populates="attendance_records")

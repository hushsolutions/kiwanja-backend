from typing import List, Optional, Dict
from datetime import datetime, timedelta
from sqlalchemy import and_, func, desc
from pydantic import UUID4
from sqlalchemy.orm import Session
from app.models.location import LocationPoint
from app.models.project import Project
from app.models.location import Geofence
from app.schemas.location import (
    LocationPointCreate,
    LocationUpdateBatch,
    UserLocationStatus,
    ProjectLocationSummary,
    ConnectionStatus
)
from .base import CRUDBase


class LocationTrackingService:
    def record_location(
        self, db: Session, *, location_in: LocationPointCreate
    ) -> LocationPoint:
        """Record a single location point"""
        # Get last location to calculate distance and time difference
        last_location = self.get_user_last_location(
            db, user_id=location_in.user_id
        )

        # Create new location point
        db_obj = LocationPoint(**location_in.model_dump())

        if last_location:
            # Calculate distance from last point
            db_obj.distance_from_last = self.calculate_distance(
                last_location.latitude, last_location.longitude,
                location_in.latitude, location_in.longitude
            )
            # Calculate time since last update
            db_obj.time_since_last = (
                datetime.utcnow() - last_location.created_at
            ).total_seconds()

        # Check if point is within any project geofences
        geofence_check = self.check_geofences(
            db, project_id=location_in.project_id,
            latitude=location_in.latitude,
            longitude=location_in.longitude
        )
        db_obj.is_inside_geofence = geofence_check['inside']
        db_obj.nearest_geofence_id = geofence_check['nearest_id']

        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def record_batch_locations(
        self, db: Session, *, batch_in: LocationUpdateBatch
    ) -> List[LocationPoint]:
        """Record multiple location points in batch"""
        locations = []
        for location_in in batch_in.locations:
            location = self.record_location(db, location_in=location_in)
            locations.append(location)
        return locations

    def get_user_last_location(
        self, db: Session, *, user_id: UUID4
    ) -> Optional[LocationPoint]:
        """Get user's last recorded location"""
        return db.query(LocationPoint).filter(
            LocationPoint.user_id == user_id
        ).order_by(desc(LocationPoint.created_at)).first()

    def get_user_location_status(
        self, db: Session, *, user_id: UUID4
    ) -> UserLocationStatus:
        """Get comprehensive status of user's location"""
        latest_location = self.get_user_last_location(db, user_id=user_id)

        # Define thresholds
        OFFLINE_THRESHOLD = timedelta(minutes=5)
        UNSTABLE_THRESHOLD = timedelta(minutes=2)

        now = datetime.utcnow()
        last_seen = latest_location.created_at if latest_location else None

        # Determine connection status
        if not last_seen or (now - last_seen) > OFFLINE_THRESHOLD:
            connection_status = ConnectionStatus.OFFLINE
        elif (now - last_seen) > UNSTABLE_THRESHOLD:
            connection_status = ConnectionStatus.UNSTABLE
        else:
            connection_status = ConnectionStatus.ONLINE

        return UserLocationStatus(
            user_id=user_id,
            latest_location=latest_location,
            connection_status=connection_status,
            last_seen=last_seen or now,
            is_active=connection_status != ConnectionStatus.OFFLINE,
            current_project_id=latest_location.project_id if latest_location else None,
            battery_level=latest_location.battery_level if latest_location else None,
            is_inside_geofence=latest_location.is_inside_geofence if latest_location else None,
            nearest_geofence_name=self.get_geofence_name(
                db, latest_location.nearest_geofence_id
            ) if latest_location and latest_location.nearest_geofence_id else None
        )

    def get_project_location_summary(
        self, db: Session, *, project_id: UUID4
    ) -> ProjectLocationSummary:
        """Get real-time location summary for a project"""
        # Get all users assigned to project
        project = db.query(Project).filter(Project.id == project_id).first()
        if not project:
            raise ValueError("Project not found")

        user_statuses = []
        active_count = 0
        inside_geofence_count = 0
        outside_geofence_count = 0
        offline_count = 0

        for user in project.members:
            status = self.get_user_location_status(db, user_id=user.id)
            user_statuses.append(status)

            if status.is_active:
                active_count += 1
            if status.connection_status == ConnectionStatus.OFFLINE:
                offline_count += 1
            if status.is_inside_geofence:
                inside_geofence_count += 1
            elif status.is_inside_geofence is False:  # Explicitly False, not None
                outside_geofence_count += 1

        return ProjectLocationSummary(
            project_id=project_id,
            active_users=active_count,
            total_users=len(project.members),
            users_inside_geofence=inside_geofence_count,
            users_outside_geofence=outside_geofence_count,
            offline_users=offline_count,
            user_statuses=user_statuses
        )

    @staticmethod
    def calculate_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate distance between two points using Haversine formula"""
        from math import radians, sin, cos, sqrt, atan2

        R = 6371000  # Earth's radius in meters

        lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
        dlat = lat2 - lat1
        dlon = lon2 - lon1

        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
        c = 2 * atan2(sqrt(a), sqrt(1-a))
        distance = R * c

        return distance

    def check_geofences(
        self, db: Session, *, project_id: UUID4, latitude: float, longitude: float
    ) -> Dict:
        """Check if point is within any project geofences"""
        geofences = db.query(Geofence).filter(
            Geofence.project_id == project_id
        ).all()

        inside_any = False
        nearest_id = None
        min_distance = float('inf')

        for geofence in geofences:
            distance = self.calculate_distance(
                latitude, longitude,
                geofence.latitude, geofence.longitude
            )

            if distance <= geofence.radius:
                inside_any = True
                nearest_id = geofence.id
                break

            if distance < min_distance:
                min_distance = distance
                nearest_id = geofence.id

        return {
            "inside": inside_any,
            "nearest_id": nearest_id,
            "distance": min_distance if not inside_any else 0
        }

    def get_geofence_name(
        self, db: Session, *, geofence_id: UUID4
    ) -> Optional[str]:
        """Get geofence name by ID"""
        if not geofence_id:
            return None

        geofence = db.query(Geofence).filter(
            Geofence.id == geofence_id
        ).first()
        return geofence.name if geofence else None


location_tracking_service = LocationTrackingService()

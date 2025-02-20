from typing import Optional, List
from datetime import datetime, timedelta
from sqlalchemy import and_, or_, desc
from sqlalchemy.orm import Session
from app.models.location import LocationPoint
from app.models.project import Project
from app.models.user import User
from app.schemas.location import (
    LocationPointCreate,
    UserLocationStatus,
    ProjectLocationSummary,
    ConnectionStatus
)


class LocationTrackingService:
    def record_location(
        self,
        db: Session,
        *,
        location_in: LocationPointCreate
    ) -> LocationPoint:
        """Record a new location point"""
        # Calculate distance from last point
        last_location = self.get_last_location(db, user_id=location_in.user_id)

        # Create location point
        db_obj = LocationPoint(
            **location_in.model_dump(),
            distance_from_last=self._calculate_distance(
                last_location, location_in
            ) if last_location else None,
            time_since_last=(
                datetime.utcnow() - last_location.created_at
            ).total_seconds() if last_location else None
        )

        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def get_user_location_status(
        self,
        db: Session,
        *,
        user_id: str
    ) -> Optional[UserLocationStatus]:
        """Get user's current location status"""
        # Get latest location
        latest_location = self.get_last_location(db, user_id=user_id)
        if not latest_location:
            return None

        # Calculate status
        now = datetime.utcnow()
        time_diff = now - latest_location.created_at

        # Define thresholds
        OFFLINE_THRESHOLD = timedelta(minutes=15)
        UNSTABLE_THRESHOLD = timedelta(minutes=5)

        if time_diff > OFFLINE_THRESHOLD:
            connection_status = ConnectionStatus.OFFLINE
        elif time_diff > UNSTABLE_THRESHOLD:
            connection_status = ConnectionStatus.UNSTABLE
        else:
            connection_status = latest_location.connection_status

        return UserLocationStatus(
            user_id=user_id,
            last_location=latest_location,
            connection_status=connection_status,
            last_seen=latest_location.created_at,
            is_active=connection_status != ConnectionStatus.OFFLINE,
            current_project_id=latest_location.project_id,
            battery_level=latest_location.battery_level,
            is_inside_geofence=latest_location.is_inside_geofence,
            device_info=latest_location.device_info
        )

    def get_project_location_summary(
        self,
        db: Session,
        *,
        project_id: str
    ) -> Optional[ProjectLocationSummary]:
        """Get project location summary"""
        # Get project and its members
        project = db.query(Project).filter(Project.id == project_id).first()
        if not project:
            return None

        # Get status for all project members
        user_statuses = []
        active_users = 0
        offline_users = 0
        inside_geofence = 0

        for member in project.members:
            status = self.get_user_location_status(db, user_id=str(member.id))
            if status:
                user_statuses.append(status)
                if status.is_active:
                    active_users += 1
                if status.connection_status == ConnectionStatus.OFFLINE:
                    offline_users += 1
                if status.is_inside_geofence:
                    inside_geofence += 1

        return ProjectLocationSummary(
            project_id=project_id,
            active_users=active_users,
            total_users=len(project.members),
            users_inside_geofence=inside_geofence,
            offline_users=offline_users,
            user_statuses=user_statuses
        )

    def get_last_location(
        self,
        db: Session,
        *,
        user_id: str
    ) -> Optional[LocationPoint]:
        """Get user's last recorded location"""
        return db.query(LocationPoint).filter(
            LocationPoint.user_id == user_id
        ).order_by(desc(LocationPoint.created_at)).first()

    def verify_project_access(
        self,
        db: Session,
        *,
        project_id: str,
        user_id: str
    ) -> bool:
        """Verify if user has access to project"""
        return db.query(Project).filter(
            and_(
                Project.id == project_id,
                or_(
                    Project.manager_id == user_id,
                    Project.members.any(id=user_id)
                )
            )
        ).first() is not None

    def _calculate_distance(
        self,
        last_location: LocationPoint,
        new_location: LocationPointCreate
    ) -> float:
        """Calculate distance between two points in meters"""
        from math import sin, cos, sqrt, atan2, radians

        R = 6371000  # Earth's radius in meters

        lat1 = radians(last_location.latitude)
        lon1 = radians(last_location.longitude)
        lat2 = radians(new_location.latitude)
        lon2 = radians(new_location.longitude)

        dlat = lat2 - lat1
        dlon = lon2 - lon1

        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
        c = 2 * atan2(sqrt(a), sqrt(1-a))
        distance = R * c

        return round(distance, 2)


location_tracking_service = LocationTrackingService()

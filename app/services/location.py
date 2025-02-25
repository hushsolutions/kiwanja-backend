from typing import List, Optional, Tuple
from datetime import datetime
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import func
from geoalchemy2.functions import ST_DWithin, ST_Distance, ST_AsGeoJSON
from app.models.location import Geofence, LocationPoint
from app.models.staff import Staff
from app.schemas.location import (
    GeofenceCreate, GeofenceUpdate, LocationUpdate,
    GeofenceAlert, GeofenceFilters
)


class LocationService:
    @staticmethod
    async def create_geofence(db: Session, geofence_data: GeofenceCreate) -> Geofence:
        # Create geofence polygon/circle
        center_point = f'POINT({geofence_data.longitude} {geofence_data.latitude})'

        db_geofence = Geofence(
            project_id=geofence_data.project_id,
            name=geofence_data.name,
            type=geofence_data.type,
            center=func.ST_GeographyFromText(center_point),
            radius=geofence_data.radius,
            alert_type=geofence_data.alert_type
        )
        db.add(db_geofence)
        await db.commit()
        await db.refresh(db_geofence)
        return db_geofence

    @staticmethod
    async def check_geofence_violations(
        db: Session,
        location_update: LocationUpdate
    ) -> List[GeofenceAlert]:
        alerts = []
        point = f'POINT({location_update.longitude} {location_update.latitude})'

        # Get all relevant geofences
        geofences = await db.query(Geofence).filter(
            Geofence.is_active == True,
            ST_DWithin(
                Geofence.center,
                func.ST_GeographyFromText(point),
                Geofence.radius * 2  # Check slightly larger area
            )
        ).all()

        for geofence in geofences:
            # Check if point is inside geofence
            is_inside = await db.query(
                func.ST_DWithin(
                    Geofence.center,
                    func.ST_GeographyFromText(point),
                    Geofence.radius
                )
            ).filter(Geofence.id == geofence.id).scalar()

            # Get previous location to determine entry/exit
            prev_location = await db.query(LocationPoint).filter(
                LocationPoint.staff_id == location_update.staff_id
            ).order_by(LocationPoint.timestamp.desc()).first()

            if prev_location:
                prev_point = prev_location.location
                was_inside = await db.query(
                    func.ST_DWithin(
                        Geofence.center,
                        prev_point,
                        Geofence.radius
                    )
                ).filter(Geofence.id == geofence.id).scalar()

                # Check for entry/exit based on geofence alert type
                if geofence.alert_type in ["entry_exit", "entry"] and not was_inside and is_inside:
                    alerts.append(GeofenceAlert(
                        geofence_id=geofence.id,
                        staff_id=location_update.staff_id,
                        type="entry",
                        timestamp=datetime.now()
                    ))
                elif geofence.alert_type in ["entry_exit", "exit"] and was_inside and not is_inside:
                    alerts.append(GeofenceAlert(
                        geofence_id=geofence.id,
                        staff_id=location_update.staff_id,
                        type="exit",
                        timestamp=datetime.now()
                    ))

        return alerts

    @staticmethod
    async def update_staff_location(
        db: Session,
        staff_id: UUID,
        location_update: LocationUpdate
    ) -> Tuple[Staff, List[GeofenceAlert]]:
        # Update staff location
        point = f'POINT({location_update.longitude} {location_update.latitude})'
        staff = await db.query(Staff).filter(Staff.id == staff_id).first()

        if not staff:
            raise ValueError("Staff not found")

        # Record location history
        location_point = LocationPoint(
            staff_id=staff_id,
            location=func.ST_GeographyFromText(point),
            accuracy=location_update.accuracy,
            timestamp=datetime.now(),
            battery_level=location_update.battery_level,
            is_moving=location_update.is_moving
        )
        db.add(location_point)

        # Update staff current location
        staff.current_location = func.ST_GeographyFromText(point)
        staff.last_location_update = datetime.now()

        # Check for geofence violations
        alerts = await LocationService.check_geofence_violations(db, location_update)

        await db.commit()
        await db.refresh(staff)

        return staff, alerts

    @staticmethod
    async def get_nearby_staff(
        db: Session,
        latitude: float,
        longitude: float,
        radius: float,  # in meters
        project_id: Optional[UUID] = None
    ) -> List[Staff]:
        point = f'POINT({longitude} {latitude})'
        query = db.query(Staff).filter(
            ST_DWithin(
                Staff.current_location,
                func.ST_GeographyFromText(point),
                radius
            )
        )

        if project_id:
            query = query.filter(Staff.project_id == project_id)

        return await query.all()

    @staticmethod
    async def get_staff_route(
        db: Session,
        staff_id: UUID,
        start_time: datetime,
        end_time: datetime
    ) -> List[dict]:
        points = await db.query(
            LocationPoint.timestamp,
            func.ST_AsGeoJSON(LocationPoint.location)
        ).filter(
            LocationPoint.staff_id == staff_id,
            LocationPoint.timestamp.between(start_time, end_time)
        ).order_by(LocationPoint.timestamp).all()

        return [{
            "timestamp": point.timestamp,
            "location": point.st_asgeojson
        } for point in points]

    async def get_geofence(db: Session, geofence_id: UUID):
        return await db.query(Geofence).filter(Geofence.id == geofence_id).first()

    async def get_geofences(db: Session, filters: GeofenceFilters, skip: int = 0, limit: int = 100):
        query = db.query(Geofence)
        # Apply filters
        if filters.project_id:
            query = query.filter(Geofence.project_id == filters.project_id)
        if filters.type:
            query = query.filter(Geofence.type == filters.type)
        if filters.active_only:
            query = query.filter(Geofence.is_active == True)
        # Return paginated results
        return await query.offset(skip).limit(limit).all()

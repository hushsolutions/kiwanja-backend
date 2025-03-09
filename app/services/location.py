from typing import List, Optional, Tuple, Dict, Any
from datetime import datetime
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import func
from geoalchemy2.functions import ST_DWithin, ST_Distance, ST_AsGeoJSON
from app.models.location import Geofence, LocationPoint
from app.models.project import Project
from app.models.staff import Staff
from app.schemas.location import (
    GeofenceCreate, GeofenceUpdate, LocationUpdate,
    GeofenceAlert, GeofenceFilters
)
from app.core.websocket.location_connection_manager import location_manager

class LocationService:
    @staticmethod
    def create_geofence(db: Session, geofence_data: GeofenceCreate) -> Geofence:
        # Create geofence polygon/circle
        center_point = f'POINT({geofence_data.coordinates.longitude} {geofence_data.coordinates.latitude})'

        db_geofence = Geofence(
            project_id=geofence_data.project_id,
            name=geofence_data.name,
            description=geofence_data.description,
            type=geofence_data.type,
            center=func.ST_GeographyFromText(center_point),
            latitude=geofence_data.coordinates.latitude,
            longitude=geofence_data.coordinates.longitude,
            radius=geofence_data.radius,
            alert_type=geofence_data.alert_type
        )
        db.add(db_geofence)
        db.commit()
        db.refresh(db_geofence)
        return db_geofence

    @staticmethod
    async def check_geofence_violations(
        db: Session,
        location_update: LocationUpdate
    ) -> List[GeofenceAlert]:
        alerts = []
        point = f'POINT({location_update.coordinates.longitude} {location_update.coordinates.latitude})'

        # Get all relevant geofences
        geofences = db.query(Geofence).filter(
            Geofence.is_active == True,
            ST_DWithin(
                Geofence.center,
                func.ST_GeographyFromText(point),
                Geofence.radius
            )
        ).all()

        for geofence in geofences:
            # Check if point is inside geofence
            is_inside = db.query(
                func.ST_DWithin(
                    Geofence.center,
                    func.ST_GeographyFromText(point),
                    Geofence.radius
                )
            ).filter(Geofence.id == geofence.id).scalar()

            # Get previous location to determine entry/exit
            prev_location = db.query(LocationPoint).filter(
                LocationPoint.staff_id == location_update.staff_id
            ).order_by(LocationPoint.timestamp.desc()).first()

            if prev_location:
                prev_point = f'POINT({prev_location.longitude} {prev_location.latitude})'
                was_inside = db.query(
                    func.ST_DWithin(
                        Geofence.center,
                        func.ST_GeographyFromText(prev_point),
                        Geofence.radius
                    )
                ).filter(Geofence.id == geofence.id).scalar()

                # Check for entry/exit based on geofence alert type
                if geofence.alert_type in ["entry_exit", "entry"] and not was_inside and is_inside:
                    alert = GeofenceAlert(
                        id=UUID(int=0),  # Add a placeholder ID - will be generated properly in DB
                        geofence_id=geofence.id,
                        staff_id=location_update.staff_id,
                        alert_type="entry",
                        timestamp=datetime.now(),
                        coordinates=location_update.coordinates,
                        metadata={}
                    )
                    alerts.append(alert)
                    
                    # This will be handled by the caller
                    # await location_manager.broadcast_geofence_alert(alert)
                    
                elif geofence.alert_type in ["entry_exit", "exit"] and was_inside and not is_inside:
                    alert = GeofenceAlert(
                        id=UUID(int=0),  # Add a placeholder ID
                        geofence_id=geofence.id,
                        staff_id=location_update.staff_id,
                        alert_type="exit",
                        timestamp=datetime.now(),
                        coordinates=location_update.coordinates,
                        metadata={}
                    )
                    alerts.append(alert)
                    
                    # This will be handled by the caller
                    # await location_manager.broadcast_geofence_alert(alert)

        return alerts

    @staticmethod
    async def update_staff_location(
        db: Session,
        current_staff: Staff,
        location_update: LocationUpdate
    ) -> Tuple[Staff, List[GeofenceAlert]]:
        # Update staff location
        point = f'POINT({location_update.coordinates.longitude} {location_update.coordinates.latitude})'

        # Record location history
        location_point = LocationPoint(
            staff_id=current_staff.id,
            accuracy=location_update.metadata.accuracy,
            battery_level=location_update.metadata.battery_level,
            is_moving=location_update.metadata.is_moving,
            connection_status=location_update.metadata.connection_status,
            speed=location_update.metadata.speed,
            heading=location_update.metadata.heading,
            altitude=location_update.metadata.altitude,
            is_inside_geofence=True,
            nearest_geofence_id=None,
            latitude=location_update.coordinates.latitude,
            longitude=location_update.coordinates.longitude,
            accuracy_level=location_update.metadata.accuracy_level,
            device_info=location_update.device_info,
            network_info=location_update.network_info,
            distance_from_last=0,
            time_since_last=0
        )
        db.add(location_point)

        # Update staff current location
        current_staff.current_location = func.ST_GeographyFromText(point)

        # Check for geofence violations - make sure to await this
        alerts = await LocationService.check_geofence_violations(db, location_update)

        db.commit()
        db.refresh(current_staff)
        
        # Broadcast location update via websocket - this must be awaited by the caller
        # await location_manager.broadcast_location_update(current_staff.id, location_update, alerts)

        return current_staff, alerts

    @staticmethod
    async def get_nearby_staff(
        db: Session,
        latitude: float,
        longitude: float,
        radius: float,  # in meters
        project_id: Optional[UUID] = None
    ) -> List[Dict[str, Any]]:
        point = f'POINT({longitude} {latitude})'
        query = db.query(
            Staff,
            func.ST_Distance(
                Staff.current_location,
                func.ST_GeographyFromText(point)
            ).label('distance')
        ).filter(
            Staff.current_location.isnot(None),
            ST_DWithin(
                Staff.current_location,
                func.ST_GeographyFromText(point),
                radius
            )
        )

        if project_id:
            query = query.filter(Staff.project_id == project_id)

        results = await query.all()
        
        # Format the results with additional information
        nearby_staff = []
        for staff, distance in results:
            # Get location details from the geography point
            location_data = await db.query(
                func.ST_AsGeoJSON(Staff.current_location)
            ).filter(Staff.id == staff.id).scalar()
            
            try:
                # Parse the GeoJSON to get latitude and longitude
                import json
                geo_data = json.loads(location_data)
                coordinates = geo_data.get('coordinates', [0, 0])
                longitude, latitude = coordinates
                
                # Get the user information
                user = staff.user if hasattr(staff, 'user') else None
                
                nearby_staff.append({
                    "id": str(staff.id),
                    "user_id": str(staff.user_id),
                    "user_name": user.full_name if user else "Unknown",
                    "user_email": user.email if user else "No email",
                    "department": staff.department,
                    "status": staff.status,
                    "current_location": {
                        "latitude": latitude,
                        "longitude": longitude,
                        "accuracy": None,  # Would need to join with LocationPoint for this
                        "accuracy_level": None,
                        "timestamp": staff.last_location_update.isoformat() if staff.last_location_update else None,
                        "battery_level": None,
                        "is_moving": None
                    },
                    "distance": float(distance),
                    "last_update": staff.last_location_update.isoformat() if staff.last_location_update else None,
                    "current_project": str(staff.project_id) if staff.project_id else None
                })
            except Exception as e:
                print(f"Error processing staff location: {str(e)}")
                continue
                
        return nearby_staff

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

        route = []
        for point in points:
            try:
                import json
                geo_data = json.loads(point.st_asgeojson)
                coordinates = geo_data.get('coordinates', [0, 0])
                longitude, latitude = coordinates
                
                route.append({
                    "timestamp": point.timestamp.isoformat(),
                    "location": {
                        "latitude": latitude,
                        "longitude": longitude
                    }
                })
            except Exception as e:
                print(f"Error processing route point: {str(e)}")
                continue
                
        return route

    @staticmethod
    async def get_geofence(db: Session, geofence_id: UUID):
        return await db.query(Geofence).filter(Geofence.id == geofence_id).first()

    @staticmethod
    def get_geofences(db: Session, staff: Staff, filters: GeofenceFilters, skip: int = 0, limit: int = 100) -> List[Geofence]:
        query = db.query(Geofence)
        # Apply filters

        # scope projects to the staff's projects
        projects: List[Project] = staff.managed_projects
        if projects:
            query = query.filter(Geofence.project_id.in_(
                [project.id for project in projects]
            ))

        if filters.project_id:
            query = query.filter(Geofence.project_id == filters.project_id)
        if filters.type:
            query = query.filter(Geofence.type == filters.type)
        if filters.active_only:
            query = query.filter(Geofence.is_active == True)
        # Return paginated results
        return query.offset(skip).limit(limit).all()
    
    @staticmethod
    def get_geofences_by_staff_id(db: Session, staff: Staff) -> List[Geofence]:
        projects: List[Project] = staff.projects
        geofences: List[Geofence] = []
        for project in projects:
            geofences.append(project.geofence)
        return geofences
        
    @staticmethod
    async def update_geofence(db: Session, geofence_id: UUID, geofence_data: GeofenceUpdate):
        db_geofence: Geofence = await db.query(Geofence).filter(
            Geofence.id == geofence_id
        ).first()
        
        if not db_geofence:
            return None
            
        for field, value in geofence_data.model_dump().items():
            if value is not None and field != "coordinates":
                setattr(db_geofence, field, value)
            
        # Update coordinates if provided
        if geofence_data.coordinates:
            center_point = f'POINT({geofence_data.coordinates.longitude} {geofence_data.coordinates.latitude})'
            db_geofence.center = func.ST_GeographyFromText(center_point)
        
        await db.commit()
        await db.refresh(db_geofence)
        return db_geofence
        
    @staticmethod
    async def get_geofence_analytics(
        db: Session,
        geofence_id: UUID,
        start_time: datetime,
        end_time: datetime
    ):
        """Get analytics for a specific geofence for a time period"""
        # Get the geofence
        geofence = await db.query(Geofence).filter(Geofence.id == geofence_id).first()
        if not geofence:
            return None
            
        # TODO: Implement geofence analytics with occupancy tracking,
        # entry/exit logs, and other metrics
        
        # This would require additional database tables and queries
        # to track staff entries and exits from geofences
        
        # For now, return a placeholder
        return {
            "geofence_id": str(geofence_id),
            "period_start": start_time.isoformat(),
            "period_end": end_time.isoformat(),
            "total_entries": 0,
            "total_exits": 0,
            "average_stay_duration": 0,
            "peak_occupancy": 0,
            "current_occupants": 0,
            "entry_exit_logs": []
        }
import hashlib
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import or_, func
from geoalchemy2 import Geography
from app.models.project import Project
from app.models.staff import Staff
from app.models.task import Task
from app.models.location import LocationPoint
from app.models.attendance import Attendance
from app.models.profile import Profile
from app.schemas.staff import (
    StaffCreate, StaffUpdate, StaffLocation,
    StaffFilters, AttendanceRecord
)
from app.services.auth import AuthService

class StaffService:
    @staticmethod
    def create_staff(db: Session, current_staff: Staff, staff_data: StaffCreate) -> Staff:
        # check if Staff already exists
        profile: Profile = db.query(Profile).filter(Profile.email == staff_data.email).first()
        if profile:
            raise ValueError("Profile already exists")
        
        # create user first
        profile = Profile(
            email=staff_data.email,
            full_name=staff_data.full_name,
            hashed_password=AuthService.get_password_hash(staff_data.password),
            contact_info=staff_data.contact_info
        )
        # dont save user to db yet
        db.add(profile)

        try:
            db.flush()  # Assigns profile.id without committing
        except Exception as e:
            db.rollback()
            raise ValueError(f"Error creating user: {str(e)}")

        # create staff
        staff = Staff(
            profile_id=profile.id,
            role=staff_data.role,
            department=staff_data.department,
            status="active"
        )

        # add staff to project
        project = db.query(Project).filter(Project.id == staff_data.project_id).first()
        project.staffs.append(staff)

        profile.staff = staff

        db.commit()
        db.refresh(staff)
        return staff


    @staticmethod
    async def update_staff(
        db: Session,
        staff_id: UUID,
        staff_data: StaffUpdate
    ) -> Optional[Staff]:
        db_staff = await db.query(Staff).filter(Staff.id == staff_id).first()
        if not db_staff:
            return None

        # Update staff attributes
        for field, value in staff_data.model_dump(exclude_unset=True).items():
            setattr(db_staff, field, value)

        await db.commit()
        await db.refresh(db_staff)
        return db_staff

    @staticmethod
    def get_staff(db: Session, staff_id: UUID) -> Optional[Staff]:
        return db.query(Staff).filter(Staff.id == staff_id).first()

    @staticmethod
    def get_staff_list(db: Session, current_staff: Staff, filters: StaffFilters, skip: int = 0, limit: int = 100):
        """Get a list of staff members who are field staff within the projects of the current staff project manager."""

        # Collect all project IDs associated with the current staff
        project_ids = [project.id for project in current_staff.managed_projects]

        # Start query with filtering only 'field_staff' within the current staff's projects
        query = db.query(Staff).filter(
            Staff.role == "field_staff",  # Ensure only field staff are selected
            Staff.projects.any(Project.id.in_(project_ids))  # Ensure staff belong to the same projects
        )

        # Apply additional filters
        if filters.status:
            query = query.filter(Staff.status == filters.status)
        if filters.department:
            query = query.filter(Staff.department == filters.department)

        # Get total count before pagination
        total = query.count()

        # Apply pagination
        query = query.offset(skip).limit(limit)
        staff_members = query.all()

        # Build the response list
        result = []
        for staff in staff_members:
            # Handle the current_location field
            current_location = None
            if staff.current_location is not None:
                # Default values if location data isn't available
                current_location = {
                    "latitude": 0.0,
                    "longitude": 0.0,
                    "accuracy": 10.0,
                    "accuracy_level": "MEDIUM",
                    "timestamp": datetime.now().isoformat(),
                    "battery_level": 100,
                    "is_moving": False
                }
                
                # Try to extract coordinates if possible
                try:
                    # Get latest location point for more details
                    latest_point = db.query(LocationPoint).filter(
                        LocationPoint.staff_id == staff.id
                    ).order_by(LocationPoint.created_at.desc()).first()
                    
                    if latest_point:
                        current_location = {
                            "latitude": latest_point.latitude,
                            "longitude": latest_point.longitude,
                            "accuracy": latest_point.accuracy,
                            "accuracy_level": latest_point.accuracy_level,
                            "timestamp": latest_point.created_at.isoformat(),
                            "battery_level": latest_point.battery_level or 100,
                            "is_moving": latest_point.is_moving or False
                        }
                except Exception as e:
                    print(f"Error extracting location data: {e}")
            
            staff_dict = {
                "id": staff.id,
                "user_id": staff.id,
                "status": staff.status,
                "current_location": current_location,
                "department": staff.department,
                "contact_info": staff.profile.contact_info,
                "created_at": staff.created_at,
                "updated_at": staff.updated_at,
                "user_name": staff.profile.full_name,
                "user_email": staff.profile.email,
                "current_project": staff.projects[0].name if staff.projects else None
            }
            result.append(staff_dict)

        return result, total

  
    @staticmethod
    def update_location(
        db: Session,
        location_data: StaffLocation
    ) -> Optional[Staff]:
        db_staff: Staff = db.query(Staff).filter(Staff.id == location_data.staff_id).first()
        if not db_staff:
            return None

        # Update current location
        location_point = f'POINT({location_data.location.longitude} {location_data.location.latitude})'
        db_staff.current_location = func.ST_GeographyFromText(location_point)

        # Create location history record
        location_history = LocationPoint(
            latitude=location_data.location.latitude,
            longitude=location_data.location.longitude,
            accuracy=location_data.location.accuracy,
            accuracy_level=location_data.location.accuracy_level,
            battery_level=location_data.location.battery_level,
            connection_status=location_data.location.connection_status,
            speed=location_data.location.speed,
            heading=location_data.location.heading,
            altitude=location_data.location.altitude,
            is_moving=location_data.location.is_moving,

            # TODO: add these fields
            
            # is_inside_geofence=location_data.location.is_inside_geofence,
            # nearest_geofence_id=location_data.location.nearest_geofence_id,
            # device_info=location_data.location.device_info,
            # network_info=location_data.location.network_info,
            # distance_from_last=location_data.location.distance_from_last,
            # time_since_last=location_data.location.time_since_last,
        )

        db_staff.location_points.append(location_history)
        db.add(location_history)
            

        db.commit()
        db.refresh(db_staff)
        return db_staff

    @staticmethod
    def record_attendance(
        db: Session,
        current_staff: Staff,
        attendance_data: AttendanceRecord
    ) -> AttendanceRecord:
        # Create attendance record
        db_attendance : Attendance = Attendance(
            staff_id=attendance_data.staff_id,
            date=attendance_data.date,
            check_in=attendance_data.check_in,
            check_out=attendance_data.check_out,
            status=attendance_data.status,
            notes=attendance_data.notes
        )
        # update staff location
        current_staff.current_location = func.ST_GeographyFromText(f'POINT({attendance_data.location.longitude} {attendance_data.location.latitude})')

        # update location history
        location_history = LocationPoint(
            latitude=attendance_data.location.latitude,
            longitude=attendance_data.location.longitude,
            accuracy=attendance_data.location.accuracy,
            accuracy_level=attendance_data.location.accuracy_level,
            battery_level=attendance_data.location.battery_level,
            connection_status=attendance_data.location.connection_status or "online",
            # speed=attendance_data.location.speed,
            # heading=attendance_data.location.heading,
            # altitude=attendance_data.location.altitude,
            # is_moving=attendance_data.location.is_moving,   
            # is_inside_geofence=attendance_data.location.is_inside_geofence,
            # nearest_geofence_id=attendance_data.location.nearest_geofence_id,
            # device_info=attendance_data.location.device_info,
            # network_info=attendance_data.location.network_info,
            # distance_from_last=attendance_data.location.distance_from_last,
            # time_since_last=attendance_data.location.time_since_last,
        )   
        current_staff.location_points.append(location_history)
        db.add(location_history)

        db.add(db_attendance)
        db.commit()
        db.refresh(db_attendance)
        return db_attendance

    @staticmethod
    def get_staff_stats(db: Session, staff_id: UUID) -> dict:
        """Get comprehensive staff statistics"""
        db_staff = db.query(Staff).filter(Staff.id == staff_id).first()
        if not db_staff:
            return None

        # Get task statistics
        total_tasks = db_staff.tasks.count()

        completed_tasks = db_staff.tasks.filter(
            Task.status == "completed"
        ).count()

        current_tasks = db_staff.tasks.filter(
            Task.status.in_(["pending", "in_progress"])
        ).count()

        # Get attendance statistics
        today = datetime.now().date()
        month_start = today.replace(day=1)
        attendance_records = db_staff.attendance_records.filter(
            Attendance.date >= month_start
        ).all()

        present_days = len(
            [r for r in attendance_records if r.status == "present"])
        late_days = len([r for r in attendance_records if r.status == "late"])
        absent_days = len(
            [r for r in attendance_records if r.status == "absent"])

        return {
            "task_stats": {
                "total_tasks": total_tasks,
                "completed_tasks": completed_tasks,
                "current_tasks": current_tasks,
                "completion_rate": (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0
            },
            "attendance_stats": {
                "present_days": present_days,
                "late_days": late_days,
                "absent_days": absent_days,
                "attendance_rate": (present_days / len(attendance_records) * 100) if attendance_records else 0
            },
            "current_status": {
                "status": db_staff.status,
                "current_project": db_staff.projects[0].name,
                "current_task": db_staff.tasks[0].name,
                "last_active": db_staff.updated_at
            }
        }
    
    @staticmethod
    async def get_attendance_history(db: Session, staff_id: UUID, start_date: Optional[datetime] = None, end_date: Optional[datetime] = None) -> List[Attendance]:
        query = db.query(Attendance).filter(
            Attendance.staff_id == staff_id
        )
        if start_date:
            query = query.filter(Attendance.date >= start_date)
        if end_date:
            query = query.filter(Attendance.date <= end_date)
        return query.all()
    
    @staticmethod
    async def bulk_assign_staff(db: Session, project_id: UUID, staff_ids: List[UUID]):
        """Assign multiple staff members to a project."""
        
        # Fetch only the staff members with given IDs
        staff_members = db.query(Staff).filter(Staff.id.in_(staff_ids)).all()

        if not staff_members:
            return []  # No staff found

        # Update their project_id
        for staff in staff_members:
            staff.project_id = project_id

        db.commit()
        return staff_members
    
    @staticmethod
    def get_nearby_staff(
        db: Session,
        current_staff: Staff,
        latitude: float,
        longitude: float,
        radius: float,  # in meters
        project_id: Optional[UUID] = None
    ) -> List[Dict]:
        """Get staff members within a specific radius of a location."""
        # Create a geography point from the latitude and longitude
        point = f'POINT({longitude} {latitude})'

        project_ids = [project.id for project in current_staff.projects]

        
        # Build the query to find staff within the radius
        query = db.query(Staff).filter(
            Staff.current_location.isnot(None),
            Staff.project_id.in_(project_ids)
        )
        
        # Apply ST_DWithin to filter by distance
        query = query.filter(
            func.ST_DWithin(
                Staff.current_location,
                func.ST_GeographyFromText(point),
                radius
            )
        )
        
        # Filter by project if specified
        if project_id:
            query = query.filter(Staff.project_id == project_id)
        
        # Execute the query
        staff_members = query.all()
        
        # Format the results
        result = []
        for staff in staff_members:
            # Extract coordinates from geography point
            # This is a simplified approach - in production, you'd use ST_AsGeoJSON or similar
            coords = db.scalar(
                func.ST_AsText(Staff.current_location).label('coords')
            ).filter(Staff.id == staff.id)
            
            # Format as lat/lng (simplified parsing)
            lat, lng = None, None
            if coords and 'POINT' in coords:
                coords = coords.replace('POINT(', '').replace(')', '')
                lng, lat = map(float, coords.split())
                
            staff_dict = {
                "id": str(staff.id),
                "user_id": str(staff.id),
                "name": staff.profile.full_name,
                "status": staff.status,
                "department": staff.department,
                "location": {
                    "latitude": lat,
                    "longitude": lng
                },
                "distance": db.scalar(
                    func.ST_Distance(
                        Staff.current_location,
                        func.ST_GeographyFromText(point)
                    )
                ).filter(Staff.id == staff.id),
                "project_id": str(staff.project_id)
            }
            result.append(staff_dict)
            
        return result
    
    @staticmethod
    def update_attendance(db: Session, current_staff: Staff, attendance_data: AttendanceRecord):
        # get latest attendance record
        db_attendance = db.query(Attendance).filter(Attendance.staff_id == current_staff.id).order_by(Attendance.date.desc()).first()
        if not db_attendance:
            return None
        
        db_attendance.status = attendance_data.status   
        db_attendance.check_in = attendance_data.check_in
        db_attendance.check_out = attendance_data.check_out
        db_attendance.notes = attendance_data.notes

        db.commit()
        db.refresh(db_attendance)
        return db_attendance
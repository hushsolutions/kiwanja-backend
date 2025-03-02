from typing import List, Optional, Tuple
from datetime import datetime, timedelta
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import or_, func
from geoalchemy2 import Geography
from app.models.project import ProjectMember
from app.models.staff import Staff
from app.models.task import Task, TaskAssignment
from app.models.location import LocationPoint
from app.models.attendance import Attendance
from app.models.user import User
from app.schemas.staff import (
    StaffCreate, StaffUpdate, StaffLocation,
    StaffFilters, AttendanceRecord
)


class StaffService:
    @staticmethod
    async def create_staff(db: Session, staff_data: StaffCreate) -> Staff:
        # Check if staff already exists
        existing_staff = await db.query(Staff).filter(
            Staff.user_id == staff_data.user_id
        ).first()
        if existing_staff:
            raise ValueError("Staff member already exists")

        # Create new staff member
        db_staff = Staff(
            user_id=staff_data.user_id,
            department=staff_data.department,
            contact_info=staff_data.contact_info,
            project_id=staff_data.project_id,
            status="active"
        )
        db.add(db_staff)
        await db.commit()
        await db.refresh(db_staff)
        return db_staff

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
    def get_staff_list(db: Session, filters: StaffFilters, skip: int = 0, limit: int = 100):
        # Your existing query code...
        query = db.query(Staff)
        if filters.search:
            query = query.filter(Staff.user.full_name.ilike(f"%{filters.search}%"))
        if filters.status:
            query = query.filter(Staff.status == filters.status)
        if filters.department:
            query = query.filter(Staff.department == filters.department)
        # Get total count
        total = query.count()

        # Apply pagination
        query = query.offset(skip).limit(limit)
        staff_members = query.all()

        # Before returning, we need to transform the SQLAlchemy models to include the required fields
        result = []
        for staff in staff_members:
            # Create a dictionary with all the fields from the SQLAlchemy model
            staff_dict = {
                "id": staff.id,
                "user_id": staff.user_id,
                "status": staff.status,
                "current_location": staff.current_location,
                "department": staff.department,
                "contact_info": staff.contact_info,
                "created_at": staff.created_at,
                "updated_at": staff.updated_at,
                # Add the missing fields from related User model
                "user_name": staff.user.full_name if staff.user else None,
                "user_email": staff.user.email if staff.user else None,
                "current_project": staff.project.name if hasattr(staff, 'project') and staff.project else None
            }
            result.append(staff_dict)

        return result, total
  
    @staticmethod
    async def update_location(
        db: Session,
        location_data: StaffLocation
    ) -> Optional[Staff]:
        db_staff: Staff = await db.query(Staff).filter(Staff.id == location_data.staff_id).first()
        if not db_staff:
            return None

        # Update current location
        location_point = f'POINT({location_data.location.longitude} {location_data.location.latitude})'
        db_staff.current_location = func.ST_GeographyFromText(location_point)

        # Create location history record
        location_history = LocationPoint(
            staff_id=location_data.staff_id,
            location=location_point,
            accuracy=location_data.location.accuracy,
            accuracy_level=location_data.location.accuracy_level,
            battery_level=location_data.location.battery_level,
            timestamp=location_data.location.timestamp,
            project_id=location_data.project_id,
            task_id=location_data.task_id
        )
        db.add(location_history)

        await db.commit()
        await db.refresh(db_staff)
        return db_staff

    @staticmethod
    async def record_attendance(
        db: Session,
        attendance_data: AttendanceRecord
    ) -> AttendanceRecord:
        # Create attendance record
        db_attendance = AttendanceRecord(
            staff_id=attendance_data.staff_id,
            date=attendance_data.date,
            check_in=attendance_data.check_in,
            check_out=attendance_data.check_out,
            status=attendance_data.status,
            location=attendance_data.location,
            notes=attendance_data.notes
        )
        db.add(db_attendance)
        await db.commit()
        await db.refresh(db_attendance)
        return db_attendance

    @staticmethod
    def get_staff_stats(db: Session, staff_id: UUID) -> dict:
        """Get comprehensive staff statistics"""
        db_staff = db.query(Staff).filter(Staff.id == staff_id).first()
        if not db_staff:
            return None

        # Get task statistics
        total_tasks = db.query(TaskAssignment).filter(
            TaskAssignment.user_id == db_staff.user_id
        ).count()

        completed_tasks = db.query(TaskAssignment).join(Task).filter(
            TaskAssignment.user_id == db_staff.user_id,
            Task.status == "completed"
        ).count()

        current_tasks = db.query(TaskAssignment).join(Task).filter(
            TaskAssignment.user_id == db_staff.user_id,
            Task.status.in_(["pending", "in_progress"])
        ).count()

        # Get attendance statistics
        today = datetime.now().date()
        month_start = today.replace(day=1)
        attendance_records = db.query(Attendance).filter(
            Attendance.staff_id == staff_id,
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
                "current_project": db_staff.project_id,
                "current_task": db_staff.current_task,
                "last_active": db_staff.updated_at
            }
        }
    
    @staticmethod
    async def get_attendance_history(db: Session, staff_id: UUID, start_date: Optional[datetime] = None, end_date: Optional[datetime] = None):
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
        # Get all staff members to be assigned
        staff_members = db.query(Staff).filter(
            Staff.project_id == project_id
        ).all()
        for staff in staff_members:
            staff.project_id = project_id
            db.commit()
            db.refresh(staff)
        return staff_members
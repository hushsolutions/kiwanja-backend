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
    async def get_staff(db: Session, staff_id: UUID) -> Optional[Staff]:
        return await db.query(Staff).filter(Staff.id == staff_id).first()

    @staticmethod
    async def get_staff_list(
        db: Session,
        filters: StaffFilters,
        skip: int = 0,
        limit: int = 100
    ) -> Tuple[List[Staff], int]:
        query = db.query(Staff)

        # Apply filters
        if filters.search:
            search = f"%{filters.search}%"
            query = query.join(User).filter(
                or_(
                    User.full_name.ilike(search),
                    User.email.ilike(search),
                    Staff.department.ilike(search)
                )
            )
        if filters.status:
            query = query.filter(Staff.status == filters.status)
        if filters.department:
            query = query.filter(Staff.department == filters.department)
        if filters.project_id:
            query = query.join(ProjectMember).filter(
                ProjectMember.project_id == filters.project_id,
                ProjectMember.user_id == Staff.user_id
            )

        # Location-based filtering
        if filters.location_center and filters.location_radius:
            point = f'POINT({filters.location_center.longitude} {filters.location_center.latitude})'
            query = query.filter(
                func.ST_DWithin(
                    Staff.current_location,
                    func.ST_GeographyFromText(point),
                    filters.location_radius
                )
            )

        # Get total count
        total = await query.count()

        # Apply pagination
        query = query.offset(skip).limit(limit)

        return await query.all(), total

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
    async def get_staff_stats(db: Session, staff_id: UUID) -> dict:
        """Get comprehensive staff statistics"""
        db_staff = await db.query(Staff).filter(Staff.id == staff_id).first()
        if not db_staff:
            return None

        # Get task statistics
        total_tasks = await db.query(TaskAssignment).filter(
            TaskAssignment.user_id == db_staff.user_id
        ).count()

        completed_tasks = await db.query(TaskAssignment).join(Task).filter(
            TaskAssignment.user_id == db_staff.user_id,
            Task.status == "completed"
        ).count()

        current_tasks = await db.query(TaskAssignment).join(Task).filter(
            TaskAssignment.user_id == db_staff.user_id,
            Task.status.in_(["pending", "in_progress"])
        ).count()

        # Get attendance statistics
        today = datetime.now().date()
        month_start = today.replace(day=1)
        attendance_records = await db.query(AttendanceRecord).filter(
            AttendanceRecord.staff_id == staff_id,
            AttendanceRecord.date >= month_start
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

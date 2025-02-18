from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, date
from uuid import UUID

from app.db import get_db
from app.models.attendance import AttendanceStatus as ModelAttendanceStatus
from app.services.attendance import AttendanceCRUD
from app.schemas.attendance import (
    AttendanceCreate,
    AttendanceUpdate,
    AttendanceResponse,
    AttendanceStatus
)
from app.services.auth import get_current_user
from app.models.user import User

router = APIRouter(prefix="/api/v1/attendance", tags=["attendance"])


@router.get("/status", response_model=AttendanceStatus)
async def get_attendance_status(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get the current attendance status of the user"""
    current_attendance = AttendanceCRUD.get_user_status(db, current_user.id)

    return AttendanceStatus(
        is_clocked_in=bool(current_attendance),
        clock_in_time=current_attendance.check_in_time if current_attendance else None,
        last_location=None  # TODO: Implement last location
    )


@router.post("/clock-in", response_model=AttendanceResponse)
async def clock_in(
    location_data: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Clock in with current location"""
    # Check if already clocked in
    if AttendanceCRUD.get_user_status(db, current_user.id):
        raise HTTPException(status_code=400, detail="Already clocked in")

    # TODO: Save location point and get its ID
    attendance_data = AttendanceCreate(
        user_id=current_user.id,
        check_in_time=datetime.utcnow(),
        status=ModelAttendanceStatus.ON_TIME,
        location_point_id=None,  # TODO: Add location point ID
        notes="Clock in via mobile app"
    )

    return AttendanceCRUD.create(db, data=attendance_data)


@router.post("/clock-out", response_model=AttendanceResponse)
async def clock_out(
    location_data: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Clock out with current location"""
    current_attendance = AttendanceCRUD.get_user_status(db, current_user.id)
    if not current_attendance:
        raise HTTPException(status_code=400, detail="Not clocked in")

    # Calculate total hours
    check_out_time = datetime.utcnow()
    total_hours = (check_out_time -
                   current_attendance.check_in_time).total_seconds() / 3600

    # TODO: Save location point

    update_data = AttendanceUpdate(
        check_out_time=check_out_time,
        total_hours=total_hours
    )

    return AttendanceCRUD.update(db, db_obj=current_attendance, data=update_data)


@router.get("/history", response_model=List[AttendanceResponse])
async def get_attendance_history(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get attendance history for the current user"""
    # Convert dates to datetime if provided
    start_datetime = datetime.combine(
        start_date, datetime.min.time()) if start_date else None
    end_datetime = datetime.combine(
        end_date, datetime.max.time()) if end_date else None

    return AttendanceCRUD.get_user_history(
        db,
        current_user.id,
        start_datetime,
        end_datetime
    )

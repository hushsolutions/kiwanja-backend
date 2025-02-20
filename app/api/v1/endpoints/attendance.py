from pydantic import BaseModel
from app.schemas.attendance import AttendanceResponse, AttendanceStatus
from datetime import datetime
from typing import Optional
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime, date
from app.api import deps
from app.services.attendance import crud_attendance
from app.schemas.attendance import (
    AttendanceCreate,
    AttendanceClockIn,
    AttendanceResponse,
    AttendanceClockOut,
    AttendanceUpdate
)
from app.models.user import User

router = APIRouter()


@router.post("/clock-in", response_model=AttendanceResponse)
async def clock_in(
    *,
    db: Session = Depends(deps.get_db),
    clock_in_data: AttendanceClockIn,
    current_user: User = Depends(deps.get_current_active_user)
):
    # Check if already clocked in
    current_status = crud_attendance.get_user_current_status(
        db, user_id=current_user.id
    )
    if current_status:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Already clocked in",
        )

    # Create attendance record
    attendance_data = AttendanceCreate(
        user_id=current_user.id,
        check_in_time=datetime.utcnow(),
        status=clock_in_data.status,
        location_point_id=clock_in_data.location_point_id,
        notes=clock_in_data.notes
    )

    try:
        return crud_attendance.create(db, obj_in=attendance_data)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Could not create attendance record: {str(e)}"
        )


@router.post("/clock-out", response_model=AttendanceResponse)
async def clock_out(
    *,
    db: Session = Depends(deps.get_db),
    clock_out_data: Optional[AttendanceClockOut] = None,
    current_user: User = Depends(deps.get_current_active_user)
):
    # Get current attendance record
    current_status = crud_attendance.get_user_current_status(
        db, user_id=current_user.id
    )

    # Check if user is clocked in
    if not current_status:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Not clocked in",
        )

    try:
        # Calculate time worked
        check_out_time = datetime.utcnow()
        total_hours = (check_out_time -
                       current_status.check_in_time).total_seconds() / 3600

        # Prepare update data
        update_data = AttendanceUpdate(
            check_out_time=check_out_time,
            total_hours=round(total_hours, 2)  # Round to 2 decimal places
        )

        # Update notes if provided
        if clock_out_data and clock_out_data.notes:
            current_status.notes = (
                f"{current_status.notes or ''}\nClock-out notes: {clock_out_data.notes}"
            ).strip()

        # Update attendance record
        updated_attendance = crud_attendance.update(
            db,
            db_obj=current_status,
            obj_in=update_data
        )

        return updated_attendance

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Could not update attendance record: {str(e)}"
        )

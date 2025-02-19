from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime, date
from app.api import deps
from app.services.attendance import crud_attendance
from app.schemas.attendance import (
    AttendanceCreate,
    AttendanceUpdate,
    AttendanceResponse,
    AttendanceStatusCheck
)
from app.models.user import User

router = APIRouter()


@router.post("/clock-in", response_model=AttendanceResponse)
async def clock_in(
    *,
    db: Session = Depends(deps.get_db),
    attendance_in: AttendanceCreate,
    current_user: User = Depends(deps.get_current_user)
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
    return crud_attendance.create(db, obj_in=attendance_in)


@router.post("/clock-out", response_model=AttendanceResponse)
async def clock_out(
    *,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_user)
):
    current_status = crud_attendance.get_user_current_status(
        db, user_id=current_user.id
    )
    if not current_status:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Not clocked in",
        )

    check_out_time = datetime.utcnow()
    total_hours = (check_out_time -
                   current_status.check_in_time).total_seconds() / 3600

    update_data = AttendanceUpdate(
        check_out_time=check_out_time,
        total_hours=total_hours
    )

    return crud_attendance.update(db, db_obj=current_status, obj_in=update_data)


@router.get("/history", response_model=List[AttendanceResponse])
async def get_attendance_history(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_user)
):
    # Convert dates to datetime
    start_datetime = datetime.combine(
        start_date, datetime.min.time()
    ) if start_date else None
    end_datetime = datetime.combine(
        end_date, datetime.max.time()
    ) if end_date else None

    return crud_attendance.get_user_history(
        db,
        user_id=current_user.id,
        start_date=start_datetime,
        end_date=end_datetime
    )

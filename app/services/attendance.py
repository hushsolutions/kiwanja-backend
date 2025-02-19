from typing import List, Optional, Any
from datetime import datetime
from sqlalchemy.orm import Session
from app.models.attendance import Attendance, AttendanceStatus
from app.schemas.attendance import AttendanceCreate, AttendanceUpdate
from .base import CRUDBase


class CRUDAttendance(CRUDBase[Attendance, AttendanceCreate, AttendanceUpdate]):
    def get_user_current_status(
        self, db: Session, *, user_id: Any
    ) -> Optional[Attendance]:
        return db.query(self.model).filter(
            Attendance.user_id == user_id,
            Attendance.check_out_time.is_(None)
        ).first()

    def get_user_history(
        self,
        db: Session,
        *,
        user_id: Any,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> List[Attendance]:
        query = db.query(self.model).filter(Attendance.user_id == user_id)
        if start_date:
            query = query.filter(Attendance.check_in_time >= start_date)
        if end_date:
            query = query.filter(Attendance.check_in_time <= end_date)
        return query.order_by(Attendance.check_in_time.desc()).all()


crud_attendance = CRUDAttendance(Attendance)

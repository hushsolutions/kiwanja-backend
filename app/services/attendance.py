from sqlalchemy.orm import Session
from datetime import datetime
from typing import Optional
from uuid import UUID
from app.models.attendance import Attendance
from app.schemas.attendance import AttendanceCreate, AttendanceUpdate


class AttendanceCRUD:
    @staticmethod
    def create(db: Session, *, data: AttendanceCreate) -> Attendance:
        db_attendance = Attendance(**data.model_dump())
        db.add(db_attendance)
        db.commit()
        db.refresh(db_attendance)
        return db_attendance

    @staticmethod
    def get_user_status(db: Session, user_id: UUID) -> Optional[Attendance]:
        return db.query(Attendance).filter(
            Attendance.user_id == user_id,
            Attendance.check_out_time.is_(None)
        ).first()

    @staticmethod
    def get_user_history(
        db: Session,
        user_id: UUID,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ):
        query = db.query(Attendance).filter(Attendance.user_id == user_id)
        if start_date:
            query = query.filter(Attendance.check_in_time >= start_date)
        if end_date:
            query = query.filter(Attendance.check_in_time <= end_date)
        return query.order_by(Attendance.check_in_time.desc()).all()

    @staticmethod
    def update(
        db: Session,
        *,
        db_obj: Attendance,
        data: AttendanceUpdate
    ) -> Attendance:
        update_data = data.model_dump()
        for field, value in update_data.items():
            setattr(db_obj, field, value)
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

from typing import List, Optional, Any
from datetime import datetime
from sqlalchemy.orm import Session
from pydantic import UUID4
from sqlalchemy import and_, or_
from app.models.task import Task, TaskAssignment
from app.schemas.task import (
    TaskAssignmentCreate,
    TaskAssignmentUpdate,
    BulkTaskAssignment,
    TaskAssignmentStatus
)
from .base import CRUDBase


class CRUDTaskAssignment:
    @staticmethod
    def create_assignment(
        db: Session,
        *,
        obj_in: TaskAssignmentCreate
    ) -> TaskAssignment:
        db_obj = TaskAssignment(
            task_id=obj_in.task_id,
            user_id=obj_in.user_id
            # completed_at will be null by default
        )
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    @staticmethod
    def bulk_assign(
        db: Session,
        *,
        obj_in: BulkTaskAssignment
    ) -> List[TaskAssignment]:
        assignments = []
        for user_id in obj_in.user_ids:
            # Check if assignment already exists
            existing = db.query(TaskAssignment).filter(
                and_(
                    TaskAssignment.task_id == obj_in.task_id,
                    TaskAssignment.user_id == user_id
                )
            ).first()

            if not existing:
                assignment = TaskAssignment(
                    task_id=obj_in.task_id,
                    user_id=user_id,
                    status=TaskAssignmentStatus.ASSIGNED,
                    priority=obj_in.priority,
                    due_date=obj_in.due_date,
                    notes=obj_in.notes,
                    progress=0
                )
                db.add(assignment)
                assignments.append(assignment)

        db.commit()
        for assignment in assignments:
            db.refresh(assignment)
        return assignments

    @staticmethod
    def update_assignment(
        db: Session,
        *,
        db_obj: TaskAssignment,
        obj_in: TaskAssignmentUpdate
    ) -> TaskAssignment:
        update_data = obj_in.model_dump(exclude_unset=True)

        # If status is being updated to completed
        if (update_data.get('status') == TaskAssignmentStatus.COMPLETED and
                db_obj.status != TaskAssignmentStatus.COMPLETED):
            update_data['completed_at'] = datetime.utcnow()
            update_data['progress'] = 100

        for field, value in update_data.items():
            setattr(db_obj, field, value)

        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    @staticmethod
    def get_user_assignments(
        db: Session,
        user_id: UUID4,
        status: Optional[TaskAssignmentStatus] = None
    ) -> List[TaskAssignment]:
        query = db.query(TaskAssignment).filter(
            TaskAssignment.user_id == user_id)
        if status:
            query = query.filter(TaskAssignment.status == status)
        return query.order_by(TaskAssignment.due_date.asc()).all()

    @staticmethod
    def get_task_assignments(
        db: Session,
        task_id: UUID4,
        status: Optional[TaskAssignmentStatus] = None
    ) -> List[TaskAssignment]:
        query = db.query(TaskAssignment).filter(
            TaskAssignment.task_id == task_id)
        if status:
            query = query.filter(TaskAssignment.status == status)
        return query.all()

    @staticmethod
    def get_assignment(
        db: Session,
        task_id: UUID4,
        user_id: UUID4
    ) -> Optional[TaskAssignment]:
        return db.query(TaskAssignment).filter(
            and_(
                TaskAssignment.task_id == task_id,
                TaskAssignment.user_id == user_id
            )
        ).first()


crud_task_assignment = CRUDTaskAssignment()

from typing import List, Optional, Any
from sqlalchemy.orm import Session
from app.models.task import Task, TaskAssignment, TaskStatus
from app.schemas.task import TaskCreate, TaskUpdate, TaskAssignmentCreate
from .base import CRUDBase


class CRUDTask(CRUDBase[Task, TaskCreate, TaskUpdate]):
    def get_user_assignment(
        self, db: Session, *, task_id: Any, user_id: Any
    ) -> Optional[TaskAssignment]:
        return db.query(TaskAssignment).filter(
            TaskAssignment.task_id == task_id,
            TaskAssignment.user_id == user_id
        ).first()

    def assign_user(
        self, db: Session, *, obj_in: TaskAssignmentCreate
    ) -> TaskAssignment:
        db_obj = TaskAssignment(
            task_id=obj_in.task_id,
            user_id=obj_in.user_id
        )
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    # For bulk assignments if needed
    def assign_multiple_users(
        self, db: Session, *, task_id: Any, user_ids: List[Any]
    ) -> List[TaskAssignment]:
        assignments = []
        for user_id in user_ids:
            if not self.get_user_assignment(db, task_id=task_id, user_id=user_id):
                assignment = TaskAssignment(task_id=task_id, user_id=user_id)
                db.add(assignment)
                assignments.append(assignment)

        db.commit()
        for assignment in assignments:
            db.refresh(assignment)
        return assignments


crud_task = CRUDTask(Task)

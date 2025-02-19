from typing import List, Optional, Any
from sqlalchemy.orm import Session
from app.models.task import Task, TaskAssignment, TaskStatus
from app.schemas.task import TaskCreate, TaskUpdate, TaskAssignmentCreate
from .base import CRUDBase


class CRUDTask(CRUDBase[Task, TaskCreate, TaskUpdate]):
    def create(self, db: Session, *, obj_in: TaskCreate) -> Task:
        create_data = obj_in.model_dump(exclude={"assigned_users"})
        db_obj = Task(**create_data)

        if obj_in.assigned_users:
            for user_id in obj_in.assigned_users:
                assignment = TaskAssignment(task=db_obj, user_id=user_id)
                db.add(assignment)

        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def get_project_tasks(
        self, db: Session, *, project_id: Any, status: Optional[TaskStatus] = None
    ) -> List[Task]:
        query = db.query(self.model).filter(Task.project_id == project_id)
        if status:
            query = query.filter(Task.status == status)
        return query.all()

    def assign_users(
        self, db: Session, *, task_id: Any, user_ids: List[Any]
    ) -> List[TaskAssignment]:
        assignments = []
        for user_id in user_ids:
            assignment = TaskAssignment(task_id=task_id, user_id=user_id)
            db.add(assignment)
            assignments.append(assignment)
        db.commit()
        for assignment in assignments:
            db.refresh(assignment)
        return assignments


crud_task = CRUDTask(Task)

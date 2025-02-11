from sqlalchemy.orm import Session
from sqlalchemy import select
from typing import List, Optional
from datetime import datetime
from uuid import UUID
from app.models.project import Task, TaskAssignment
from app.schemas.task import TaskCreate, TaskUpdate, TaskAssignmentCreate


class TaskCRUD:
    @staticmethod
    def create(db: Session, *, data: TaskCreate) -> Task:
        db_task = Task(**data.model_dump())
        db.add(db_task)
        db.commit()
        db.refresh(db_task)
        return db_task

    @staticmethod
    def get(db: Session, task_id: UUID) -> Optional[Task]:
        return db.get(Task, task_id)

    @staticmethod
    def get_by_project(
        db: Session,
        project_id: UUID,
        status: Optional[str] = None
    ) -> List[Task]:
        query = select(Task).where(Task.project_id == project_id)
        if status:
            query = query.where(Task.status == status)
        return db.scalars(query).all()

    @staticmethod
    def update(db: Session, *, db_obj: Task, data: TaskUpdate) -> Task:
        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_obj, field, value)
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    @staticmethod
    def delete(db: Session, *, task_id: UUID) -> bool:
        task = db.get(Task, task_id)
        if not task:
            return False
        db.delete(task)
        db.commit()
        return True

    @staticmethod
    def assign_user(db: Session, *, data: TaskAssignmentCreate) -> TaskAssignment:
        db_assignment = TaskAssignment(**data.model_dump())
        db.add(db_assignment)
        db.commit()
        db.refresh(db_assignment)
        return db_assignment

    @staticmethod
    def complete_assignment(db: Session, *, assignment_id: UUID) -> TaskAssignment:
        assignment = db.get(TaskAssignment, assignment_id)
        if assignment:
            assignment.completed_at = datetime.utcnow()
            db.add(assignment)
            db.commit()
            db.refresh(assignment)
        return assignment

from typing import List, Optional, Any
from sqlalchemy.orm import Session
from app.models.task import Task, TaskAssignment
from app.schemas.task import TaskCreate, TaskUpdate, TaskStatus, TaskResponse
from .base import CRUDBase


class CRUDTask(CRUDBase[Task, TaskCreate, TaskUpdate]):
    def create(self, db: Session, *, obj_in: TaskCreate) -> Task:
        """Create a new task with optional user assignments"""
        create_data = obj_in.model_dump(exclude={"assigned_users"})
        db_obj = Task(**create_data)

        # Add task assignments if provided
        if obj_in.assigned_users:
            for user_id in obj_in.assigned_users:
                assignment = TaskAssignment(
                    task=db_obj,
                    user_id=user_id
                )
                db.add(assignment)

        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)

        # Make sure all relationships are loaded
        db.refresh(db_obj, attribute_names=['assignments'])
        return db_obj

    def get_project_tasks(
        self, db: Session, *, project_id: Any, status: Optional[TaskStatus] = None
    ) -> List[Task]:
        """Get all tasks for a specific project"""
        query = db.query(self.model).filter(Task.project_id == project_id)
        if status:
            query = query.filter(Task.status == status)
        tasks = query.all()
        # Load assignments for each task
        for task in tasks:
            db.refresh(task, attribute_names=['assignments'])
        return tasks

    def get_user_tasks(
        self, db: Session, *, user_id: Any, status: Optional[TaskStatus] = None
    ) -> List[Task]:
        """Get all tasks assigned to a specific user"""
        query = db.query(self.model).join(TaskAssignment).filter(
            TaskAssignment.user_id == user_id
        )
        if status:
            query = query.filter(Task.status == status)
        tasks = query.all()
        # Load assignments for each task
        for task in tasks:
            db.refresh(task, attribute_names=['assignments'])
        return tasks

    def update_status(
        self, db: Session, *, task_id: Any, status: TaskStatus
    ) -> Task:
        """Update task status"""
        db_obj = self.get(db, id=task_id)
        if not db_obj:
            return None

        db_obj.status = status
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        db.refresh(db_obj, attribute_names=['assignments'])
        return db_obj

    def add_assignment(
        self, db: Session, *, task_id: Any, user_id: Any
    ) -> TaskAssignment:
        """Assign a user to a task"""
        # Check if assignment already exists
        existing = db.query(TaskAssignment).filter(
            TaskAssignment.task_id == task_id,
            TaskAssignment.user_id == user_id
        ).first()

        if existing:
            return existing

        assignment = TaskAssignment(
            task_id=task_id,
            user_id=user_id
        )
        db.add(assignment)
        db.commit()
        db.refresh(assignment)
        return assignment

    def remove_assignment(
        self, db: Session, *, task_id: Any, user_id: Any
    ) -> bool:
        """Remove a user assignment from a task"""
        result = db.query(TaskAssignment).filter(
            TaskAssignment.task_id == task_id,
            TaskAssignment.user_id == user_id
        ).delete()

        db.commit()
        return bool(result)


crud_task = CRUDTask(Task)

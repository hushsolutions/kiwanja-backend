from datetime import datetime
from typing import List, Optional, Tuple
from uuid import UUID
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import or_
from app.models.task import Task, TaskAssignment, TaskComment
from app.schemas.task import TaskCreate, TaskUpdate, TaskFilters, TaskCommentCreate
from app.services.project import ProjectService
from app.models.user import User

class TaskService:
    @staticmethod
    def create_task(db: Session, task_data: TaskCreate, assigned_by: UUID) -> Task:
        # get users from db
        users = db.query(User).filter(User.id.in_(task_data.assigned_to)).all()

        # user instance of assigned_by
        assigned_by_user = db.query(User).filter(User.id == assigned_by).first()

        # Create task
        db_task = Task(
            title=task_data.title,
            description=task_data.description,
            status=task_data.status,
            priority=task_data.priority,
            due_date=task_data.due_date,
            project_id=task_data.project_id
        )
        db.add(db_task)
        db.flush()  # Get the task ID without committing

        # Assign users to task
        for user in users:
            assignment = TaskAssignment(
                task_id=db_task.id,
                user_id=user.id,
                assigned_by=assigned_by_user.id
            )
            db.add(assignment)

        db.commit()
        db.refresh(db_task)

        # Update project progress after task creation
        ProjectService.update_project_progress(db, task_data.project_id)

        return db_task

    @staticmethod
    async def update_task(
        db: Session,
        task_id: UUID,
        task_data: TaskUpdate
    ) -> Optional[Task]:
        db_task: Task = await db.query(Task).filter(Task.id == task_id).first()
        if not db_task:
            return None

        # Update task attributes
        update_data = task_data.dict(exclude_unset=True)
        assigned_to = update_data.pop('assigned_to', None)

        for field, value in update_data.items():
            setattr(db_task, field, value)

        # Update assignees if provided
        if assigned_to is not None:
            # Remove current assignments
            await db.query(TaskAssignment).filter(
                TaskAssignment.task_id == task_id
            ).delete()

            # Add new assignments
            for user_id in assigned_to:
                assignment = TaskAssignment(
                    task_id=task_id,
                    user_id=user_id
                )
                db.add(assignment)

        await db.commit()
        await db.refresh(db_task)

        # Update project progress after task update
        await ProjectService.update_project_progress(db, db_task.project_id)

        return db_task

    @staticmethod
    async def delete_task(db: Session, task_id: UUID) -> bool:
        db_task: Task = await db.query(Task).filter(Task.id == task_id).first()
        if not db_task:
            return False

        project_id = db_task.project_id
        await db.delete(db_task)
        await db.commit()

        # Update project progress after task deletion
        await ProjectService.update_project_progress(db, project_id)

        return True

    @staticmethod
    async def get_task(db: Session, task_id: UUID) -> Optional[Task]:
        return await db.query(Task).filter(Task.id == task_id).first()

    @staticmethod
    def get_tasks(
        db: Session,
        filters: TaskFilters,
        skip: int = 0,
        limit: int = 100
    ) -> Tuple[List[Task], int]:
        # Start with a base query that joins the assignees and task comments
        query = db.query(Task).\
            options(joinedload(Task.assignees).joinedload(TaskAssignment.user)).\
            options(joinedload(Task.comments).joinedload(TaskComment.user))

        # Apply filters
        if filters.search:
            search = f"%{filters.search}%"
            query = query.filter(
                or_(
                    Task.title.ilike(search),
                    Task.description.ilike(search)
                )
            )
        if filters.status:
            query = query.filter(Task.status == filters.status)
        if filters.priority:
            query = query.filter(Task.priority == filters.priority)
        if filters.due_date:
            query = query.filter(Task.due_date <= filters.due_date)
        if filters.project_id:
            query = query.filter(Task.project_id == filters.project_id)
        if filters.assigned_to:
            query = query.join(TaskAssignment).filter(
                TaskAssignment.user_id == filters.assigned_to
            )

        # Get total count for pagination
        total = query.count()

        # Apply pagination
        query = query.offset(skip).limit(limit)

        # Execute and get the tasks with their relationships loaded
        tasks = query.all()
        
        # Format the datetime fields to ISO format strings
        for task in tasks:
            task.created_at_str = task.created_at.isoformat() if task.created_at else None
            task.updated_at_str = task.updated_at.isoformat() if task.updated_at else None
        
        return tasks, total

    @staticmethod
    async def add_comment(
        db: Session,
        task_id: UUID,
        user_id: UUID,
        comment_data: TaskCommentCreate
    ) -> Optional[TaskComment]:
        # Check if task exists
        task = await db.query(Task).filter(Task.id == task_id).first()
        if not task:
            return None

        # Create comment
        db_comment = TaskComment(
            task_id=task_id,
            user_id=user_id,
            content=comment_data.content
        )
        db.add(db_comment)
        await db.commit()
        await db.refresh(db_comment)
        return db_comment

    @staticmethod
    async def get_task_comments(
        db: Session,
        task_id: UUID
    ) -> List[TaskComment]:
        return await db.query(TaskComment).filter(
            TaskComment.task_id == task_id
        ).order_by(TaskComment.created_at.desc()).all()

    @staticmethod
    async def get_tasks_by_status(db: Session, project_id: Optional[UUID] = None):
        """Get tasks grouped by status for Kanban board view"""
        query = db.query(Task)
        if project_id:
            query = query.filter(Task.project_id == project_id)

        tasks: Task = await query.all()

        # Group by status
        result = {
            "pending": [],
            "in_progress": [],
            "completed": [],
            "blocked": []
        }

        for task in tasks:
            if task.status in result:
                result[task.status].append(task)

        return result

    @staticmethod
    async def assign_user(
        db: Session,
        task_id: UUID,
        user_id: UUID
    ) -> Optional[TaskAssignment]:
        # Check if task exists
        task = await db.query(Task).filter(Task.id == task_id).first()
        if not task:
            return None

        # Check if assignment already exists
        existing = await db.query(TaskAssignment).filter(
            TaskAssignment.task_id == task_id,
            TaskAssignment.user_id == user_id
        ).first()
        if existing:
            return None

        # Create assignment
        assignment = TaskAssignment(
            task_id=task_id,
            user_id=user_id
        )
        db.add(assignment)
        await db.commit()
        await db.refresh(assignment)
        return assignment

    @staticmethod
    async def unassign_user(
        db: Session,
        task_id: UUID,
        user_id: UUID
    ) -> bool:
        result = await db.query(TaskAssignment).filter(
            TaskAssignment.task_id == task_id,
            TaskAssignment.user_id == user_id
        ).delete()
        await db.commit()
        return result > 0

    @staticmethod
    async def get_task_statistics(db: Session, task_id: UUID) -> dict:
        """Get detailed statistics for a task"""
        task = await db.query(Task).filter(Task.id == task_id).first()
        if not task:
            return None

        comments_count = await db.query(TaskComment).filter(
            TaskComment.task_id == task_id
        ).count()

        assignees_count = await db.query(TaskAssignment).filter(
            TaskAssignment.task_id == task_id
        ).count()

        return {
            "status": task.status,
            "priority": task.priority,
            "days_until_due": (task.due_date - datetime.now().date()).days,
            "comments_count": comments_count,
            "assignees_count": assignees_count,
            "last_updated": task.updated_at
        }

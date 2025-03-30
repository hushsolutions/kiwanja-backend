import os
import shutil
from datetime import datetime
from typing import List, Optional, Tuple, Dict
from uuid import UUID
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import or_
from fastapi import UploadFile
from app.models.task import Task, Comment, Contact, Photo
from app.models.associate_tables import staff_tasks
from app.schemas.task import TaskCreate, TaskUpdate, TaskFilters, TaskCommentCreate, TaskCommentResponse, TaskResponse, TaskAssigneeResponse, TaskCompleteUpdate, ContactCreate
from app.services.project import ProjectService
from app.models.staff import Staff
from app.core.config import settings

class TaskService:
    @staticmethod
    def create_task(db: Session, task_data: TaskCreate, assigned_by: UUID) -> Task:
        # get staffs from db
        staffs = db.query(Staff).filter(Staff.id.in_(task_data.assigned_to)).all()

        # staff instance of assigned_by
        assigned_by_staff = db.query(Staff).filter(Staff.id == assigned_by).first()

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

        # Assign staffs to task
        db_task.staffs = staffs

        # Add contacts if provided
        if task_data.contacts:
            contacts = []
            for contact_data in task_data.contacts:
                contact = Contact(
                    task_id=db_task.id,
                    name=contact_data.name,
                    phone_number=contact_data.phone_number
                )
                contacts.append(contact)
            
            db.add_all(contacts)

        db.commit()
        db.refresh(db_task)

        # Update project progress after task creation
        ProjectService.update_project_progress(db, task_data.project_id)

        return db_task

    @staticmethod
    def update_task(
        db: Session,
        task_id: UUID,
        task_data: TaskUpdate
    ) -> Optional[Task]:
        """Updates a task and ensures response structure fits `TaskResponse`."""
        
        db_task: Task = db.query(Task).filter(Task.id == task_id).first()
        if not db_task:
            return None

        # Update task attributes
        update_data = task_data.model_dump(exclude_unset=True)
        assigned_to = update_data.pop('assigned_to', None)
        contacts = update_data.pop('contacts', None)

        for field, value in update_data.items():
            setattr(db_task, field, value)

        # Update assignees if provided
        if assigned_to is not None:
            # Clear existing assignments in staff_tasks table
            db.execute(
                staff_tasks.delete().where(staff_tasks.c.task_id == task_id)
            )

            # Insert new assignments
            new_assignments = [
                {"task_id": task_id, "staff_id": staff_id}
                for staff_id in assigned_to
            ]
            if new_assignments:
                db.execute(staff_tasks.insert(), new_assignments)

        # Update contacts if provided
        if contacts is not None:
            # Remove existing contacts
            db.query(Contact).filter(Contact.task_id == task_id).delete()
            
            # Add new contacts
            for contact_data in contacts:
                contact = Contact(
                    task_id=task_id,
                    name=contact_data.name,
                    phone_number=contact_data.phone_number
                )
                db.add(contact)

        db.commit()
        db.refresh(db_task)

        # Update project progress after task update
        ProjectService.update_project_progress(db, db_task.project_id)

        return db_task

    @staticmethod
    def complete_task(
        db: Session,
        task_id: UUID,
        user_id: UUID,
        data: TaskCompleteUpdate,
        photos: Optional[List[UploadFile]] = None
    ) -> Optional[Task]:
        """Complete a task with optional comment, contacts, and photos."""
        
        db_task: Task = db.query(Task).filter(Task.id == task_id).first()
        if not db_task:
            return None

        # Update task status to completed
        db_task.status = data.status

        # Add comment if provided
        if data.comment:
            comment = Comment(
                task_id=task_id,
                staff_id=user_id,
                content=data.comment.content
            )
            db.add(comment)

        # Add contacts if provided
        if data.contacts:
            for contact_data in data.contacts:
                contact = Contact(
                    task_id=task_id,
                    name=contact_data.name,
                    phone_number=contact_data.phone_number
                )
                db.add(contact)

        # Save photos if provided
        if photos:
            for photo in photos:
                # Create directory for task photos if it doesn't exist
                upload_dir = f"uploads/tasks/{task_id}"
                os.makedirs(upload_dir, exist_ok=True)
                
                # Generate unique filename
                file_extension = photo.filename.split('.')[-1]
                timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
                filename = f"{timestamp}_{photo.filename}"
                file_path = os.path.join(upload_dir, filename)
                
                # Save the file
                with open(file_path, "wb") as buffer:
                    shutil.copyfileobj(photo.file, buffer)
                
                # Create photo record in database
                db_photo = Photo(
                    task_id=task_id,
                    image_url=f"{settings.API_V1_STR}/tasks/{task_id}/photos/{filename}"
                )
                db.add(db_photo)

        db.commit()
        db.refresh(db_task)

        # Update project progress after task completion
        ProjectService.update_project_progress(db, db_task.project_id)

        return db_task


    @staticmethod
    def delete_task(db: Session, task_id: UUID) -> bool:
        """Deletes a task and updates project progress."""
        
        db_task: Task = db.query(Task).filter(Task.id == task_id).first()
        if not db_task:
            return False

        project_id = db_task.project_id

        # Delete assignments in `staff_tasks` before removing the task
        db.execute(staff_tasks.delete().where(staff_tasks.c.task_id == task_id))

        db.delete(db_task)
        db.commit()

        # Update project progress after task deletion
        ProjectService.update_project_progress(db, project_id)

        return True

    @staticmethod
    def get_task(db: Session, task_id: UUID) -> Optional[Task]:
        return db.query(Task).\
            options(joinedload(Task.staffs).joinedload(Staff.profile)).\
            options(joinedload(Task.comment).joinedload(Comment.staff)).\
            options(joinedload(Task.photos)).\
            options(joinedload(Task.contacts)).\
            filter(Task.id == task_id).\
            first()


    @staticmethod
    def get_tasks(
        db: Session,
        filters: TaskFilters,
        current_staff: Staff,
        skip: int = 0,
        limit: int = 100
    ) -> Tuple[List[Task], int]:
        # Get projects managed by the current staff (project manager)
        managed_project_ids = [project.id for project in current_staff.managed_projects]

        # Start with a base query that joins the assigned staff and comments
        query = db.query(Task).\
            options(joinedload(Task.staffs).joinedload(Staff.profile)).\
            options(joinedload(Task.comment).joinedload(Comment.staff)).\
            options(joinedload(Task.photos)).\
            options(joinedload(Task.contacts))

        # Restrict to tasks from projects managed by the current staff
        query = query.filter(Task.project_id.in_(managed_project_ids))

        # Apply additional filters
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
            query = query.join(staff_tasks).filter(
                staff_tasks.c.staff_id == filters.assigned_to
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
    def add_comment(
        db: Session,
        task_id: UUID,
        user_id: UUID,
        comment_data: TaskCommentCreate
    ) -> Optional[TaskCommentResponse]:
        """Adds a comment to a task and returns the response model"""

        # Check if task exists
        task = db.query(Task).filter(Task.id == task_id).first()
        if not task:
            return None

        # Fetch user details
        staff = db.query(Staff).filter(Staff.id == user_id).first()
        if not staff:
            return None

        # Create comment
        db_comment = Comment(
            task_id=task_id,
            staff_id=user_id,
            content=comment_data.content
        )
        db.add(db_comment)
        db.commit()
        db.refresh(db_comment)

        # Return formatted response
        return TaskCommentResponse(
            id=db_comment.id,
            task_id=db_comment.task_id,
            user_id=db_comment.staff_id,
            content=db_comment.content,
            created_at=db_comment.created_at.isoformat(),
            user_name=staff.profile.full_name 
        )

    @staticmethod
    def save_photo(
        db: Session,
        task_id: UUID,
        photo: UploadFile
    ) -> Optional[Photo]:
        """Save a photo for a task"""
        
        # Check if task exists
        task = db.query(Task).filter(Task.id == task_id).first()
        if not task:
            return None
            
        # Create directory for task photos if it doesn't exist
        upload_dir = f"uploads/tasks/{task_id}"
        os.makedirs(upload_dir, exist_ok=True)
        
        # Generate unique filename
        file_extension = photo.filename.split('.')[-1]
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        filename = f"{timestamp}_{photo.filename}"
        file_path = os.path.join(upload_dir, filename)
        
        # Save the file
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(photo.file, buffer)
        
        # Create photo record in database
        db_photo = Photo(
            task_id=task_id,
            image_url=f"{settings.API_V1_STR}/tasks/{task_id}/photos/{filename}"
        )
        db.add(db_photo)
        db.commit()
        db.refresh(db_photo)
        
        return db_photo

    @staticmethod
    def add_contact(
        db: Session,
        task_id: UUID,
        contact_data: ContactCreate
    ) -> Optional[Contact]:
        """Add a contact to a task"""
        
        # Check if task exists
        task = db.query(Task).filter(Task.id == task_id).first()
        if not task:
            return None
            
        # Create contact
        db_contact = Contact(
            task_id=task_id,
            name=contact_data.name,
            phone_number=contact_data.phone_number
        )
        db.add(db_contact)
        db.commit()
        db.refresh(db_contact)
        
        return db_contact
   
    @staticmethod
    def get_task_comments(
        db: Session,
        task_id: UUID
    ) -> List[TaskCommentResponse]:
        """Retrieves all comments for a task, formatted as TaskCommentResponse"""

        comments = db.query(Comment).join(Staff).filter(
            Comment.task_id == task_id
        ).order_by(Comment.created_at.desc()).all()

        return [
            TaskCommentResponse(
                id=comment.id,
                task_id=comment.task_id,
                user_id=comment.staff_id,
                content=comment.content,
                created_at=comment.created_at.isoformat(),
                user_name=comment.staff.profile.full_name
            )
            for comment in comments
        ]

    @staticmethod
    def get_task_photos(
        db: Session,
        task_id: UUID
    ) -> List[Photo]:
        """Retrieves all photos for a task"""
        
        photos = db.query(Photo).filter(
            Photo.task_id == task_id
        ).order_by(Photo.created_at.desc()).all()
        
        return photos

    @staticmethod
    def get_photo(
        db: Session, 
        photo_id: UUID
    ) -> Optional[Photo]:
        """Get a specific photo by ID"""
        
        return db.query(Photo).filter(Photo.id == photo_id).first()

    @staticmethod
    def get_task_contacts(
        db: Session,
        task_id: UUID
    ) -> List[Contact]:
        """Retrieves all contacts for a task"""
        
        contacts = db.query(Contact).filter(
            Contact.task_id == task_id
        ).order_by(Contact.created_at.desc()).all()
        
        return contacts


    @staticmethod
    def get_tasks_by_status(
        db: Session,
        project_id: Optional[UUID] = None
    ) -> Dict[str, List[TaskResponse]]:
        """Gets tasks grouped by status for Kanban board view"""

        query = db.query(Task)
        if project_id:
            query = query.filter(Task.project_id == project_id)

        tasks = query.all()

        # Group by status
        result = {
            "pending": [],
            "in_progress": [],
            "completed": [],
            "blocked": []
        }

        for task in tasks:
            if task.status in result:
                result[task.status].append(
                    TaskResponse(
                        id=task.id,
                        project_id=task.project_id,
                        created_at=task.created_at.isoformat() if task.created_at else None,
                        updated_at=task.updated_at.isoformat() if task.updated_at else None,
                        assignees=[
                            TaskAssigneeResponse(
                                user_id=assignee.id,
                                user_name=assignee.profile.full_name,
                                user_email=assignee.profile.email,
                                assigned_at=task.created_at.isoformat() if task.created_at else None
                            )
                            for assignee in task.staffs
                        ] if task.staffs else [],
                        comments=[
                            TaskCommentResponse(
                                id=comment.id,
                                task_id=comment.task_id,
                                user_id=comment.staff_id,
                                created_at=comment.created_at.isoformat(),
                                user_name=comment.staff.profile.full_name
                            )
                            for comment in task.comment
                        ] if task.comment else []
                    )
                )

        return result

    @staticmethod
    def assign_user(
        db: Session,
        task_id: UUID,
        user_id: UUID
    ) -> bool:
        """Assigns a user to a task using the many-to-many relationship."""

        # Check if task exists
        task = db.query(Task).filter(Task.id == task_id).first()
        if not task:
            return False

        # Check if user exists
        staff = db.query(Staff).filter(Staff.id == user_id).first()
        if not staff:
            return False

        # Check if user is already assigned
        if staff in task.staffs:
            return False  # User is already assigned

        # Assign user to task
        task.staffs.append(staff)
        db.commit()
        db.refresh(task)

        return True


    @staticmethod
    def unassign_user(
        db: Session,
        task_id: UUID,
        user_id: UUID
    ) -> bool:
        """Unassigns a user from a task using the many-to-many relationship."""

        # Check if task exists
        task = db.query(Task).filter(Task.id == task_id).first()
        if not task:
            return False

        # Check if user exists
        staff = db.query(Staff).filter(Staff.id == user_id).first()
        if not staff:
            return False

        # Check if user is assigned
        if staff not in task.staffs:
            return False  # User is not assigned

        # Remove user from task
        task.staffs.remove(staff)
        db.commit()
        db.refresh(task)

        return True


    @staticmethod
    def get_task_statistics(db: Session, task_id: UUID) -> Optional[dict]:
        """Get detailed statistics for a task."""
        task = db.query(Task).filter(Task.id == task_id).first()
        if not task:
            return None

        comments_count = db.query(Comment).filter(
            Comment.task_id == task_id
        ).count()

        assignees_count = len(task.staffs)  # Uses many-to-many relationship

        return {
            "status": task.status,
            "priority": task.priority,
            "days_until_due": (task.due_date - datetime.now().date()).days if task.due_date else None,
            "comments_count": comments_count,
            "assignees_count": assignees_count,
            "last_updated": task.updated_at
        }
    
    @staticmethod
    def get_field_staff_tasks(
        db: Session,
        filters: TaskFilters,
        current_staff: Staff,
        skip: int = 0,
        limit: int = 100
    ) -> Tuple[List[Task], int]:
        """Get tasks assigned to a specific field staff member with filtering options."""
        # Start with a base query that joins the assigned staff and comments
        query = db.query(Task).\
            options(joinedload(Task.staffs).joinedload(Staff.profile)).\
            options(joinedload(Task.comment).joinedload(Comment.staff)).\
            options(joinedload(Task.photos)).\
            options(joinedload(Task.contacts)).\
            join(staff_tasks).\
            filter(staff_tasks.c.staff_id == current_staff.id)  # Only tasks assigned to this staff

        # Apply additional filters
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
    def get_tasks_for_staff(db: Session, current_staff: Staff, skip: int = 0, limit: int = 100) -> Tuple[List[TaskResponse], int]:
        """Get tasks for a current staff field staff"""
        query = db.query(Task).join(staff_tasks).filter(
            staff_tasks.c.staff_id == current_staff.id
        )
        total = query.count()
        query = query.offset(skip).limit(limit)
        tasks = query.all()
        return tasks, total
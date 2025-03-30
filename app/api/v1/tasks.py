from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query, status, File, UploadFile, Form
from sqlalchemy.orm import Session
from uuid import UUID
from app.utils.response import PaginatedResponse
import os

from app.core.deps import get_db, get_pagination_params
from app.middleware.auth import get_current_active_staff
from app.models.staff import Staff
from app.models.task import Task, Comment
from app.schemas.task import (
    TaskCreate, TaskUpdate, TaskResponse,
    TaskCommentCreate, TaskCommentResponse,
    TaskFilters, TaskAssigneeResponse,
    TaskCompleteUpdate, ContactCreate, TaskStatus
)
from app.services.task import TaskService

router = APIRouter()


@router.post("/", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def create_task(
    task_data: TaskCreate,
    db: Session = Depends(get_db),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Create a new task."""
    # Only project managers or admins can create tasks
    if current_staff.role not in ["project_manager", "admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only project managers can create tasks"
        )
        
    try:
        task: Task = TaskService.create_task(db, task_data, current_staff.id)
        
        # Format response to match expected schema
        task_dict = task.__dict__
        task_dict["created_at"] = task.created_at.isoformat()
        task_dict["updated_at"] = task.updated_at.isoformat()

        # Get staffs and comments to fit the response model
        staffs = task.staffs
        staffs_list = []
        for staff in staffs:
            staffs_list.append({
                "user_id": staff.id,
                "user_name": staff.profile.full_name,
                "user_email": staff.profile.email,
                "assigned_at": task.created_at
            })

        comment = task.comment
        # Format comment to fit the response model
        if comment:
            comment_dict = comment.__dict__
            comment_dict["created_at"] = comment.created_at.isoformat()
            comment_dict["user_id"] = comment.staff_id
            comment_dict["task_id"] = comment.task_id
            comment_dict["user_name"] = comment.staff.profile.full_name
            comment_dict["content"] = comment.content
            comments_list = [comment_dict]
        else:
            comments_list = []

        # Get contacts
        contacts_list = []
        for contact in task.contacts:
            contacts_list.append({
                "id": contact.id,
                "task_id": contact.task_id,
                "name": contact.name,
                "phone_number": contact.phone_number,
                "created_at": contact.created_at.isoformat() if contact.created_at else None
            })

        # Get photos
        photos_list = []
        for photo in task.photos:
            photos_list.append({
                "id": photo.id,
                "task_id": photo.task_id,
                "image_url": photo.image_url,
                "created_at": photo.created_at.isoformat() if photo.created_at else None
            })

        # Format the response to match TaskResponse
        task_response = {
            "id": task.id,
            "title": task.title,
            "description": task.description,
            "status": task.status,
            "priority": task.priority,
            "due_date": task.due_date,
            "project_id": task.project_id,
            "created_at": task.created_at,
            "updated_at": task.updated_at,
            "assignees": staffs_list,
            "comments": comments_list,
            "contacts": contacts_list,
            "photos": photos_list
        }
        
        return task_response

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/", response_model=PaginatedResponse[TaskResponse])
def get_tasks(
    search: Optional[str] = None,
    status: Optional[str] = None,
    priority: Optional[str] = None,
    due_date: Optional[str] = None,
    project_id: Optional[UUID] = None,
    assigned_to: Optional[UUID] = None,
    pagination: tuple[int, int] = Depends(get_pagination_params),
    db: Session = Depends(get_db),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Get tasks with filtering options based on user role.
    
    - For project managers: Returns all tasks from their managed projects
    - For field staff: Returns tasks assigned to them
    """
    skip, limit = pagination
    filters = TaskFilters(
        search=search,
        status=status,
        priority=priority,
        due_date=due_date,
        project_id=project_id,
        assigned_to=assigned_to
    )

    if current_staff.role in ["admin", "project_manager"]:
        # Project managers get tasks from their managed projects
        tasks, total = TaskService.get_tasks(db, filters, current_staff, skip, limit)
    else:
        # Field staff get tasks assigned to them
        tasks, total = TaskService.get_field_staff_tasks(db, filters, current_staff, skip, limit)

    # Convert ORM models to response models
    task_responses = []
    for task in tasks:
        task_responses.append({
            "id": task.id,
            "title": task.title,
            "description": task.description,
            "status": task.status,
            "priority": task.priority,
            "due_date": task.due_date.isoformat() if task.due_date else None,
            "project_id": task.project_id,
            "created_at": task.created_at.isoformat() if task.created_at else None,
            "updated_at": task.updated_at.isoformat() if task.updated_at else None,
            "assignees": [
                {
                    "user_id": staff.id,
                    "user_name": staff.profile.full_name if staff.profile else "Unknown",
                    "user_email": staff.profile.email if staff.profile else None,
                    "assigned_at": task.created_at.isoformat() if task.created_at else None
                } for staff in task.staffs if staff.profile
            ],
            "comments": [
                {
                    "id": task.comment.id,
                    "task_id": task.comment.task_id,
                    "user_id": task.comment.staff_id,
                    "created_at": task.comment.created_at.isoformat() if task.comment.created_at else None,
                    "user_name": task.comment.staff.profile.full_name if task.comment.staff and task.comment.staff.profile else "Unknown",
                    "content": task.comment.content
                }
            ] if task.comment else [],
            "photos": [
                {
                    "id": photo.id,
                    "task_id": photo.task_id,
                    "image_url": photo.image_url,
                    "created_at": photo.created_at.isoformat() if photo.created_at else None
                } for photo in task.photos
            ],
            "contacts": [
                {
                    "id": contact.id,
                    "task_id": contact.task_id,
                    "name": contact.name,
                    "phone_number": contact.phone_number,
                    "created_at": contact.created_at.isoformat() if contact.created_at else None
                } for contact in task.contacts
            ]
        })

    return {
        "items": task_responses,
        "total": total,
        "page": skip // limit + 1 if limit else 1,
        "page_size": limit
    }


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(
    task_id: UUID,
    db: Session = Depends(get_db),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Get a specific task by ID with role-based access control."""
    task = TaskService.get_task(db, task_id)

    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )

    # Role-based access control
    if current_staff.role == "project_manager":
        # Project managers can access tasks from their managed projects
        managed_project_ids = {project.id for project in current_staff.managed_projects}
        if task.project_id not in managed_project_ids:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not authorized to access this task"
            )
    elif current_staff.role == "field_staff":
        # Field staff can only access tasks assigned to them
        assigned_task_ids = {t.id for t in current_staff.tasks}
        if task.id not in assigned_task_ids:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not authorized to access this task"
            )

    # Format the response to match TaskResponse
    return {
        "id": task.id,
        "project_id": task.project_id,
        "title": task.title,
        "description": task.description,
        "status": task.status,
        "priority": task.priority,
        "due_date": task.due_date.isoformat() if task.due_date else None,
        "created_at": task.created_at.isoformat() if task.created_at else None,
        "updated_at": task.updated_at.isoformat() if task.updated_at else None,
        "assignees": [
            {
                "user_id": staff.id,
                "user_name": staff.profile.full_name if staff.profile else "Unknown",
                "user_email": staff.profile.email if staff.profile else None,
                "assigned_at": task.created_at.isoformat() if task.created_at else None
            }
            for staff in task.staffs if staff.profile
        ],
        "comments": [
            {
                "id": comment.id,
                "task_id": comment.task_id,
                "user_id": comment.staff.id if comment.staff and comment.staff.profile else None,
                "created_at": comment.created_at.isoformat() if comment.created_at else None,
                "user_name": comment.staff.profile.full_name if comment.staff and comment.staff.profile else "Unknown",
                "content": comment.content
            }
            for comment in [task.comment] if task.comment
        ],
        "photos": [
            {
                "id": photo.id,
                "task_id": photo.task_id,
                "image_url": photo.image_url,
                "created_at": photo.created_at.isoformat() if photo.created_at else None
            }
            for photo in task.photos
        ],
        "contacts": [
            {
                "id": contact.id,
                "task_id": contact.task_id,
                "name": contact.name,
                "phone_number": contact.phone_number,
                "created_at": contact.created_at.isoformat() if contact.created_at else None
            }
            for contact in task.contacts
        ]
    }


@router.put("/{task_id}", response_model=TaskResponse)
def update_task(
    task_id: UUID,
    task_data: TaskUpdate,
    db: Session = Depends(get_db),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Update a task with proper structure formatting and role-based access control."""
    
    task = TaskService.get_task(db, task_id)

    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )

    # Role-based access control
    has_permission = False
    
    if current_staff.role in ["admin", "project_manager"]:
        # Project managers can update tasks in their projects
        managed_project_ids = {project.id for project in current_staff.managed_projects}
        if task.project_id in managed_project_ids:
            has_permission = True
    
    # Field staff can update status of tasks assigned to them
    if current_staff.role == "field_staff":
        assigned_task_ids = {t.id for t in current_staff.tasks}
        if task.id in assigned_task_ids:
            # Field staff can only update status, not other fields
            if set(task_data.dict(exclude_unset=True).keys()) - {"status"}:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Field staff can only update task status"
                )
            has_permission = True
    
    if not has_permission:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to update this task"
        )

    # Perform update
    updated_task = TaskService.update_task(db, task_id, task_data)
    
    # Return properly formatted response
    return {
        "id": updated_task.id,
        "project_id": updated_task.project_id,
        "title": updated_task.title,
        "description": updated_task.description,
        "status": updated_task.status,
        "priority": updated_task.priority,
        "due_date": updated_task.due_date.isoformat() if updated_task.due_date else None,
        "created_at": updated_task.created_at.isoformat() if updated_task.created_at else None,
        "updated_at": updated_task.updated_at.isoformat() if updated_task.updated_at else None,
        "assignees": [
            {
                "user_id": staff.id,
                "user_name": staff.profile.full_name if staff.profile else "Unknown",
                "user_email": staff.profile.email if staff.profile else None,
                "assigned_at": updated_task.created_at.isoformat() if updated_task.created_at else None
            }
            for staff in updated_task.staffs if staff.profile
        ],
        "comments": [
            {
                "id": comment.id,
                "task_id": comment.task_id,
                "user_id": comment.staff.id if comment.staff and comment.staff.profile else None,
                "created_at": comment.created_at.isoformat() if comment.created_at else None,
                "user_name": comment.staff.profile.full_name if comment.staff and comment.staff.profile else "Unknown",
                "content": comment.content
            }
            for comment in [updated_task.comment] if updated_task.comment
        ],
        "photos": [
            {
                "id": photo.id,
                "task_id": photo.task_id,
                "image_url": photo.image_url,
                "created_at": photo.created_at.isoformat() if photo.created_at else None
            }
            for photo in updated_task.photos
        ],
        "contacts": [
            {
                "id": contact.id,
                "task_id": contact.task_id,
                "name": contact.name,
                "phone_number": contact.phone_number,
                "created_at": contact.created_at.isoformat() if contact.created_at else None
            }
            for contact in updated_task.contacts
        ]
    }


@router.post("/{task_id}/complete", response_model=TaskResponse)
async def complete_task(
    task_id: UUID,
    comment: Optional[str] = Form(None),
    contacts: Optional[str] = Form(None),
    photos: List[UploadFile] = File(None),
    db: Session = Depends(get_db),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Complete a task with optional comment, photos, and contacts."""
    import json
    
    # Parse contacts from JSON
    contact_list = []
    if contacts:
        try:
            contact_data = json.loads(contacts)
            for contact in contact_data:
                contact_list.append(ContactCreate(
                    name=contact["name"],
                    phone_number=contact["phone_number"]
                ))
        except:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid contacts format"
            )
    
    # Check if the task exists and user has permission
    task = TaskService.get_task(db, task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    # Check if staff is assigned to this task
    assigned_task_ids = {t.id for t in current_staff.tasks}
    if task.id not in assigned_task_ids and current_staff.role not in ["admin", "project_manager"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to complete this task"
        )
    
    # Create complete update data
    complete_data = TaskCompleteUpdate(
        status=TaskStatus.COMPLETED,
        comment=TaskCommentCreate(content=comment) if comment else None,
        contacts=contact_list
    )
    
    # Complete the task
    completed_task = TaskService.complete_task(db, task_id, current_staff.id, complete_data, photos)
    
    # Reload the task to get all relations
    updated_task = TaskService.get_task(db, task_id)
    
    # Return properly formatted response
    return {
        "id": updated_task.id,
        "project_id": updated_task.project_id,
        "title": updated_task.title,
        "description": updated_task.description,
        "status": updated_task.status,
        "priority": updated_task.priority,
        "due_date": updated_task.due_date.isoformat() if updated_task.due_date else None,
        "created_at": updated_task.created_at.isoformat() if updated_task.created_at else None,
        "updated_at": updated_task.updated_at.isoformat() if updated_task.updated_at else None,
        "assignees": [
            {
                "user_id": staff.id,
                "user_name": staff.profile.full_name if staff.profile else "Unknown",
                "user_email": staff.profile.email if staff.profile else None,
                "assigned_at": updated_task.created_at.isoformat() if updated_task.created_at else None
            }
            for staff in updated_task.staffs if staff.profile
        ],
        "comments": [
            {
                "id": comment.id,
                "task_id": comment.task_id,
                "user_id": comment.staff.id if comment.staff and comment.staff.profile else None,
                "created_at": comment.created_at.isoformat() if comment.created_at else None,
                "user_name": comment.staff.profile.full_name if comment.staff and comment.staff.profile else "Unknown",
                "content": comment.content
            }
            for comment in [updated_task.comment] if updated_task.comment
        ],
        "photos": [
            {
                "id": photo.id,
                "task_id": photo.task_id,
                "image_url": photo.image_url,
                "created_at": photo.created_at.isoformat() if photo.created_at else None
            }
            for photo in updated_task.photos
        ],
        "contacts": [
            {
                "id": contact.id,
                "task_id": contact.task_id,
                "name": contact.name,
                "phone_number": contact.phone_number,
                "created_at": contact.created_at.isoformat() if contact.created_at else None
            }
            for contact in updated_task.contacts
        ]
    }


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: UUID,
    db: Session = Depends(get_db),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Delete a task (Project Managers only)."""
    if current_staff.role not in ["project_manager", "admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only project managers can delete tasks"
        )
        
    success = TaskService.delete_task(db, task_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )


@router.post("/{task_id}/comments", response_model=TaskCommentResponse)
def add_task_comment(
    task_id: UUID,
    comment_data: TaskCommentCreate,
    db: Session = Depends(get_db),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Add a comment to a task (any authenticated user assigned to the task)."""
    # Check if the user is allowed to comment on this task (must be assigned or be a manager)
    task = TaskService.get_task(db, task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    # Check permission - both field staff and project managers can comment
    has_permission = False
    
    if current_staff.role in ["admin", "project_manager"]:
        # Project managers can comment on their project tasks
        managed_project_ids = {project.id for project in current_staff.managed_projects}
        if task.project_id in managed_project_ids:
            has_permission = True
    
    if current_staff.role == "field_staff":
        # Field staff can comment on tasks assigned to them
        assigned_task_ids = {t.id for t in current_staff.tasks}
        if task.id in assigned_task_ids:
            has_permission = True
    
    if not has_permission:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to comment on this task"
        )
    
    comment = TaskService.add_comment(db, task_id, current_staff.id, comment_data)
    if not comment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    return comment


@router.post("/{task_id}/photos", status_code=status.HTTP_201_CREATED)
async def add_task_photo(
    task_id: UUID,
    photo: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Add a photo to a task."""
    # Check if the user is allowed to add photos to this task
    task = TaskService.get_task(db, task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    # Check permission
    has_permission = False
    
    if current_staff.role in ["admin", "project_manager"]:
        managed_project_ids = {project.id for project in current_staff.managed_projects}
        if task.project_id in managed_project_ids:
            has_permission = True
    
    if current_staff.role == "field_staff":
        assigned_task_ids = {t.id for t in current_staff.tasks}
        if task.id in assigned_task_ids:
            has_permission = True
    
    if not has_permission:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to add photos to this task"
        )
    
    # Validate file type
    allowed_extensions = ['.jpg', '.jpeg', '.png']
    file_ext = os.path.splitext(photo.filename)[1].lower()
    
    if file_ext not in allowed_extensions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File type not allowed. Only JPG, JPEG and PNG are supported."
        )
    
    # Save the photo
    db_photo = TaskService.save_photo(db, task_id, photo)
    
    return {
        "id": db_photo.id,
        "task_id": db_photo.task_id,
        "image_url": db_photo.image_url,
        "created_at": db_photo.created_at.isoformat() if db_photo.created_at else None
    }


@router.get("/{task_id}/photos/{filename}")
async def get_task_photo(
    task_id: UUID,
    filename: str,
    db: Session = Depends(get_db),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Get a task photo by filename."""
    from fastapi.responses import FileResponse
    
    # Check if task exists and user has permission
    task = TaskService.get_task(db, task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    # Check permission
    has_permission = False
    if current_staff.role in ["admin", "project_manager"]:
        managed_project_ids = {project.id for project in current_staff.managed_projects}
        if task.project_id in managed_project_ids:
            has_permission = True
    
    if current_staff.role == "field_staff":
        assigned_task_ids = {t.id for t in current_staff.tasks}
        if task.id in assigned_task_ids:
            has_permission = True
    
    if not has_permission:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to view this task's photos"
        )
    
    # Get the photo
    file_path = f"uploads/tasks/{task_id}/{filename}"
    if not os.path.exists(file_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Photo not found"
        )
    
    return FileResponse(file_path)


@router.post("/{task_id}/contacts", status_code=status.HTTP_201_CREATED)
async def add_task_contact(
    task_id: UUID,
    contact_data: ContactCreate,
    db: Session = Depends(get_db),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Add a contact to a task."""
    # Check if the user is allowed to add contacts to this task
    task = TaskService.get_task(db, task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    # Check permission
    has_permission = False
    
    if current_staff.role in ["admin", "project_manager"]:
        managed_project_ids = {project.id for project in current_staff.managed_projects}
        if task.project_id in managed_project_ids:
            has_permission = True
    
    if current_staff.role == "field_staff":
        assigned_task_ids = {t.id for t in current_staff.tasks}
        if task.id in assigned_task_ids:
            has_permission = True
    
    if not has_permission:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to add contacts to this task"
        )
    
    # Add the contact
    db_contact = TaskService.add_contact(db, task_id, contact_data)
    
    return {
        "id": db_contact.id,
        "task_id": db_contact.task_id,
        "name": db_contact.name,
        "phone_number": db_contact.phone_number,
        "created_at": db_contact.created_at.isoformat() if db_contact.created_at else None
    }


@router.get("/{task_id}/comments", response_model=List[TaskCommentResponse])
def get_task_comments(
    task_id: UUID,
    db: Session = Depends(get_db),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Get all comments for a task with permission checks."""
    # Check if the user is allowed to view this task's comments
    task = TaskService.get_task(db, task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    # Check permission
    has_permission = False
    
    if current_staff.role in ["admin", "project_manager"]:
        managed_project_ids = {project.id for project in current_staff.managed_projects}
        if task.project_id in managed_project_ids:
            has_permission = True
    
    if current_staff.role == "field_staff":
        assigned_task_ids = {t.id for t in current_staff.tasks}
        if task.id in assigned_task_ids:
            has_permission = True
    
    if not has_permission:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to view comments for this task"
        )
    
    comments = TaskService.get_task_comments(db, task_id)
    return comments


@router.post("/{task_id}/assign/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def assign_user_to_task(
    task_id: UUID,
    user_id: UUID,
    db: Session = Depends(get_db),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Assign a user to a task (Project Managers only)."""
    if current_staff.role not in ["project_manager", "admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only project managers can assign users to tasks"
        )
        
    result = TaskService.assign_user(db, task_id, user_id)
    if not result:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User assignment failed"
        )


@router.delete("/{task_id}/assign/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def unassign_user_from_task(
    task_id: UUID,
    user_id: UUID,
    db: Session = Depends(get_db),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Remove a user from a task (Project Managers only)."""
    if current_staff.role not in ["project_manager", "admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only project managers can unassign users from tasks"
        )
        
    success = TaskService.unassign_user(db, task_id, user_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task assignment not found"
        )


@router.get("/{task_id}/statistics")
def get_task_statistics(
    task_id: UUID,
    db: Session = Depends(get_db),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Get detailed statistics for a task."""
    # Check if the user has access to this task
    task = TaskService.get_task(db, task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    
    # Check permission
    has_permission = False
    
    if current_staff.role in ["admin", "project_manager"]:
        managed_project_ids = {project.id for project in current_staff.managed_projects}
        if task.project_id in managed_project_ids:
            has_permission = True
    
    if current_staff.role == "field_staff":
        assigned_task_ids = {t.id for t in current_staff.tasks}
        if task.id in assigned_task_ids:
            has_permission = True
    
    if not has_permission:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to view statistics for this task"
        )
    
    stats = TaskService.get_task_statistics(db, task_id)
    if not stats:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    return stats
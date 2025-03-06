from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from uuid import UUID
from app.utils.response import PaginatedResponse

from app.core.deps import get_db, get_pagination_params
from app.middleware.auth import get_current_active_staff, require_project_manager
from app.models.staff import Staff
from app.models.task import Task, Comment
from app.schemas.task import (
    TaskCreate, TaskUpdate, TaskResponse,
    TaskCommentCreate, TaskCommentResponse,
    TaskFilters, TaskAssigneeResponse
)
from app.services.task import TaskService

router = APIRouter()


@router.post("/", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def create_task(
    task_data: TaskCreate,
    db: Session = Depends(get_db),
    is_project_manager: bool = Depends(require_project_manager),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Create a new task."""
    try:
        task: Task = TaskService.create_task(db, task_data, current_staff.id)
        
        # Convert datetime fields to ISO string before returning
        task_dict = task.__dict__
        task_dict["created_at"] = task.created_at.isoformat()
        task_dict["updated_at"] = task.updated_at.isoformat()

        # get the staffs and comments to fit the response model
        staffs = task.staffs
        staffs_list: List[TaskAssigneeResponse] = []
        for staff in staffs:
            staff_dict = staff.__dict__
            staff_dict["user_id"] = staff.id
            staff_dict["user_name"] = staff.profile.full_name
            staff_dict["user_email"] = staff.profile.email
            staff_dict["created_at"] = staff.created_at.isoformat() if isinstance(staff.created_at, datetime) else staff.created_at
            staff_dict['assigned_at'] = staff.tasks[0].created_at.isoformat() if isinstance(staff.tasks[0].created_at, datetime) else staff.tasks[0].created_at 
            staffs_list.append(staff_dict)

        comment: Comment = task.comment
        # make the comment fit the response model
        if comment:
            comment_dict = comment.__dict__
            comment_dict["created_at"] = comment.created_at.isoformat()
            comment_dict["user_id"] = comment.staff_id
            comment_dict["task_id"] = comment.task_id
            comment_dict["user_name"] = comment.staff.profile.full_name
            comment_dict["content"] = comment.content

            comments_list: List[TaskCommentResponse] = [comment_dict]
        else:
            comments_list: List[TaskCommentResponse] = []


        # fit the response model
        task_response: TaskResponse = {
            "id": task.id,
            "title": task.title,
            "description": task.description,
            "status": task.status,
            "priority": task.priority,
            "due_date": task.due_date,
            "project_id": task.project_id,
            "created_at": task.created_at.isoformat() if isinstance(task.created_at, datetime) else task.created_at,
            "updated_at": task.updated_at.isoformat() if isinstance(task.updated_at, datetime) else task.updated_at,
            "assignees": staffs,
            "comments": comments_list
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
    is_project_manager: bool = Depends(require_project_manager),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Get all tasks with optional filtering. Only for this project manager."""
    skip, limit = pagination
    filters = TaskFilters(
        search=search,
        status=status,
        priority=priority,
        due_date=due_date,
        project_id=project_id,
        assigned_to=assigned_to
    )

    tasks, total = TaskService.get_tasks(db, filters, current_staff, skip, limit)

    # Convert ORM models to response models
    task_responses = []
    for task in tasks:
        task_responses.append(TaskResponse(
            id=task.id,
            title=task.title,
            description=task.description,
            status=task.status,
            priority=task.priority,
            due_date=task.due_date,
            project_id=task.project_id,
            created_at=task.created_at.isoformat() if task.created_at else None,
            updated_at=task.updated_at.isoformat() if task.updated_at else None,
            assignees=[
                TaskAssigneeResponse(
                    user_id=staff.profile.id,
                    user_name=staff.profile.full_name,
                    user_email=staff.profile.email,
                    assigned_at=task.created_at.isoformat() if task.created_at else None
                ) for staff in task.staffs
            ],
            comments=[
                TaskCommentResponse(
                    staff_id=task.comment.staff.id,
                    staff_name=task.comment.staff.profile.full_name,
                    staff_email=task.comment.staff.profile.email,
                    content=task.comment.content
                )
            ] if task.comment else []
        ))

    return {
        "items": task_responses,
        "total": total,
        "page": skip // limit + 1,
        "page_size": limit
    }



@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(
    task_id: UUID,
    db: Session = Depends(get_db),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Get a specific task by ID with role-based restrictions."""
    task = TaskService.get_task(db, task_id)

    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )

    # Role-based access control
    if current_staff.role == "project_manager":
        managed_project_ids = {project.id for project in current_staff.managed_projects}
        if task.project_id not in managed_project_ids:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not authorized to access this task"
            )
    elif current_staff.role == "field_staff":
        assigned_task_ids = {t.id for t in current_staff.tasks}
        if task.id not in assigned_task_ids:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not authorized to access this task"
            )

    # Format the response to match `TaskResponse`
    task_response = TaskResponse(
        id=task.id,
        project_id=task.project_id,
        title=task.title,
        description=task.description,
        status=task.status,
        priority=task.priority,
        due_date=task.due_date.isoformat() if task.due_date else None,
        created_at=task.created_at.isoformat() if task.created_at else None,
        updated_at=task.updated_at.isoformat() if task.updated_at else None,
        assignees=[
            TaskAssigneeResponse(
                user_id=staff.profile.id,
                user_name=staff.profile.full_name,
                user_email=staff.profile.email,
                assigned_at=staff.created_at.isoformat() if staff.created_at else None
            )
            for staff in task.staffs if staff.profile  # Ensure profile exists
        ],
        comments=[
            TaskCommentResponse(
                id=comment.id,
                task_id=comment.task_id,
                user_id=comment.staff.profile.id if comment.staff.profile else None,
                created_at=comment.created_at.isoformat(),
                user_name=comment.staff.profile.full_name if comment.staff.profile else "Unknown",
                content=comment.content
            )
            for comment in [task.comment] if task.comment  # Ensure a comment exists
        ]
    )

    return task_response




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
    if current_staff.role == "project_manager":
        managed_project_ids = {project.id for project in current_staff.managed_projects}
        if task.project_id not in managed_project_ids:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not authorized to update this task"
            )
    elif current_staff.role == "field_staff":
        assigned_task_ids = {t.id for t in current_staff.tasks}
        if task.id not in assigned_task_ids:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not authorized to update this task"
            )

    # Perform update
    updated_task = TaskService.update_task(db, task_id, task_data)

    # Return properly formatted response
    return TaskResponse(
        id=updated_task.id,
        project_id=updated_task.project_id,
        title=updated_task.title,
        description=updated_task.description,
        status=updated_task.status,
        priority=updated_task.priority,
        due_date=updated_task.due_date.isoformat() if updated_task.due_date else None,
        created_at=updated_task.created_at.isoformat() if updated_task.created_at else None,
        updated_at=updated_task.updated_at.isoformat() if updated_task.updated_at else None,
        assignees=[
            TaskAssigneeResponse(
                user_id=staff.profile.id,
                user_name=staff.profile.full_name,
                user_email=staff.profile.email,
                assigned_at=staff.created_at.isoformat() if staff.created_at else None
            )
            for staff in updated_task.staffs if staff.profile  # Ensure profile exists
        ],
        comments=[
            TaskCommentResponse(
                id=comment.id,
                task_id=comment.task_id,
                user_id=comment.staff.profile.id if comment.staff.profile else None,
                created_at=comment.created_at.isoformat(),
                user_name=comment.staff.profile.full_name if comment.staff.profile else "Unknown",
                content=comment.content
            )
            for comment in [updated_task.comment] if updated_task.comment  # Ensure a comment exists
        ]
    )



@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: UUID,
    db: Session = Depends(get_db),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Delete a task."""
    success = TaskService.delete_task(db, task_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
# Task Comments


@router.post("/{task_id}/comments", response_model=TaskCommentResponse)
def add_task_comment(
    task_id: UUID,
    comment_data: TaskCommentCreate,
    db: Session = Depends(get_db),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Add a comment to a task."""
    comment = TaskService.add_comment(db, task_id, current_staff.id, comment_data)
    if not comment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    return comment


@router.get("/{task_id}/comments", response_model=List[TaskCommentResponse])
def get_task_comments(
    task_id: UUID,
    db: Session = Depends(get_db),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Get all comments for a task."""
    comments = TaskService.get_task_comments(db, task_id)
    return comments

# Task Assignments


@router.post("/{task_id}/assign/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def assign_user_to_task(
    task_id: UUID,
    user_id: UUID,
    db: Session = Depends(get_db),
    is_project_manager: bool = Depends(require_project_manager),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Assign a user to a task."""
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
    is_project_manager: bool = Depends(require_project_manager),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Remove a user from a task."""
    success = TaskService.unassign_user(db, task_id, user_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task assignment not found"
        )

# Task Statistics


@router.get("/{task_id}/statistics")
def get_task_statistics(
    task_id: UUID,
    db: Session = Depends(get_db),
    is_project_manager: bool = Depends(require_project_manager),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Get detailed statistics for a task."""
    stats = TaskService.get_task_statistics(db, task_id)
    if not stats:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    return stats

# Bulk Operations


# @router.post("/bulk/update-status")
# async def bulk_update_task_status(
#     task_ids: List[UUID],
#     status: str,
#     db: Session = Depends(get_db),
#     current_user: User = Depends(check_manager)
# ):
#     """Update status of multiple tasks at once."""
#     results = await TaskService.bulk_update_status(db, task_ids, status)
#     return results


# @router.post("/bulk/assign")
# async def bulk_assign_users(
#     task_id: UUID,
#     user_ids: List[UUID],
#     db: Session = Depends(get_db),
#     current_user: User = Depends(check_manager)
# ):
#     """Assign multiple users to a task at once."""
#     results = await TaskService.bulk_assign_users(db, task_id, user_ids)
#     return results

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from uuid import UUID
from app.utils.response import PaginatedResponse

from app.core.deps import get_db, get_pagination_params
from app.middleware.auth import get_current_active_user, check_manager
from app.models.user import User
from app.schemas.task import (
    TaskCreate, TaskUpdate, TaskResponse,
    TaskCommentCreate, TaskCommentResponse,
    TaskFilters
)
from app.services.task import TaskService

router = APIRouter()


@router.post("/", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def create_task(
    task_data: TaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(check_manager)
):
    """Create a new task."""
    try:
        task = TaskService.create_task(db, task_data, current_user.id)
        
        # Convert datetime fields to ISO string before returning
        task_dict = task.__dict__
        task_dict["created_at"] = task.created_at.isoformat()
        task_dict["updated_at"] = task.updated_at.isoformat()
        
        return task_dict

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
    current_user: User = Depends(get_current_active_user)
):
    """Get all tasks with optional filtering."""
    skip, limit = pagination
    filters = TaskFilters(
        search=search,
        status=status,
        priority=priority,
        due_date=due_date,
        project_id=project_id,
        assigned_to=assigned_to
    )
    tasks, total = TaskService.get_tasks(db, filters, skip, limit)
    return {
        "items": tasks,
        "total": total,
        "page": skip // limit + 1,
        "page_size": limit
    }


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(
    task_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get a specific task by ID."""
    task = await TaskService.get_task(db, task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    return task


@router.put("/{task_id}", response_model=TaskResponse)
async def update_task(
    task_id: UUID,
    task_data: TaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Update a task."""
    task = await TaskService.update_task(db, task_id, task_data)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    task_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(check_manager)
):
    """Delete a task."""
    success = await TaskService.delete_task(db, task_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )

# Task Comments


@router.post("/{task_id}/comments", response_model=TaskCommentResponse)
async def add_task_comment(
    task_id: UUID,
    comment_data: TaskCommentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Add a comment to a task."""
    comment = await TaskService.add_comment(
        db, task_id, current_user.id, comment_data
    )
    if not comment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    return comment


@router.get("/{task_id}/comments", response_model=List[TaskCommentResponse])
async def get_task_comments(
    task_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get all comments for a task."""
    comments = await TaskService.get_task_comments(db, task_id)
    return comments

# Task Assignments


@router.post("/{task_id}/assign/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def assign_user_to_task(
    task_id: UUID,
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(check_manager)
):
    """Assign a user to a task."""
    result = await TaskService.assign_user(db, task_id, user_id)
    if not result:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User assignment failed"
        )


@router.delete("/{task_id}/assign/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def unassign_user_from_task(
    task_id: UUID,
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(check_manager)
):
    """Remove a user from a task."""
    success = await TaskService.unassign_user(db, task_id, user_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task assignment not found"
        )

# Task Statistics


@router.get("/{task_id}/statistics")
async def get_task_statistics(
    task_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get detailed statistics for a task."""
    stats = await TaskService.get_task_statistics(db, task_id)
    if not stats:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )
    return stats

# Bulk Operations


@router.post("/bulk/update-status")
async def bulk_update_task_status(
    task_ids: List[UUID],
    status: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(check_manager)
):
    """Update status of multiple tasks at once."""
    results = await TaskService.bulk_update_status(db, task_ids, status)
    return results


@router.post("/bulk/assign")
async def bulk_assign_users(
    task_id: UUID,
    user_ids: List[UUID],
    db: Session = Depends(get_db),
    current_user: User = Depends(check_manager)
):
    """Assign multiple users to a task at once."""
    results = await TaskService.bulk_assign_users(db, task_id, user_ids)
    return results

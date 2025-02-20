from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.api import deps
from pydantic import UUID4
from app.services.task_assignment import crud_task_assignment
from app.schemas.task import (
    TaskAssignmentCreate,
    TaskAssignmentUpdate,
    TaskAssignmentResponse,
    BulkTaskAssignment,
    TaskAssignmentStatus,
    TaskCreate,
    TaskResponse
)
from app.services.task import crud_task
from app.models.user import User

router = APIRouter()


@router.post("/", response_model=TaskResponse)
def create_task(
    *,
    db: Session = Depends(deps.get_db),
    task_in: TaskCreate,
    current_user: User = Depends(deps.get_current_active_user)
):
    """
    Create a new task with optional user assignments
    """
    # Verify project exists and user has access

    try:
        return crud_task.create(db, obj_in=task_in)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/assignments/single", response_model=TaskAssignmentResponse)
def assign_user_to_task(
    *,
    db: Session = Depends(deps.get_db),
    assignment_in: TaskAssignmentCreate,
    current_user: User = Depends(deps.get_current_active_user)
):
    """
    Assign a single user to a task
    """
    # Verify task exists
    task = crud_task.get(db, id=assignment_in.task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )

    # Check if user is already assigned
    # existing_assignment = crud_task_assignment.get_user_assignments(
    #     db, task_id=assignment_in.task_id, user_id=assignment_in.user_id
    # )
    # if existing_assignment:
    #     raise HTTPException(
    #         status_code=status.HTTP_400_BAD_REQUEST,
    #         detail="User is already assigned to this task"
    #     )

    return crud_task.add_assignment(db, task_id=assignment_in.task_id, user_id=assignment_in.user_id)


@router.post("/assignments/bulk", response_model=List[TaskAssignmentResponse])
def bulk_assign_task(
    *,
    db: Session = Depends(deps.get_db),
    assignment_in: BulkTaskAssignment,
    current_user: User = Depends(deps.get_current_active_user)
):
    """
    Assign a task to multiple users at once
    """
    # Verify task exists and user has permission
    task = crud_task.get(db, id=assignment_in.task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )

    return crud_task_assignment.bulk_assign(db, obj_in=assignment_in)


@router.put("/assignments/{task_id}/{user_id}", response_model=TaskAssignmentResponse)
def update_task_assignment(
    *,
    db: Session = Depends(deps.get_db),
    task_id: UUID4,
    user_id: UUID4,
    update_in: TaskAssignmentUpdate,
    current_user: User = Depends(deps.get_current_active_user)
):
    """
    Update a task assignment (status, progress, etc.)
    """
    assignment = crud_task_assignment.get_assignment(
        db, task_id=task_id, user_id=user_id)
    if not assignment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task assignment not found"
        )

    # Only assigned user or admin can update
    if current_user.id != user_id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update this assignment"
        )

    return crud_task_assignment.update_assignment(
        db, db_obj=assignment, obj_in=update_in
    )


@router.get("/assignments/user/{user_id}", response_model=List[TaskAssignmentResponse])
def get_user_assignments(
    user_id: UUID4,
    status: Optional[TaskAssignmentStatus] = None,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    """
    Get all task assignments for a specific user
    """
    if current_user.id != user_id and current_user.role not in ["admin", "project_manager"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view these assignments"
        )

    return crud_task_assignment.get_user_assignments(db, user_id=user_id, status=status)


@router.get("/assignments/task/{task_id}", response_model=List[TaskAssignmentResponse])
def get_task_assignments(
    task_id: UUID4,
    status: Optional[TaskAssignmentStatus] = None,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    """
    Get all assignments for a specific task
    """
    return crud_task_assignment.get_task_assignments(db, task_id=task_id, status=status)

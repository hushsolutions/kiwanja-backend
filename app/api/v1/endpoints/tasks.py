from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.api import deps
from app.services.task import crud_task
from app.schemas.task import (
    TaskCreate,
    TaskResponse,
    TaskStatus,
    TaskAssignmentCreate,
    TaskAssignmentResponse
)
from app.models.user import User

router = APIRouter()


@router.post("/", response_model=TaskResponse)
def create_task(
    *,
    db: Session = Depends(deps.get_db),
    task_in: TaskCreate,
    current_user: User = Depends(deps.get_current_user)
):
    return crud_task.create(db, obj_in=task_in)


@router.get("/project/{project_id}", response_model=List[TaskResponse])
def read_project_tasks(
    project_id: str,
    status: Optional[TaskStatus] = None,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_user)
):
    return crud_task.get_project_tasks(db, project_id=project_id, status=status)


@router.post("/assignments", response_model=TaskAssignmentResponse)
def assign_user_to_task(
    *,
    db: Session = Depends(deps.get_db),
    assignment_in: TaskAssignmentCreate,
    current_user: User = Depends(deps.get_current_user)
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
    existing_assignment = crud_task.get_user_assignment(
        db, task_id=assignment_in.task_id, user_id=assignment_in.user_id
    )
    if existing_assignment:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User is already assigned to this task"
        )

    return crud_task.assign_user(db, obj_in=assignment_in)

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.api import deps
from app.services.task import crud_task
from app.schemas.task import (
    TaskCreate,
    TaskUpdate,
    TaskResponse,
    TaskStatus,
    TaskAssignmentCreate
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


@router.post("/assignments", response_model=List[TaskResponse])
def assign_users_to_task(
    *,
    db: Session = Depends(deps.get_db),
    assignment_in: TaskAssignmentCreate,
    current_user: User = Depends(deps.get_current_user)
):
    return crud_task.assign_users(
        db,
        task_id=assignment_in.task_id,
        user_ids=assignment_in.user_ids
    )

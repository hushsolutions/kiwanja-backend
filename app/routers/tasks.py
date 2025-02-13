from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID

from app.db import get_db
from app.services.task import TaskCRUD
from app.schemas.task import (
    TaskCreate,
    TaskUpdate,
    TaskResponse,
    TaskAssignmentCreate,
    TaskAssignmentResponse,
    TaskStatus
)

router = APIRouter()


@router.post("/", response_model=TaskResponse)
def create_task(task_in: TaskCreate, db: Session = Depends(get_db)):
    return TaskCRUD.create(db, data=task_in)


@router.get("/project/{project_id}", response_model=List[TaskResponse])
def list_project_tasks(
    project_id: UUID,
    status: Optional[TaskStatus] = None,
    db: Session = Depends(get_db)
):
    return TaskCRUD.get_by_project(db, project_id, status.value if status else None)


@router.get("/{task_id}", response_model=TaskResponse)
def get_task(task_id: UUID, db: Session = Depends(get_db)):
    task = TaskCRUD.get(db, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.put("/{task_id}", response_model=TaskResponse)
def update_task(task_id: UUID, task_in: TaskUpdate, db: Session = Depends(get_db)):
    task = TaskCRUD.get(db, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return TaskCRUD.update(db, db_obj=task, data=task_in)


@router.delete("/{task_id}")
def delete_task(task_id: UUID, db: Session = Depends(get_db)):
    if not TaskCRUD.delete(db, task_id=task_id):
        raise HTTPException(status_code=404, detail="Task not found")
    return {"status": "success"}


@router.post("/assignments", response_model=TaskAssignmentResponse)
def assign_task(assignment_in: TaskAssignmentCreate, db: Session = Depends(get_db)):
    return TaskCRUD.assign_user(db, data=assignment_in)


@router.post("/assignments/{assignment_id}/complete", response_model=TaskAssignmentResponse)
def complete_task(assignment_id: UUID, db: Session = Depends(get_db)):
    assignment = TaskCRUD.complete_assignment(db, assignment_id=assignment_id)
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")
    return assignment

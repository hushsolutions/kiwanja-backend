from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID

from app.db import get_db
from app.services.project import ProjectCRUD
from app.schemas.project import (
    ProjectCreate,
    ProjectUpdate,
    ProjectResponse,
    ProjectStatus
)

router = APIRouter()


@router.post("/", response_model=ProjectResponse)
def create_project(
    project_in: ProjectCreate,
    db: Session = Depends(get_db)
) -> ProjectResponse:
    project = ProjectCRUD.create(db, data=project_in)
    return project


@router.get("/", response_model=List[ProjectResponse])
def list_projects(
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
    manager_id: Optional[UUID] = None,
    status: Optional[ProjectStatus] = None
) -> List[ProjectResponse]:
    projects = ProjectCRUD.get_multi(
        db,
        skip=skip,
        limit=limit,
        manager_id=manager_id,
        status=status.value if status else None
    )
    return projects


@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(
    project_id: UUID,
    db: Session = Depends(get_db)
) -> ProjectResponse:
    project = ProjectCRUD.get(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.put("/{project_id}", response_model=ProjectResponse)
def update_project(
    project_id: UUID,
    project_in: ProjectUpdate,
    db: Session = Depends(get_db)
) -> ProjectResponse:
    project = ProjectCRUD.get(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    updated_project = ProjectCRUD.update(db, db_obj=project, data=project_in)
    return updated_project


@router.delete("/{project_id}")
def delete_project(
    project_id: UUID,
    db: Session = Depends(get_db)
) -> dict:
    if not ProjectCRUD.delete(db, project_id=project_id):
        raise HTTPException(status_code=404, detail="Project not found")
    return {"status": "success"}

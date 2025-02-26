from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from uuid import UUID

from app.core.deps import get_db, get_pagination_params
from app.middleware.auth import get_current_active_user, check_roles, check_manager
from app.models.user import User
from app.schemas.project import (
    ProjectCreate, ProjectUpdate, ProjectResponse,
    ProjectMemberCreate, ProjectMemberUpdate, ProjectMemberResponse,
    ProjectFilters
)
from app.services.project import ProjectService

router = APIRouter()


@router.post("/", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    project_data: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(check_roles(["admin", "project_manager"]))
):
    """Create a new project."""
    try:
        project = await ProjectService.create_project(db, project_data)
        return project
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/", response_model=List[ProjectResponse])
async def get_projects(
    search: Optional[str] = None,
    status: Optional[str] = None,
    priority: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    manager_id: Optional[UUID] = None,
    pagination: tuple[int, int] = Depends(get_pagination_params),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get all projects with optional filtering."""
    skip, limit = pagination
    filters = ProjectFilters(
        search=search,
        status=status,
        priority=priority,
        start_date=start_date,
        end_date=end_date,
        manager_id=manager_id
    )
    projects, total = await ProjectService.get_projects(db, filters, skip, limit)
    return {
        "items": projects,
        "total": total,
        "page": skip // limit + 1,
        "page_size": limit
    }


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get a specific project by ID."""
    project = await ProjectService.get_project(db, project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    return project


@router.put("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: UUID,
    project_data: ProjectUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(check_manager)
):
    """Update a project."""
    project = await ProjectService.update_project(db, project_id, project_data)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    return project


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(check_roles(["admin", "project_manager"]))
):
    """Delete a project."""
    success = await ProjectService.delete_project(db, project_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )

# Project Members endpoints


@router.post("/{project_id}/members", response_model=ProjectMemberResponse)
async def add_project_member(
    project_id: UUID,
    member_data: ProjectMemberCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(check_manager)
):
    """Add a member to a project."""
    member = await ProjectService.add_project_member(db, project_id, member_data)
    if not member:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Member already exists or project not found"
        )
    return member


@router.get("/{project_id}/members", response_model=List[ProjectMemberResponse])
async def get_project_members(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get all members of a project."""
    # might get reponsevalidator error
    members = await ProjectService.get_project_members(db, project_id)
    return members


@router.put("/{project_id}/members/{user_id}", response_model=ProjectMemberResponse)
async def update_project_member(
    project_id: UUID,
    user_id: UUID,
    member_data: ProjectMemberUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(check_manager)
):
    """Update a project member's role."""
    member = await ProjectService.update_project_member(db, project_id, user_id, member_data)
    if not member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project member not found"
        )
    return member


@router.delete("/{project_id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_project_member(
    project_id: UUID,
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(check_roles(["admin", "project_manager"]))
):
    """Remove a member from a project."""
    success = await ProjectService.remove_project_member(db, project_id, user_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project member not found"
        )

# Project Statistics and Analytics


@router.get("/{project_id}/statistics")
async def get_project_statistics(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get project statistics including task completion, member activity, etc."""
    project = await ProjectService.get_project(db, project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )

    # Name error
    stats = await ProjectService.get_project_statistics(db, project_id)
    return stats

# Bulk Operations


@router.post("/bulk/members")
async def bulk_add_members(
    project_id: UUID,
    member_data: List[ProjectMemberCreate],
    db: Session = Depends(get_db),
    current_user: User = Depends(check_roles(["admin", "project_manager"]))
):
    # Where is the project_id retrieved from?
    """Add multiple members to a project at once."""
    # Name error
    results = await ProjectService.bulk_add_members(db, project_id, member_data)
    return results

# Project Task Summary


@router.get("/{project_id}/tasks/summary")
async def get_project_task_summary(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get summary of tasks in the project."""
    # Name error
    summary = await ProjectService.get_task_summary(db, project_id)
    return summary

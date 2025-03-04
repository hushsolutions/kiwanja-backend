from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.project import (
    ProjectCreate, 
    ProjectResponse, 
    ProjectUpdate,
    ProjectListResponse,
    ProjectFilters
)
from app.services.project import ProjectService
from app.models.profile import User
from app.core.deps import get_db
from app.middleware.auth import get_current_user

router = APIRouter()

@router.post("/", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
def create_project(
    project_data: ProjectCreate, 
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new project"""
    project = ProjectService.create_project(db, project_data, current_user.id)
    return project

@router.get("/", response_model=ProjectListResponse)
def get_projects(
    status: Optional[str] = None,
    priority: Optional[str] = None,
    search: Optional[str] = None,
    sort_by: Optional[str] = "created_at",
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all projects with optional filtering"""
    # Create a filters model from query params
    filters = ProjectFilters(
        status=status,
        priority=priority,
        search=search,
        sort_by=sort_by
    )
    
    projects, total = ProjectService.get_projects(db, filters, skip, limit)
    return {
        "items": projects,
        "total": total,
        "skip": skip,
        "limit": limit
    }

@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get a specific project by ID"""
    project = ProjectService.get_project(db, project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    return project

@router.put("/{project_id}", response_model=ProjectResponse)
def update_project(
    project_id: str,
    project_data: ProjectUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update a project"""
    # TODO: Add permission check - only managers or admins should update
    
    updated_project = ProjectService.update_project(db, project_id, project_data)
    if not updated_project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    return updated_project

@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete a project"""
    # TODO: Add permission check - only managers or admins should delete
    
    deleted = await ProjectService.delete_project(db, project_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    return None

@router.post("/{project_id}/members/{user_id}", response_model=ProjectResponse)
async def add_project_member(
    project_id: str,
    user_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Add a member to a project"""
    # TODO: Add permission check - only managers or admins should add members
    
    updated_project = await ProjectService.add_member(db, project_id, user_id)
    if not updated_project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project or user not found"
        )
    return updated_project

@router.delete("/{project_id}/members/{user_id}", response_model=ProjectResponse)
async def remove_project_member(
    project_id: str,
    user_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Remove a member from a project"""
    # TODO: Add permission check - only managers or admins should remove members
    
    updated_project = await ProjectService.remove_member(db, project_id, user_id)
    if not updated_project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project or member not found"
        )
    return updated_project
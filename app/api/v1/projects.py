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
from app.core.deps import get_db
from app.middleware.auth import require_project_manager, get_current_active_staff
from app.models.staff import Staff
from app.models.project import Project
router = APIRouter()

@router.post("/", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
def create_project(
    project_data: ProjectCreate, 
    db: AsyncSession = Depends(get_db),
    is_project_manager: bool = Depends(require_project_manager),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Create a new project"""
    project : Project = ProjectService.create_project(db, project_data, current_staff)

    # get the staff members in the project to fit the response model
    staff_members = project.staffs
    staff_members_list = []
    for staff in staff_members:
        staff_members_list.append({
            "id": staff.id,
            "name": staff.profile.full_name,
            "email": staff.profile.email,
        })

    # make project fit the response model
    project = {
        "id": project.id,
        "name": project.name,
        "description": project.description,
        "status": project.status,
        "priority": project.priority,
        "location": project.location,
        "start_date": project.start_date,
        "end_date": project.end_date,
        "manager_id": project.manager_id,
        "members": staff_members_list,
        "progress": project.progress,
        "created_at": project.created_at,
        "updated_at": project.updated_at,
    }   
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
    is_project_manager: bool = Depends(require_project_manager),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Get all projects with optional filtering"""
    # Create a filters model from query params
    filters = ProjectFilters(
        status=status,
        priority=priority,
        search=search,
        sort_by=sort_by
    )
    
    projects, total = ProjectService.get_projects(db, current_staff, filters, skip, limit)

    # make projects fit the response model
    projects_list = []
    for project in projects:
        staff_members_list = []
        for staff in project.staffs:
            staff_members_list.append({
                "id": staff.id,
                "full_name": staff.profile.full_name,
                "email": staff.profile.email,
            })
        projects_list.append({
            "id": project.id,
            "name": project.name,
            "description": project.description,
            "status": project.status,
            "priority": project.priority,
            "location": project.location,
            "start_date": project.start_date,
            "end_date": project.end_date,
            "manager_id": project.manager_id,
            "members": staff_members_list,
            "progress": project.progress,
            "created_at": project.created_at,
            "updated_at": project.updated_at,
        }) 

    return {
        "items": projects_list,
        "total": total,
        "skip": skip,
        "limit": limit
    }

@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    is_project_manager: bool = Depends(require_project_manager),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Get a specific project by ID"""
    project = ProjectService.get_project(db, project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not f   ound"
        )
   
    # get the staff members in the project to fit the response model
    staff_members = project.staffs
    staff_members_list = []
    for staff in staff_members:
        staff_members_list.append({
            "id": staff.id,
            "full_name": staff.profile.full_name,
            "email": staff.profile.email,
        })

     # make project fit the response model
    project = {
        "id": project.id,
        "name": project.name,
        "description": project.description,
        "status": project.status,
        "priority": project.priority,
        "location": project.location,
        "start_date": project.start_date,
        "end_date": project.end_date,
        "manager_id": project.manager_id,
        "progress": project.progress,
        "created_at": project.created_at,
        "updated_at": project.updated_at,
    }

    project["members"] = staff_members_list

    return project

@router.put("/{project_id}", response_model=ProjectResponse)
def update_project(
    project_id: str,
    project_data: ProjectUpdate,
    db: AsyncSession = Depends(get_db),
    is_project_manager: bool = Depends(require_project_manager),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Update a project"""
    
    updated_project = ProjectService.update_project(db, project_id, project_data)
    if not updated_project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    # get the staff members in the project to fit the response model
    staff_members = updated_project.staffs
    staff_members_list = []
    for staff in staff_members:
        staff_members_list.append({
            "id": staff.id,
            "full_name": staff.profile.full_name,
            "email": staff.profile.email,
        })

    # make project fit the response model
    updated_project = {
        "id": updated_project.id,
        "name": updated_project.name,
        "description": updated_project.description,
        "status": updated_project.status,
        "priority": updated_project.priority,
        "location": updated_project.location,
        "start_date": updated_project.start_date,
        "end_date": updated_project.end_date,
        "manager_id": updated_project.manager_id,
        "members": staff_members_list,
        "progress": updated_project.progress,
        "created_at": updated_project.created_at,
        "updated_at": updated_project.updated_at,
    }   

    return updated_project

@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    is_project_manager: bool = Depends(require_project_manager),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Delete a project"""
    # check if the project is owned by the current staff
    project = ProjectService.get_project(db, project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    # check if the current staff is the manager of the project
    if current_staff.id != project.manager_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not allowed to delete this project"
        )
    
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
    staff_id: str,
    db: AsyncSession = Depends(get_db),
    is_project_manager: bool = Depends(require_project_manager),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Add a member to a project"""
    # check if the project is owned by the current staff
    project = ProjectService.get_project(db, project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    # check if the current staff is the manager of the project
    if current_staff.id != project.manager_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not allowed to add members to this project"
        )
    
    updated_project = await ProjectService.add_member(db, project, staff_id)
    if not updated_project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Staff not found"
        )
    
    # get the staff members in the project to fit the response model
    staff_members = updated_project.staffs
    staff_members_list = []
    for staff in staff_members:
        staff_members_list.append({
            "id": staff.id,
            "full_name": staff.profile.full_name,
            "email": staff.profile.email,
        })  

    # make project fit the response model
    updated_project = {
        "id": updated_project.id,
        "name": updated_project.name,
        "description": updated_project.description,
        "status": updated_project.status,
        "priority": updated_project.priority,
        "location": updated_project.location,
        "start_date": updated_project.start_date,
        "end_date": updated_project.end_date,
        "manager_id": updated_project.manager_id,
        "members": staff_members_list,
        "progress": updated_project.progress,
        "created_at": updated_project.created_at,
        "updated_at": updated_project.updated_at,
    }   
    return updated_project

@router.delete("/{project_id}/members/{user_id}", response_model=ProjectResponse)
async def remove_project_member(
    project_id: str,
    staff_id: str,
    db: AsyncSession = Depends(get_db),
    is_project_manager: bool = Depends(require_project_manager),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Remove a member from a project"""
    # check if the project is owned by the current staff
    project = ProjectService.get_project(db, project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    # check if the current staff is the manager of the project
    if current_staff.id != project.manager_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not allowed to remove members from this project"
        )
    updated_project = await ProjectService.remove_member(db, project, staff_id)
    if not updated_project: 
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Member not found in the project"
        )
    
    # get the staff members in the project to fit the response model
    staff_members = updated_project.staffs
    staff_members_list = []
    for staff in staff_members:
        staff_members_list.append({
            "id": staff.id,
            "full_name": staff.profile.full_name,
            "email": staff.profile.email,
        })
    
    # make project fit the response model
    updated_project = {
        "id": updated_project.id,
        "name": updated_project.name,
        "description": updated_project.description,
        "status": updated_project.status,
        "priority": updated_project.priority,
        "location": updated_project.location,
        "start_date": updated_project.start_date,
        "end_date": updated_project.end_date,
        "manager_id": updated_project.manager_id,
        "members": staff_members_list,
        "progress": updated_project.progress,
        "created_at": updated_project.created_at,
        "updated_at": updated_project.updated_at,
    }
    
    return updated_project
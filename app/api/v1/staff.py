from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from uuid import UUID

from app.core.deps import get_db, get_pagination_params
from app.middleware.auth import require_project_manager, require_field_staff, get_current_active_staff
from app.schemas.staff import (
    StaffStatus, LocationPoint, StaffCreate, StaffUpdate, StaffResponse,
    StaffLocation, StaffFilters, AttendanceRecord, StaffListResponse
)
from app.models.project import Project
from app.models.staff import Staff
from app.models.location import LocationPoint as LocationPointModel
from app.services.staff import StaffService
from app.schemas.staff import LocationAccuracy, ConnectionStatus

router = APIRouter()


@router.post("/", response_model=StaffResponse, status_code=status.HTTP_201_CREATED)
def create_staff_member(
    staff_data: StaffCreate,
    db: Session = Depends(get_db),
    is_project_manager: bool = Depends(require_project_manager),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Create a new staff member."""
    try:
        # create
        staff = StaffService.create_staff(db, current_staff, staff_data)

        # get the field_staff project
        project: Project = staff.projects[0]

        # make staff fit the response model
        staff = {
            "id": staff.id,
            "user_id": staff.id,
            "status": staff.status,
            "current_location": staff.current_location,
            "department": staff.department,
            "contact_info": staff.profile.contact_info,
            "created_at": staff.created_at,
            "updated_at": staff.updated_at,
            "user_name": staff.profile.full_name,
            "user_email": staff.profile.email,
            "current_project": project.name
        }
        return staff
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/", response_model=StaffListResponse)
def get_staff_list(
    search: Optional[str] = None,
    status: Optional[StaffStatus] = None,
    department: Optional[str] = None,
    project_id: Optional[UUID] = None,
    location_radius: Optional[float] = None,
    location_center: Optional[LocationPoint] = None,
    pagination: tuple[int, int] = Depends(get_pagination_params),
    db: Session = Depends(get_db),
    is_project_manager: bool = Depends(require_project_manager),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Get a list of staff members."""
    
    skip, limit = pagination
    filters = StaffFilters(
        search=search,
        status=status,
        department=department,
        project_id=project_id,
        location_radius=location_radius,
        location_center=location_center
    )
    
    staff_members, total = StaffService.get_staff_list(db, current_staff, filters, skip, limit)
    print(staff_members, "staff_members")
    
    # Return the data in the expected format
    return {
        "items": staff_members,
        "total": total,
        "page": skip // limit + 1 if limit else 1,
        "page_size": limit
    }

@router.get("/nearby")
def get_nearby_staff(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
    radius: float = Query(..., gt=0),  # in meters
    project_id: Optional[UUID] = None,
    db: Session = Depends(get_db),
    is_project_manager: bool = Depends(require_project_manager),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Get staff members within a specific radius of a location."""
    nearby_staff = StaffService.get_nearby_staff(
        db,
        current_staff,
        latitude,
        longitude,
        radius,
        project_id
    )
    print(nearby_staff, "nearby_staff") 
    return nearby_staff

@router.get("/{staff_id}", response_model=StaffResponse)
def get_staff_member(
    staff_id: UUID,
    db: Session = Depends(get_db),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Get a specific staff member by ID."""
    staff = StaffService.get_staff(db, staff_id)
    if not staff:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Staff member not found"
        )
    
    # get the current project of the staff
    project: Project = staff.projects[0]

    staff = {
                "id": staff.id,
                "user_id": staff.id,
                "status": staff.status,
                "current_location": staff.current_location,
                "department": staff.department,
                "contact_info": staff.profile.contact_info,
                "created_at": staff.created_at,
                "updated_at": staff.updated_at,
                # Add the missing fields from related User model
                "user_name": staff.profile.full_name,
                "user_email": staff.profile.email,
                "current_project": project.name
            }
    return staff


@router.put("/{staff_id}", response_model=StaffResponse)
async def update_staff_member(
    staff_id: UUID,
    staff_data: StaffUpdate,
    db: Session = Depends(get_db),
    is_field_staff: bool = Depends(require_field_staff),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Update a staff member."""
    if current_staff.id != staff_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update other staff members"
        )
    
    staff = await StaffService.update_staff(db, staff_id, staff_data)
    if not staff:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Staff member not found"
        )
    
    # make staff fit the response model
    staff = {
        "id": staff.id,
        "user_id": staff.id,
        "status": staff.status,
        "current_location": staff.current_location,
        "department": staff.department,
        "contact_info": staff.profile.contact_info,
        "created_at": staff.created_at,
        "updated_at": staff.updated_at,
        "user_name": staff.profile.full_name,
        "user_email": staff.profile.email,
        "current_project": staff.project.name
    }   
    return staff


@router.post("/{staff_id}/location", response_model=StaffResponse)
async def update_staff_location(
    staff_id: UUID,
    location_data: StaffLocation,
    db: Session = Depends(get_db),
    is_field_staff: bool = Depends(require_field_staff),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Update a staff member's location."""
    if current_staff.id != staff_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update other staff locations"
        )

    staff = await StaffService.update_location(db, location_data)
    if not staff:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Staff member not found"
        )
    
    # get the current project of the staff
    project = db.query(Project).filter(Project.id == staff.project_id).order_by(Project.created_at.desc()).first()
    
    # make staff fit the response model
    staff = {
        "id": staff.id,
        "user_id": staff.id,
        "status": staff.status,
        "current_location": staff.current_location,
        "department": staff.department,
        "contact_info": staff.profile.contact_info,
        "created_at": staff.created_at,
        "updated_at": staff.updated_at,
        "user_name": staff.profile.full_name,
        "user_email": staff.profile.email,
        "current_project": project.name
    }   
    return staff


@router.post("/{staff_id}/attendance", response_model=AttendanceRecord, status_code=status.HTTP_201_CREATED, description="Record staff attendance")
def record_staff_attendance(
    staff_id: UUID,
    attendance_data: AttendanceRecord,
    db: Session = Depends(get_db),
    is_field_staff: bool = Depends(require_field_staff),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Record staff attendance."""
    if current_staff.id != staff_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to record other staff attendance"
        )

    attendance = StaffService.record_attendance(db, current_staff, attendance_data)

    # get latest location point
    latest_location = db.query(LocationPointModel).filter(LocationPointModel.staff_id == staff_id).order_by(LocationPointModel.created_at.desc()).first()

    # make attendance fit the response model
    attendance = {
        "id": attendance.id,
        "staff_id": attendance.staff_id,
        "date": attendance.date,
        "check_in": attendance.check_in,
        "check_out": attendance.check_out,
        "status": attendance.status,
        "location": {
            "latitude": latest_location.latitude,
            "longitude": latest_location.longitude,
            "accuracy": latest_location.accuracy,
            "accuracy_level": latest_location.accuracy_level,
            "timestamp": latest_location.updated_at,
            "battery_level": latest_location.battery_level,
            # "connection_status": latest_location.connection_status,
            # "speed": latest_location.speed,
            # "heading": latest_location.heading,
            # "altitude": latest_location.altitude,
        }   ,
        "notes": attendance.notes
    }       
    return attendance

# update attendance
@router.put("/{staff_id}/attendance", response_model=AttendanceRecord)
def update_attendance(
    staff_id: UUID,
    attendance_data: AttendanceRecord,
    db: Session = Depends(get_db),
    is_field_staff: bool = Depends(require_field_staff),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Update attendance."""
    if current_staff.id != staff_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update other staff attendance"
        )
    
    attendance = StaffService.update_attendance(db, current_staff, attendance_data)
    if not attendance:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Attendance record not found"
        )
    
    # get latest location point
    latest_location = db.query(LocationPointModel).filter(LocationPointModel.staff_id == staff_id).order_by(LocationPointModel.created_at.desc()).first()
    
    # make attendance fit the response model
    attendance = {
        "id": attendance.id,
        "staff_id": attendance.staff_id,
        "date": attendance.date,
        "check_in": attendance.check_in,
        "check_out": attendance.check_out,
        "status": attendance.status,
        "location": {
            "latitude": latest_location.latitude if latest_location else 0,
            "longitude": latest_location.longitude if latest_location else 0,
            "accuracy": latest_location.accuracy if latest_location else 0,
            "accuracy_level": latest_location.accuracy_level if latest_location else LocationAccuracy.HIGH,
            "timestamp": latest_location.updated_at if latest_location else datetime.now(),
            "battery_level": latest_location.battery_level if latest_location else 100,
            "connection_status": latest_location.connection_status if latest_location else ConnectionStatus.ONLINE,
            # "speed": latest_location.speed,   
            # "heading": latest_location.heading,
            # "altitude": latest_location.altitude,
        },
        "notes": attendance.notes
    }   
    return attendance

@router.get("/{staff_id}/attendance/history")
async def get_attendance_history(
    staff_id: UUID,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db: Session = Depends(get_db),
    is_field_staff: bool = Depends(require_field_staff),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Get staff attendance history."""
    if current_staff.id != staff_id and current_staff.role != "project_manager":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view other staff attendance"
        )

    history = await StaffService.get_attendance_history(db, staff_id, start_date, end_date)
    return history


@router.get("/{staff_id}/stats")
def get_staff_statistics(
    staff_id: UUID,
    db: Session = Depends(get_db),
    is_project_manager: bool = Depends(require_project_manager),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Get comprehensive staff statistics."""
    stats = StaffService.get_staff_stats(db, staff_id)
    if not stats:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Staff member not found"
        )
    return stats


@router.post("/bulk-assign")
async def bulk_assign_staff(
    project_id: UUID,
    staff_ids: List[UUID],
    db: Session = Depends(get_db),
    is_project_manager: bool = Depends(require_project_manager),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Assign multiple staff members to a project."""
    results = await StaffService.bulk_assign_staff(db, project_id, staff_ids)
    return results
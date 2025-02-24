from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from uuid import UUID

from app.core.deps import get_db, get_pagination_params
from app.middleware.auth import get_current_active_user, check_roles
from app.models.user import User
from app.schemas.staff import (
    LocationPoint, StaffCreate, StaffUpdate, StaffResponse,
    StaffLocation, StaffFilters, AttendanceRecord
)
from app.services.staff import StaffService

router = APIRouter()


@router.post("/", response_model=StaffResponse, status_code=status.HTTP_201_CREATED)
async def create_staff_member(
    staff_data: StaffCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(check_roles(["admin", "project_manager"]))
):
    """Create a new staff member."""
    try:
        staff = await StaffService.create_staff(db, staff_data)
        return staff
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/", response_model=List[StaffResponse])
async def get_staff_list(
    search: Optional[str] = None,
    status: Optional[str] = None,
    department: Optional[str] = None,
    project_id: Optional[UUID] = None,
    location_radius: Optional[float] = None,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    pagination: tuple[int, int] = Depends(get_pagination_params),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get all staff members with optional filtering."""
    skip, limit = pagination

    # Build location filter if coordinates provided
    location_center = None
    if latitude is not None and longitude is not None:
        location_center = LocationPoint(
            latitude=latitude,
            longitude=longitude,
            accuracy=0,
            accuracy_level="HIGH",
            timestamp=datetime.now()
        )

    filters = StaffFilters(
        search=search,
        status=status,
        department=department,
        project_id=project_id,
        location_radius=location_radius,
        location_center=location_center
    )

    staff_members, total = await StaffService.get_staff_list(db, filters, skip, limit)
    return {
        "items": staff_members,
        "total": total,
        "page": skip // limit + 1,
        "page_size": limit
    }


@router.get("/{staff_id}", response_model=StaffResponse)
async def get_staff_member(
    staff_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get a specific staff member by ID."""
    staff = await StaffService.get_staff(db, staff_id)
    if not staff:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Staff member not found"
        )
    return staff


@router.put("/{staff_id}", response_model=StaffResponse)
async def update_staff_member(
    staff_id: UUID,
    staff_data: StaffUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(check_roles(["admin", "project_manager"]))
):
    """Update a staff member."""
    staff = await StaffService.update_staff(db, staff_id, staff_data)
    if not staff:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Staff member not found"
        )
    return staff


@router.post("/{staff_id}/location", response_model=StaffResponse)
async def update_staff_location(
    staff_id: UUID,
    location_data: StaffLocation,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Update a staff member's location."""
    if current_user.id != staff_id and current_user.role not in ["admin", "project_manager"]:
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
    return staff


@router.post("/{staff_id}/attendance", response_model=AttendanceRecord)
async def record_staff_attendance(
    staff_id: UUID,
    attendance_data: AttendanceRecord,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Record staff attendance."""
    if current_user.id != staff_id and current_user.role not in ["admin", "project_manager"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to record other staff attendance"
        )

    attendance = await StaffService.record_attendance(db, attendance_data)
    return attendance


@router.get("/{staff_id}/attendance/history")
async def get_attendance_history(
    staff_id: UUID,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get staff attendance history."""
    if current_user.id != staff_id and current_user.role not in ["admin", "project_manager"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view other staff attendance"
        )

    history = await StaffService.get_attendance_history(db, staff_id, start_date, end_date)
    return history


@router.get("/{staff_id}/stats")
async def get_staff_statistics(
    staff_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get comprehensive staff statistics."""
    stats = await StaffService.get_staff_stats(db, staff_id)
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
    current_user: User = Depends(check_roles(["admin", "project_manager"]))
):
    """Assign multiple staff members to a project."""
    results = await StaffService.bulk_assign_staff(db, project_id, staff_ids)  # potential bug
    return results


@router.get("/nearby")
async def get_nearby_staff(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
    radius: float = Query(..., gt=0),  # in meters
    project_id: Optional[UUID] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(check_roles(["admin", "project_manager"]))
):
    """Get staff members within a specific radius of a location."""
    nearby_staff = await StaffService.get_nearby_staff(
        db,
        latitude,
        longitude,
        radius,
        project_id
    )  # potetial bug
    return nearby_staff

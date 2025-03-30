from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from uuid import UUID
from datetime import datetime

from app.core.deps import get_db, get_pagination_params
from app.middleware.auth import get_current_active_staff, require_project_manager, require_field_staff
from app.models.staff import Staff
from app.models.location import Geofence
from app.schemas.location import (
    GeofenceCreate, GeofenceUpdate, LocationUpdate,
    GeofenceResponse, GeofenceFilters
)
from app.services.location import LocationService

router = APIRouter()

# Location Updates


@router.post("/staff/{staff_id}/location")
async def update_staff_location(
    staff_id: UUID,
    location: LocationUpdate,
    db: Session = Depends(get_db),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Update staff member location and check geofence violations."""
    if current_staff.id != staff_id and current_staff.role not in ["admin", "project_manager"]:
        raise HTTPException(status_code=403, detail="Not authorized")

    try:
        staff, alerts = await LocationService.update_staff_location(db, staff_id, location)
        return {
            "staff": staff,
            "alerts": alerts,
            "updated_at": datetime.now()
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

# Geofence Management


@router.post("/geofences", response_model=GeofenceResponse)
def create_geofence(
    geofence: GeofenceCreate,
    db: Session = Depends(get_db),
    is_project_manager: bool = Depends(require_project_manager),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Create a new geofence area."""
    try:
        geofence: Geofence = LocationService.create_geofence(db, geofence)
        # Transform the database model to match the expected response schema
        response_geofence = {
            "id": geofence.id,
            "name": geofence.name,
            "description": geofence.description,
            "type": geofence.type,
            "project_id": geofence.project_id,
            "coordinates": {
                "latitude": geofence.latitude,
                "longitude": geofence.longitude
            },
            "radius": geofence.radius,
            "is_active": geofence.is_active,
            "alert_type": geofence.alert_type,
            "created_at": geofence.created_at,
            "updated_at": geofence.updated_at,
            "current_occupants": getattr(geofence, 'current_occupants', 0)
        }
        
        return response_geofence
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/geofences", response_model=List[GeofenceResponse])
def list_geofences(
    project_id: Optional[UUID] = None,
    type: Optional[str] = None,
    active_only: bool = True,
    pagination: tuple[int, int] = Depends(get_pagination_params),
    db: Session = Depends(get_db),
    # is_project_manager: bool = Depends(require_project_manager),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """List all geofences with optional filtering.scope to project_id if project_manager"""
    skip, limit = pagination
    filters = GeofenceFilters(project_id=project_id,
                              type=type, active_only=active_only)
    geofences = LocationService.get_geofences(db, current_staff, filters, skip, limit)
    
    # Transform the database model to match the expected response schema
    response_geofences = []
    for geofence in geofences:
        response_geofences.append({
            "id": geofence.id,
            "name": geofence.name,
            "description": geofence.description,
            "type": geofence.type,
            "project_id": geofence.project_id,
            "coordinates": {
                "latitude": geofence.latitude,
                "longitude": geofence.longitude
            },
            "radius": geofence.radius,
            "is_active": geofence.is_active,
            "alert_type": geofence.alert_type,
            "created_at": geofence.created_at,
            "updated_at": geofence.updated_at,
            "current_occupants": getattr(geofence, 'current_occupants', 0)
        })
    
    return response_geofences

# get geofences starting from logged in staff
@router.get("/geofences/staff", response_model=List[GeofenceResponse])
def get_geofences_by_staff(
    db: Session = Depends(get_db),
    is_field_staff: bool = Depends(require_field_staff),
    current_staff: Staff = Depends(get_current_active_staff)
):  
    geofences = LocationService.get_geofences_by_staff_id(db, current_staff)

    response_geofences = [] 
    for geofence in geofences:
        response_geofences.append({
            "id": geofence.id,
            "name": geofence.name,
            "description": geofence.description,
            "type": geofence.type,
            "project_id": geofence.project_id,
            "coordinates": {
                "latitude": geofence.latitude,
                "longitude": geofence.longitude 
            },
            "radius": geofence.radius,
            "is_active": geofence.is_active,
            "alert_type": geofence.alert_type,
            "created_at": geofence.created_at,
            "updated_at": geofence.updated_at,
            "current_occupants": getattr(geofence, 'current_occupants', 0)
        })
    return response_geofences

# @router.get("/geofences/{geofence_id}", response_model=GeofenceResponse)
# async def get_geofence(
#     geofence_id: UUID,
#     db: Session = Depends(get_db),
#     current_user: User = Depends(get_current_active_user)
# ):
#     """Get a specific geofence."""
#     geofence = await LocationService.get_geofence(db, geofence_id)
#     if not geofence:
#         raise HTTPException(status_code=404, detail="Geofence not found")
#     return geofence


@router.put("/geofences/{geofence_id}", response_model=GeofenceResponse)
async def update_geofence(
    geofence_id: UUID,
    geofence: GeofenceUpdate,
    db: Session = Depends(get_db),
    is_project_manager: bool = Depends(require_project_manager),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Update a geofence."""
    updated = await LocationService.update_geofence(db, geofence_id, geofence)
    if not updated:
        raise HTTPException(status_code=404, detail="Geofence not found")
    return updated

# Staff Location Analytics


@router.get("/staff/{staff_id}/route")
async def get_staff_route(
    staff_id: UUID,
    start_time: datetime,
    end_time: datetime,
    db: Session = Depends(get_db),
    is_project_manager: bool = Depends(require_project_manager),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Get staff member's route for a specific time period."""
    route = await LocationService.get_staff_route(db, staff_id, start_time, end_time)
    return route

# Geofence Analytics


@router.get("/geofences/{geofence_id}/analytics")
async def get_geofence_analytics(
    geofence_id: UUID,
    start_time: datetime,
    end_time: datetime,
    db: Session = Depends(get_db),
    is_project_manager: bool = Depends(require_project_manager),
    current_staff: Staff = Depends(get_current_active_staff)
):
    """Get analytics for a specific geofence."""
    analytics = await LocationService.get_geofence_analytics(
        db, geofence_id, start_time, end_time
    )
    return analytics

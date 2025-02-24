from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, WebSocket, status
from sqlalchemy.orm import Session
from uuid import UUID
from datetime import datetime

from app.core.deps import get_db, get_pagination_params
from app.middleware.auth import get_current_active_user, check_roles
from app.models.user import User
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
    current_user: User = Depends(get_current_active_user)
):
    """Update staff member location and check geofence violations."""
    if current_user.id != staff_id and current_user.role not in ["admin", "project_manager"]:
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
async def create_geofence(
    geofence: GeofenceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(check_roles(["admin", "project_manager"]))
):
    """Create a new geofence area."""
    try:
        return await LocationService.create_geofence(db, geofence)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/geofences", response_model=List[GeofenceResponse])
async def list_geofences(
    project_id: Optional[UUID] = None,
    type: Optional[str] = None,
    active_only: bool = True,
    pagination: tuple[int, int] = Depends(get_pagination_params),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """List all geofences with optional filtering."""
    skip, limit = pagination
    filters = GeofenceFilters(project_id=project_id,
                              type=type, active_only=active_only)
    geofences = await LocationService.get_geofences(db, filters, skip, limit)
    return geofences


@router.get("/geofences/{geofence_id}", response_model=GeofenceResponse)
async def get_geofence(
    geofence_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Get a specific geofence."""
    geofence = await LocationService.get_geofence(db, geofence_id)
    if not geofence:
        raise HTTPException(status_code=404, detail="Geofence not found")
    return geofence


@router.put("/geofences/{geofence_id}", response_model=GeofenceResponse)
async def update_geofence(
    geofence_id: UUID,
    geofence: GeofenceUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(check_roles(["admin", "project_manager"]))
):
    """Update a geofence."""
    updated = await LocationService.update_geofence(db, geofence_id, geofence)
    if not updated:
        raise HTTPException(status_code=404, detail="Geofence not found")
    return updated

# Real-time Location Tracking


@router.websocket("/ws/location/{project_id}")
async def location_websocket(
    websocket: WebSocket,
    project_id: UUID,
    db: Session = Depends(get_db)
):
    """WebSocket endpoint for real-time location updates."""
    await websocket.accept()
    try:
        while True:
            # Receive location update
            data = await websocket.receive_json()

            # Process location update
            staff_id = UUID(data["staff_id"])
            location = LocationUpdate(**data["location"])

            # Update location and check geofences
            staff, alerts = await LocationService.update_staff_location(
                db, staff_id, location
            )

            # Send response with any alerts
            await websocket.send_json({
                "staff_id": str(staff_id),
                "updated_at": datetime.now().isoformat(),
                "alerts": [alert.dict() for alert in alerts]
            })
    except Exception as e:
        await websocket.close()

# Staff Location Analytics


@router.get("/staff/{staff_id}/route")
async def get_staff_route(
    staff_id: UUID,
    start_time: datetime,
    end_time: datetime,
    db: Session = Depends(get_db),
    current_user: User = Depends(check_roles(["admin", "project_manager"]))
):
    """Get staff member's route for a specific time period."""
    route = await LocationService.get_staff_route(db, staff_id, start_time, end_time)
    return route


@router.get("/nearby")
async def get_nearby_staff(
    latitude: float,
    longitude: float,
    radius: float,
    project_id: Optional[UUID] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(check_roles(["admin", "project_manager"]))
):
    """Find staff members within a specific radius."""
    staff = await LocationService.get_nearby_staff(
        db, latitude, longitude, radius, project_id
    )
    return staff

# Geofence Analytics


@router.get("/geofences/{geofence_id}/analytics")
async def get_geofence_analytics(
    geofence_id: UUID,
    start_time: datetime,
    end_time: datetime,
    db: Session = Depends(get_db),
    current_user: User = Depends(check_roles(["admin", "project_manager"]))
):
    """Get analytics for a specific geofence."""
    analytics = await LocationService.get_geofence_analytics(
        db, geofence_id, start_time, end_time
    )
    return analytics

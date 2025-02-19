from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.api import deps
from app.services.location import crud_location, crud_geofence
from app.schemas.location import (
    LocationPointCreate,
    LocationPointResponse,
    GeofenceCreate,
    GeofenceUpdate,
    GeofenceResponse
)
from app.models.user import User

router = APIRouter()


@router.post("/points", response_model=LocationPointResponse)
def create_location_point(
    *,
    db: Session = Depends(deps.get_db),
    location_in: LocationPointCreate,
    current_user: User = Depends(deps.get_current_user)
):
    return crud_location.create(db, obj_in=location_in)


@router.get("/points/user/{user_id}", response_model=List[LocationPointResponse])
def read_user_locations(
    user_id: str,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_user)
):
    if current_user.id != user_id and current_user.role not in ["admin", "project_manager"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions",
        )
    return crud_location.get_user_locations(db, user_id=user_id)


@router.post("/geofences", response_model=GeofenceResponse)
def create_geofence(
    *,
    db: Session = Depends(deps.get_db),
    geofence_in: GeofenceCreate,
    current_user: User = Depends(deps.get_current_user)
):
    if current_user.role not in ["admin", "project_manager"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions",
        )
    return crud_geofence.create(db, obj_in=geofence_in)


@router.get("/geofences/project/{project_id}", response_model=List[GeofenceResponse])
def read_project_geofences(
    project_id: str,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_user)
):
    return crud_geofence.get_project_geofences(db, project_id=project_id)

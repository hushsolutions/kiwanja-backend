from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.api import deps
from app.services.location import location_tracking_service
from app.schemas.location import (
    LocationPointCreate,
    LocationPointResponse,
    UserLocationStatus,
    ProjectLocationSummary
)
from app.models.user import User

router = APIRouter()


@router.post("/track", response_model=LocationPointResponse)
async def record_location(
    *,
    db: Session = Depends(deps.get_db),
    location: LocationPointCreate,
    current_user: User = Depends(deps.get_current_active_user)
):
    """
    Record a single location point
    """
    # Verify user is recording their own location or has admin rights
    if location.user_id != current_user.id and current_user.role != "project_manager":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to record location for other users"
        )

    # Verify project exists and user has access
    # if not location_tracking_service.verify_project_access(
    #     db, project_id=location.project_id, user_id=current_user.id
    # ):
    #     raise HTTPException(
    #         status_code=status.HTTP_403_FORBIDDEN,
    #         detail="Not authorized to record location for this project"
    #     )

    return location_tracking_service.record_location(db, location_in=location)


@router.get("/status/{user_id}", response_model=UserLocationStatus)
async def get_user_location_status(
    user_id: str,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    """
    Get user's current location status
    """
    # Verify permissions
    if user_id != str(current_user.id) and current_user.role not in ["admin", "project_manager"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this user's location"
        )

    status = location_tracking_service.get_user_location_status(
        db, user_id=user_id)
    if not status:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Location status not found"
        )
    return status


@router.get("/project/{project_id}/summary", response_model=ProjectLocationSummary)
async def get_project_location_summary(
    project_id: str,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_active_user)
):
    """
    Get real-time location summary for a project
    """
    # Verify project access
    if not location_tracking_service.verify_project_access(
        db, project_id=project_id, user_id=current_user.id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this project's location data"
        )

    summary = location_tracking_service.get_project_location_summary(
        db, project_id=project_id
    )
    if not summary:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    return summary

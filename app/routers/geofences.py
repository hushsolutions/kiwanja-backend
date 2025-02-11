from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from uuid import UUID

from app.db import get_db
from app.services.geofence import GeofenceCRUD
from app.schemas.geofence import (
    GeofenceCreate,
    GeofenceUpdate,
    GeofenceResponse
)

router = APIRouter()


@router.post("/", response_model=GeofenceResponse)
def create_geofence(geofence_in: GeofenceCreate, db: Session = Depends(get_db)):
    return GeofenceCRUD.create(db, data=geofence_in)


@router.get("/project/{project_id}", response_model=List[GeofenceResponse])
def list_project_geofences(project_id: UUID, db: Session = Depends(get_db)):
    return GeofenceCRUD.get_by_project(db, project_id)


@router.get("/{geofence_id}", response_model=GeofenceResponse)
def get_geofence(geofence_id: UUID, db: Session = Depends(get_db)):
    geofence = GeofenceCRUD.get(db, geofence_id)
    if not geofence:
        raise HTTPException(status_code=404, detail="Geofence not found")
    return geofence


@router.put("/{geofence_id}", response_model=GeofenceResponse)
def update_geofence(
    geofence_id: UUID,
    geofence_in: GeofenceUpdate,
    db: Session = Depends(get_db)
):
    geofence = GeofenceCRUD.get(db, geofence_id)
    if not geofence:
        raise HTTPException(status_code=404, detail="Geofence not found")
    return GeofenceCRUD.update(db, db_obj=geofence, data=geofence_in)


@router.delete("/{geofence_id}")
def delete_geofence(geofence_id: UUID, db: Session = Depends(get_db)):
    if not GeofenceCRUD.delete(db, geofence_id=geofence_id):
        raise HTTPException(status_code=404, detail="Geofence not found")
    return {"status": "success"}

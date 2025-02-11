from sqlalchemy.orm import Session
from sqlalchemy import select
from typing import List, Optional
from uuid import UUID
from app.models.project import Geofence
from app.schemas.geofence import GeofenceCreate, GeofenceUpdate


class GeofenceCRUD:
    @staticmethod
    def create(db: Session, *, data: GeofenceCreate) -> Geofence:
        db_geofence = Geofence(**data.model_dump())
        db.add(db_geofence)
        db.commit()
        db.refresh(db_geofence)
        return db_geofence

    @staticmethod
    def get(db: Session, geofence_id: UUID) -> Optional[Geofence]:
        return db.get(Geofence, geofence_id)

    @staticmethod
    def get_by_project(db: Session, project_id: UUID) -> List[Geofence]:
        return db.scalars(
            select(Geofence).where(Geofence.project_id == project_id)
        ).all()

    @staticmethod
    def update(
        db: Session,
        *,
        db_obj: Geofence,
        data: GeofenceUpdate
    ) -> Geofence:
        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_obj, field, value)
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    @staticmethod
    def delete(db: Session, *, geofence_id: UUID) -> bool:
        geofence = db.get(Geofence, geofence_id)
        if not geofence:
            return False
        db.delete(geofence)
        db.commit()
        return True

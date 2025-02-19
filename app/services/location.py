from typing import List, Optional, Any
from datetime import datetime
from sqlalchemy.orm import Session
from app.models.location import LocationPoint, Geofence
from app.schemas.location import (
    LocationPointCreate,
    GeofenceCreate,
    GeofenceUpdate
)
from .base import CRUDBase


class CRUDLocationPoint(CRUDBase[LocationPoint, LocationPointCreate, LocationPointCreate]):
    def get_user_locations(
        self,
        db: Session,
        *,
        user_id: Any,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> List[LocationPoint]:
        query = db.query(self.model).filter(LocationPoint.user_id == user_id)
        if start_date:
            query = query.filter(LocationPoint.created_at >= start_date)
        if end_date:
            query = query.filter(LocationPoint.created_at <= end_date)
        return query.order_by(LocationPoint.created_at.desc()).all()


class CRUDGeofence(CRUDBase[Geofence, GeofenceCreate, GeofenceUpdate]):
    def get_project_geofences(
        self, db: Session, *, project_id: Any
    ) -> List[Geofence]:
        return db.query(self.model).filter(
            Geofence.project_id == project_id
        ).all()


crud_location = CRUDLocationPoint(LocationPoint)
crud_geofence = CRUDGeofence(Geofence)

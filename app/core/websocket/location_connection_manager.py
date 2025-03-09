from typing import Dict, Set, Optional, List
from fastapi import WebSocket
from uuid import UUID
from datetime import datetime
from app.models.staff import Staff
from app.models.location import LocationPoint
from sqlalchemy.orm import Session
from sqlalchemy import func
from geoalchemy2.functions import ST_DWithin, ST_Distance
from app.schemas.location import LocationUpdate, GeofenceAlert
from app.models.project import Project
class LocationConnectionManager:
    def __init__(self):
        # Project-specific connections: {project_id: set(websocket)}
        self.project_connections: Dict[UUID, Set[WebSocket]] = {}
        # Staff-specific connections: {staff_id: set(websocket)}
        self.staff_connections: Dict[UUID, Set[WebSocket]] = {}
        # General map viewers: {viewer_id: (websocket, filter_params)}
        self.map_viewers: Dict[str, Dict[str, any]] = {}

    async def connect_project(self, websocket: WebSocket, project_id: UUID):
        """Connect a client to receive updates for a specific project"""
        await websocket.accept()
        if project_id not in self.project_connections:
            self.project_connections[project_id] = set()
        self.project_connections[project_id].add(websocket)

    async def connect_staff(self, websocket: WebSocket, staff_id: UUID):
        """Connect to receive updates for a specific staff member"""
        await websocket.accept()
        if staff_id not in self.staff_connections:
            self.staff_connections[staff_id] = set()
        self.staff_connections[staff_id].add(websocket)
    
    async def connect_map_viewer(self, websocket: WebSocket, viewer_id: str, filters: dict = None):
        """Connect a map viewer with optional filters"""
        await websocket.accept()
        self.map_viewers[viewer_id] = {
            "websocket": websocket,
            "filters": filters or {},
            "connected_at": datetime.now()
        }
    
    def disconnect_project(self, websocket: WebSocket, project_id: UUID):
        """Disconnect from project updates"""
        if project_id in self.project_connections:
            if websocket in self.project_connections[project_id]:
                self.project_connections[project_id].remove(websocket)
            if not self.project_connections[project_id]:
                del self.project_connections[project_id]
    
    def disconnect_staff(self, websocket: WebSocket, staff_id: UUID):
        """Disconnect from staff updates"""
        if staff_id in self.staff_connections:
            if websocket in self.staff_connections[staff_id]:
                self.staff_connections[staff_id].remove(websocket)
            if not self.staff_connections[staff_id]:
                del self.staff_connections[staff_id]
    
    def disconnect_map_viewer(self, viewer_id: str):
        """Disconnect a map viewer"""
        if viewer_id in self.map_viewers:
            del self.map_viewers[viewer_id]
    
    async def broadcast_location_update(self, staff_id: UUID, location_data: LocationUpdate, alerts: List[GeofenceAlert] = None):
        """Broadcast a location update to all relevant connections"""
        # Prepare the message
        message = {
            "type": "location_update",
            "staff_id": str(staff_id),
            "location": {
                "latitude": location_data.coordinates.latitude,
                "longitude": location_data.coordinates.longitude,
                "timestamp": datetime.now().isoformat(),
                "accuracy": location_data.metadata.accuracy,
                "accuracy_level": location_data.metadata.accuracy_level,
                "battery_level": location_data.metadata.battery_level,
                "is_moving": location_data.metadata.is_moving,
            },
            "project_id": str(location_data.project_id) if location_data.project_id else None,
            "alerts": [alert.dict() for alert in (alerts or [])],
        }
        
        # Send to staff-specific connections
        if staff_id in self.staff_connections:
            disconnected_websockets = set()
            for connection in self.staff_connections[staff_id].copy():
                try:
                    await connection.send_json(message)
                except Exception:
                    disconnected_websockets.add(connection)
            
            # Clean up disconnected websockets
            for websocket in disconnected_websockets:
                self.disconnect_staff(websocket, staff_id)
        
        # Send to project-specific connections
        if location_data.project_id and location_data.project_id in self.project_connections:
            disconnected_websockets = set()
            for connection in self.project_connections[location_data.project_id].copy():
                try:
                    await connection.send_json(message)
                except Exception:
                    disconnected_websockets.add(connection)
            
            # Clean up disconnected websockets
            for websocket in disconnected_websockets:
                self.disconnect_project(websocket, location_data.project_id)
        
        # Send to map viewers based on filters
        for viewer_id, viewer_data in list(self.map_viewers.items()):
            websocket = viewer_data["websocket"]
            filters = viewer_data["filters"]
            
            # Apply filters
            should_send = True
            
            # Filter by project if specified
            if filters.get("project_id") and str(location_data.project_id) != str(filters["project_id"]):
                should_send = False
            
            # Filter by radius if specified
            if should_send and filters.get("radius") and filters.get("center"):
                center = filters["center"]
                radius = filters["radius"]
                
                # Calculate distance (simplified - in a real app use a proper geospatial formula)
                dx = center["latitude"] - location_data.coordinates.latitude
                dy = center["longitude"] - location_data.coordinates.longitude
                distance = (dx**2 + dy**2)**0.5 * 111000  # Rough conversion to meters
                
                if distance > radius:
                    should_send = False
            
            if should_send:
                try:
                    await websocket.send_json(message)
                except Exception:
                    self.disconnect_map_viewer(viewer_id)
    
    async def broadcast_geofence_alert(self, alert: GeofenceAlert):
        """Broadcast a geofence alert to all relevant connections"""
        message = {
            "type": "geofence_alert",
            "alert": alert.dict(),
            "timestamp": datetime.now().isoformat()
        }
        
        # Send to staff-specific connections
        if alert.staff_id in self.staff_connections:
            disconnected_websockets = set()
            for connection in self.staff_connections[alert.staff_id].copy():
                try:
                    await connection.send_json(message)
                except Exception:
                    disconnected_websockets.add(connection)
            
            # Clean up disconnected websockets
            for websocket in disconnected_websockets:
                self.disconnect_staff(websocket, alert.staff_id)
        
        # Send to all map viewers
        disconnected_viewers = []
        for viewer_id, viewer_data in list(self.map_viewers.items()):
            try:
                await viewer_data["websocket"].send_json(message)
            except Exception:
                disconnected_viewers.append(viewer_id)
        
        # Clean up disconnected viewers
        for viewer_id in disconnected_viewers:
            self.disconnect_map_viewer(viewer_id)
    
    async def broadcast_initial_locations(self, viewer_id: str, locations: List[dict]):
        """Send initial locations to a newly connected map viewer"""
        if viewer_id in self.map_viewers:
            try:
                await self.map_viewers[viewer_id]["websocket"].send_json({
                    "type": "initial_locations",
                    "locations": locations
                })
            except Exception:
                self.disconnect_map_viewer(viewer_id)
    
    def get_initial_staff_locations(self, db: Session, filters: dict = None) -> List[dict]:
        """Get initial staff locations based on filters"""
        query = db.query(Staff).filter(Staff.current_location.isnot(None))
        
        # Apply filters
        if filters:
            if filters.get("project_id"):
                # Filter by project_id through the many-to-many relationship
                query = query.filter(
                    Staff.projects.any(Project.id == filters["project_id"])
                )
            
            if filters.get("status"):
                query = query.filter(Staff.status == filters["status"])
            
            if filters.get("radius") and filters.get("center"):
                center = filters["center"]
                point = f'POINT({center["longitude"]} {center["latitude"]})'
                radius = filters["radius"]
                
                query = query.filter(
                    ST_DWithin(
                        Staff.current_location,
                        func.ST_GeographyFromText(point),
                        radius
                    )
                )
        
        # Get results
        staff_members = query.all()
        
        # Format for frontend
        locations = []
        for staff in staff_members:
            # Get latest location point for more details
            latest_point = db.query(LocationPoint).filter(
                LocationPoint.staff_id == staff.id
            ).order_by(LocationPoint.created_at.desc()).first()
            
            if latest_point:
                # Get the first project if any
                project_id = None
                if staff.projects and len(staff.projects) > 0:
                    project_id = str(staff.projects[0].id)
                    
                locations.append({
                    "staff_id": str(staff.id),
                    "user_id": str(staff.profile_id),
                    "name": staff.profile.full_name if staff.profile else "Unknown",
                    "location": {
                        "latitude": latest_point.latitude,
                        "longitude": latest_point.longitude,
                        "accuracy": latest_point.accuracy,
                        "accuracy_level": latest_point.accuracy_level,
                        "battery_level": latest_point.battery_level,
                        "is_moving": latest_point.is_moving
                    },
                    "status": staff.status,
                    "project_id": project_id,
                    "updated_at": latest_point.updated_at.isoformat() if latest_point.updated_at else None
                })
        
        return locations


# Create singleton instance
location_manager = LocationConnectionManager()
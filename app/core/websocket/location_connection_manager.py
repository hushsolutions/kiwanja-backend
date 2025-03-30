from typing import Dict, Set, Optional, List
from fastapi import WebSocket
from uuid import UUID
from datetime import datetime
from app.models.staff import Staff
from app.models.location import LocationPoint, Geofence
from app.models.task import Task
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
        # Track staff online status: {staff_id: bool}
        self.staff_online_status: Dict[UUID, bool] = {}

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
        
        # Mark staff as online
        self.staff_online_status[staff_id] = True
    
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
                # Mark staff as offline when all their connections are gone
                self.staff_online_status[staff_id] = False
    
    def disconnect_map_viewer(self, viewer_id: str):
        """Disconnect a map viewer"""
        if viewer_id in self.map_viewers:
            del self.map_viewers[viewer_id]
    
    async def broadcast_location_update(self, staff_id: UUID, location_data: LocationUpdate, alerts: List[GeofenceAlert] = None, db: Session = None):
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
        
        print(f"SENDING MESSAGE TO STAFF: {message} AND STAFF ID: {staff_id}")
        print(f"STAFF CONNECTIONS: {self.staff_connections}")
        # Send to staff-specific connections
        if staff_id in self.staff_connections:
            print(f"SENDING MESSAGE TO the same staff?")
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
        print(f"PROJECT CONNECTIONS: {self.project_connections}")
        if location_data.project_id and location_data.project_id in self.project_connections:
            print(f"SENDING MESSAGE TO PROJECT: {message}")
            disconnected_websockets = set()
            for connection in self.project_connections[location_data.project_id].copy():
                try:
                    await connection.send_json(message)
                    print(f"SENT MESSAGE TO PROJECT: {message}")
                except Exception:
                    disconnected_websockets.add(connection)
            
            # Clean up disconnected websockets
            for websocket in disconnected_websockets:
                self.disconnect_project(websocket, location_data.project_id)
        
        # Send to map viewers based on filters
        print(f"MAP VIEWERS: {self.map_viewers}")
        for viewer_id, viewer_data in list(self.map_viewers.items()):
            print(f"SENDING MESSAGE TO VIEWER: {viewer_id}")
            websocket = viewer_data["websocket"]
            filters = viewer_data["filters"]
            
            # Apply filters
            should_send = True
            
            # Role-based access control
            current_staff_id = filters.get("current_staff_id")
            role = filters.get("role")
            
            if current_staff_id and role:
                if role == "project_manager":
                    # Only send updates to project managers for staff in their projects
                    staff_in_viewers_projects = False
                    
                    # Get the staff object for the viewer
                    current_staff = db.query(Staff).filter(Staff.id == current_staff_id).first()
                    if current_staff:
                        # Get IDs of all projects managed by this project manager
                        managed_project_ids = [str(p.id) for p in current_staff.managed_projects]
                        
                        # If staff being tracked belongs to one of these projects
                        if location_data.project_id and str(location_data.project_id) in managed_project_ids:
                            staff_in_viewers_projects = True
                        else:
                            # Also check if the staff is directly assigned to a project this manager manages
                            staff_to_track = db.query(Staff).filter(Staff.id == staff_id).first()
                            if staff_to_track:
                                for project in staff_to_track.projects:
                                    if str(project.id) in managed_project_ids:
                                        staff_in_viewers_projects = True
                                        break
                    
                    if not staff_in_viewers_projects:
                        should_send = False
                        
            # Filter by project if specified
            if filters.get("project_id") and str(location_data.project_id) != str(filters["project_id"]):
                should_send = False
            
            if should_send:
                try:
                    await websocket.send_json(message)
                except Exception:
                    self.disconnect_map_viewer(viewer_id)
    
    async def broadcast_geofence_alert(self, alert: GeofenceAlert, db: Session = None):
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
            websocket = viewer_data["websocket"]
            filters = viewer_data["filters"]
            
            # Check role-based permissions
            should_send = True
            
            if db:  # Only apply filtering if db session provided
                current_staff_id = filters.get("current_staff_id")
                role = filters.get("role")
                
                if current_staff_id and role and role == "project_manager":
                    # Only send alerts to project managers for staff in their projects
                    current_staff = db.query(Staff).filter(Staff.id == current_staff_id).first()
                    
                    if current_staff:
                        # Get IDs of all projects managed by this project manager
                        managed_project_ids = [str(p.id) for p in current_staff.managed_projects]
                        
                        # Check if the geofence belongs to a project managed by this project manager
                        geofence = db.query(Geofence).filter(Geofence.id == alert.geofence_id).first()
                        
                        if geofence and str(geofence.project_id) not in managed_project_ids:
                            should_send = False
            
            if should_send:
                try:
                    await websocket.send_json(message)
                except Exception:
                    disconnected_viewers.append(viewer_id)
        
        # Clean up disconnected viewers
        for viewer_id in disconnected_viewers:
            self.disconnect_map_viewer(viewer_id)
            
    async def broadcast_staff_status(self, staff_id: UUID, status: str, db: Session = None):
        """Broadcast a staff status update to relevant connections"""
        # Update the tracked status
        if status == "online":
            self.staff_online_status[staff_id] = True
        elif status == "offline":
            self.staff_online_status[staff_id] = False
            
        # Create the message
        message = {
            "type": "staff_status_update",
            "staff_id": str(staff_id),
            "status": status,
            "timestamp": datetime.now().isoformat()
        }
        
        # Send to project-specific connections
        if db:
            staff = db.query(Staff).filter(Staff.id == staff_id).first()
            if staff and staff.projects:
                disconnected_websockets = set()
                
                # For each project this staff is assigned to
                for project in staff.projects:
                    project_id = project.id
                    if project_id in self.project_connections:
                        for connection in self.project_connections[project_id].copy():
                            try:
                                await connection.send_json(message)
                            except Exception:
                                disconnected_websockets.add((connection, project_id))
                
                # Clean up disconnected websockets
                for websocket, project_id in disconnected_websockets:
                    self.disconnect_project(websocket, project_id)
        
        # Send to map viewers based on the same filtering as location updates
        disconnected_viewers = []
        for viewer_id, viewer_data in list(self.map_viewers.items()):
            websocket = viewer_data["websocket"]
            filters = viewer_data["filters"]
            
            # Apply filters
            should_send = True
            
            # Role-based access control
            if db:
                current_staff_id = filters.get("current_staff_id")
                role = filters.get("role")
                
                if current_staff_id and role:
                    if role == "project_manager":
                        # Only send updates to project managers for staff in their projects
                        staff_in_viewers_projects = False
                        
                        # Get the staff object for the viewer
                        current_staff = db.query(Staff).filter(Staff.id == current_staff_id).first()
                        if current_staff:
                            # Get IDs of all projects managed by this project manager
                            managed_project_ids = [str(p.id) for p in current_staff.managed_projects]
                            
                            # Get the staff being tracked
                            staff_to_track = db.query(Staff).filter(Staff.id == staff_id).first()
                            if staff_to_track:
                                for project in staff_to_track.projects:
                                    if str(project.id) in managed_project_ids:
                                        staff_in_viewers_projects = True
                                        break
                                        
                                # Also check if assigned to tasks in projects managed by this manager
                                if not staff_in_viewers_projects:
                                    for task in staff_to_track.tasks:
                                        if str(task.project_id) in managed_project_ids:
                                            staff_in_viewers_projects = True
                                            break
                        
                        if not staff_in_viewers_projects:
                            should_send = False
            
            # Filter by project if specified in filters
            if filters.get("project_id") and db:
                staff_to_track = db.query(Staff).filter(Staff.id == staff_id).first()
                if staff_to_track:
                    staff_in_project = False
                    for project in staff_to_track.projects:
                        if str(project.id) == str(filters["project_id"]):
                            staff_in_project = True
                            break
                    
                    if not staff_in_project:
                        should_send = False
            
            if should_send:
                try:
                    await websocket.send_json(message)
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
            # First apply role-based project access control
            current_staff_id = filters.get("current_staff_id")
            role = filters.get("role")
            
            if current_staff_id and role:
                if role == "project_manager":
                    # Filter to only show staff from projects managed by this project manager
                    # Either directly managed or from many-to-many relationship
                    from sqlalchemy import or_
                    
                    # Get the staff object for the current user
                    current_staff = db.query(Staff).filter(Staff.id == current_staff_id).first()
                    
                    if current_staff:
                        # Get IDs of all projects managed by this project manager
                        managed_project_ids = [p.id for p in current_staff.managed_projects]
                        
                        if managed_project_ids:
                            # Only show staff who belong to projects managed by this project manager
                            query = query.filter(
                                or_(
                                    # Staff assigned to these projects through many-to-many
                                    Staff.projects.any(Project.id.in_(managed_project_ids)),
                                    # Or staff who are directly assigned to a task in these projects
                                    Staff.tasks.any(Task.project_id.in_(managed_project_ids))
                                )
                            )
                        else:
                            # If the project manager doesn't manage any projects, show no staff
                            return []
                            
                # Admin sees all staff, so no additional filtering needed
            
            # Now apply regular filters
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
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query
from sqlalchemy.orm import Session
from uuid import UUID
import json
import uuid
from typing import Optional
from typing import Optional, Dict, Set
from app.middleware.auth import get_current_active_staff_ws
from app.models.staff import Staff
from app.core.deps import get_db
from app.core.websocket.location_connection_manager import location_manager
from app.services.location import LocationService
from app.schemas.location import LocationUpdate
from datetime import datetime

router = APIRouter()

# Store connections for different user types
viewer_connections: Dict[str, Dict] = {}  # Project managers viewing map
staff_connections: Dict[str, Dict] = {}   # Field staff sending updates

@router.websocket("/ws/map/viewer")
async def map_viewer_websocket(
    websocket: WebSocket,
    db: Session = Depends(get_db),
    # current_staff: Staff = Depends(get_current_active_staff_ws),
    project_id: Optional[str] = None,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    radius: Optional[float] = None,
    status: Optional[str] = None
):
    """
    WebSocket endpoint for real-time location tracking.
    Supports both:
    - Project managers viewing staff locations
    - Field staff sending their location updates
    """
    # Generate a unique connection ID
    connection_id = str(uuid.uuid4())
    
    # Accept the connection
    await websocket.accept()
    
    # Get current staff if authenticated
    current_staff = None
    try:
        current_staff: Staff = await get_current_active_staff_ws(websocket, db)
    except Exception as e:
        print(f"Authentication error: {str(e)}")
        # We'll still allow the connection, but with limited capabilities
    
    # Determine user type based on role
    is_field_staff = current_staff and current_staff.role == "field_staff"
    is_project_manager = current_staff and current_staff.role in ["admin", "project_manager"]
    
    # Prepare filters for project managers
    filters = {}
    if project_id:
        filters["project_id"] = project_id
    
    if latitude is not None and longitude is not None and radius is not None:
        filters["center"] = {"latitude": latitude, "longitude": longitude}
        filters["radius"] = radius
    
    if status:
        filters["status"] = status
        
    try:
        if is_field_staff:
            # Store field staff connection
            staff_connections[connection_id] = {
                "websocket": websocket,
                "staff_id": current_staff.id,
                "connected_at": datetime.now()
            }
            
            print(f"Field staff connected: {current_staff.id}")
            
            # Process location updates from field staff
            while True:
                data = await websocket.receive_text()
                try:
                    message = json.loads(data)
                    print(f"Received message from field staff: {message}")
                    
                    # Handle location update from field staff
                    if message.get("type") == "location_update":
                        location_data = message.get("location", {})
                        
                        # Create LocationUpdate object
                        location_update = LocationUpdate(
                            staff_id=current_staff.id,
                            coordinates={
                                "latitude": location_data.get("latitude"),
                                "longitude": location_data.get("longitude")
                            },
                            metadata={
                                "accuracy": location_data.get("accuracy", 0),
                                "accuracy_level": location_data.get("accuracy_level", "LOW"),
                                "battery_level": location_data.get("battery_level"),
                                "connection_status": location_data.get("connection_status", "ONLINE"),
                                "speed": location_data.get("speed"),
                                "heading": location_data.get("heading"),
                                "altitude": location_data.get("altitude"),
                                "is_moving": location_data.get("is_moving", False)
                            },
                            timestamp=datetime.now(),
                            project_id=message.get("project_id")
                        )
                        
                        # Update the staff location in the database
                        staff, alerts = await LocationService.update_staff_location(
                            db, current_staff, location_update
                        )

                        print(f"Alerts (field staff location updated): {alerts}")
                        
                        # Broadcast to all project managers who are viewing the map
                        for viewer_id, viewer_data in list(viewer_connections.items()):
                            viewer_websocket: WebSocket = viewer_data["websocket"]
                            viewer_filters = viewer_data.get("filters", {})
                            
                            # Check if this update should be sent to this viewer based on filters
                            should_send = True
                            
                            # Filter by project if specified
                            if viewer_filters.get("project_id") and str(location_update.project_id) != str(viewer_filters["project_id"]):
                                should_send = False
                            
                            # Filter by radius if specified
                            if should_send and viewer_filters.get("radius") and viewer_filters.get("center"):
                                center = viewer_filters["center"]
                                radius = viewer_filters["radius"]
                                
                                # Calculate distance
                                dx = center["latitude"] - location_update.coordinates.latitude
                                dy = center["longitude"] - location_update.coordinates.longitude
                                distance = (dx**2 + dy**2)**0.5 * 111000  # Rough conversion to meters
                                
                                if distance > radius:
                                    should_send = False
                            
                            if should_send:
                                try:
                                    # Format message for viewers
                                    broadcast_message = {
                                        "type": "location_update",
                                        "staff_id": str(staff.id),
                                        "location": {
                                            "latitude": location_update.coordinates.latitude,
                                            "longitude": location_update.coordinates.longitude,
                                            "accuracy": location_update.metadata.accuracy,
                                            "accuracy_level": location_update.metadata.accuracy_level,
                                            "battery_level": location_update.metadata.battery_level,
                                            "is_moving": location_update.metadata.is_moving,
                                            "timestamp": datetime.now().isoformat(),
                                        },
                                        "project_id": str(location_update.project_id) if location_update.project_id else None,
                                        "alerts": [alert.dict() for alert in (alerts or [])],
                                    }
                                    
                                    await viewer_websocket.send_json(broadcast_message)
                                except Exception as e:
                                    print(f"Error broadcasting to viewer {viewer_id}: {str(e)}")
                                    del viewer_connections[viewer_id]
                        
                        # Acknowledge update to field staff
                        await websocket.send_json({
                            "type": "location_update_ack",
                            "timestamp": datetime.now().isoformat(),
                            "success": True
                        })
                        
                except json.JSONDecodeError:
                    print("Invalid JSON received")
                except Exception as e:
                    print(f"Error processing field staff message: {str(e)}")
        
        else:
            # This is a project manager or other viewer
            viewer_connections[connection_id] = {
                "websocket": websocket,
                "filters": filters,
                "connected_at": datetime.now(),
                "staff_id": current_staff.id if current_staff else None
            }
            
            print(f"Map viewer connected: {connection_id}")
            
            # Get initial staff locations
            initial_locations = await LocationService.get_initial_staff_locations(db, filters)
            
            # Send initial locations to viewer
            await websocket.send_json({
                "type": "initial_locations",
                "locations": initial_locations,
                "timestamp": datetime.now().isoformat()
            })
            
            # Listen for filter updates from viewer
            while True:
                data = await websocket.receive_text()
                try:
                    message = json.loads(data)
                    
                    # Update filters
                    if message.get("type") == "update_filters":
                        new_filters = message.get("filters", {})
                        if connection_id in viewer_connections:
                            viewer_connections[connection_id]["filters"] = new_filters
                            
                            # Send new initial locations based on updated filters
                            new_locations = await LocationService.get_initial_staff_locations(db, new_filters)
                            await websocket.send_json({
                                "type": "initial_locations",
                                "locations": new_locations,
                                "timestamp": datetime.now().isoformat()
                            })
                except json.JSONDecodeError:
                    print("Invalid JSON received")
                except Exception as e:
                    print(f"Error processing viewer message: {str(e)}")
    
    except WebSocketDisconnect:
        print(f"WebSocket disconnected: {connection_id}")
        # Clean up the connection
        if connection_id in staff_connections:
            del staff_connections[connection_id]
        if connection_id in viewer_connections:
            del viewer_connections[connection_id]
    except Exception as e:
        print(f"Error in WebSocket handler: {str(e)}")
        # Clean up the connection
        if connection_id in staff_connections:
            del staff_connections[connection_id]
        if connection_id in viewer_connections:
            del viewer_connections[connection_id]


@router.websocket("/ws/location/staff/{staff_id}")
async def staff_location_websocket(
    websocket: WebSocket,
    staff_id: UUID,
    db: Session = Depends(get_db)
):
    """WebSocket endpoint for tracking a specific staff member's location"""
    await location_manager.connect_staff(websocket, staff_id)
    
    try:
        while True:
            data = await websocket.receive_json()
            
            # Process location update
            if data.get("type") == "location_update":
                location_data = LocationUpdate(**data.get("location", {}))
                
                # Update the staff location in the database
                staff, alerts = await LocationService.update_staff_location(
                    db, staff_id, location_data
                )
                
                # Broadcast the update to all relevant connections
                await location_manager.broadcast_location_update(
                    staff_id, location_data, alerts
                )
    except WebSocketDisconnect:
        location_manager.disconnect_staff(websocket, staff_id)
    except Exception as e:
        print(f"Error in staff location websocket: {str(e)}")
        location_manager.disconnect_staff(websocket, staff_id)

@router.websocket("/ws/location/project/{project_id}")
async def project_location_websocket(
    websocket: WebSocket,
    project_id: UUID,
    db: Session = Depends(get_db)
):
    """WebSocket endpoint for tracking all staff locations in a project"""
    await location_manager.connect_project(websocket, project_id)
    
    try:
        # Send initial locations for all staff in this project
        filters = {"project_id": str(project_id)}
        initial_locations = await location_manager.get_initial_staff_locations(db, filters)
        
        await websocket.send_json({
            "type": "initial_locations",
            "locations": initial_locations
        })
        
        # Keep the connection alive, mainly for receiving updates
        while True:
            # We don't expect much incoming data here, but keep the connection open
            await websocket.receive_text()
            
    except WebSocketDisconnect:
        location_manager.disconnect_project(websocket, project_id)
    except Exception as e:
        print(f"Error in project location websocket: {str(e)}")
        location_manager.disconnect_project(websocket, project_id)
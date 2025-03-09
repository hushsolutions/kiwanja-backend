from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query
from sqlalchemy.orm import Session
from uuid import UUID
import json
import uuid
from typing import Optional, Dict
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
        current_staff = await get_current_active_staff_ws(websocket, db)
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
        if is_field_staff and current_staff:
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
                            staff_id=current_staff.id,  # This was causing the error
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
                        
                        # Update the staff location in the database and get alerts
                        staff, alerts = await LocationService.update_staff_location(
                            db, current_staff, location_update
                        )

                        # Important: Broadcast the update to all relevant connections
                        await location_manager.broadcast_location_update(
                            staff.id, location_update, alerts
                        )
                        
                        # Broadcast alerts if any
                        if alerts:
                            for alert in alerts:
                                await location_manager.broadcast_geofence_alert(alert)
                        
                        print(f"Alerts (field staff location updated): {alerts}")
                        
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
            # This is a project manager or other viewer (or unauthenticated user)
            viewer_connections[connection_id] = {
                "websocket": websocket,
                "filters": filters,
                "connected_at": datetime.now(),
                "staff_id": current_staff.id if current_staff else None
            }
            
            print(f"Map viewer connected (project manager): {connection_id}")
            
            # Get initial staff locations
            initial_locations = location_manager.get_initial_staff_locations(db, filters)
            print(f"Initial locations: {initial_locations}")
            
            await websocket.send_json({
                "type": "initial_locations",
                "locations": initial_locations,
                "timestamp": datetime.now().isoformat()
            })
            print(f"Initial locations sent to viewer!")
            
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
                            # new_locations = location_manager.get_initial_staff_locations(db, new_filters)

                            # # print(f"Sending new locations to viewer: {new_locations}")
                            # await websocket.send_json({
                            #     "type": "initial_locations",
                            #     "locations": new_locations,
                            #     "timestamp": datetime.now().isoformat()
                            # })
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
                
                # Get the staff object
                staff = db.query(Staff).filter(Staff.id == staff_id).first()
                if not staff:
                    raise ValueError(f"Staff not found with ID: {staff_id}")
                
                # Update the staff location in the database
                staff, alerts = await LocationService.update_staff_location(
                    db, staff, location_data
                )
                
                # Broadcast the update to all relevant connections
                await location_manager.broadcast_location_update(
                    staff_id, location_data, alerts
                )
                
                # Broadcast alerts if any
                if alerts:
                    for alert in alerts:
                        await location_manager.broadcast_geofence_alert(alert)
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
        initial_locations = location_manager.get_initial_staff_locations(db, filters)
        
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
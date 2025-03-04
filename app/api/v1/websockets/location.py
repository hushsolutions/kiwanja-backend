from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query
from sqlalchemy.orm import Session
from uuid import UUID
import json
import uuid
from typing import Optional

from app.core.deps import get_db
from app.core.websocket.location_connection_manager import location_manager
from app.services.location import LocationService
from app.schemas.location import LocationUpdate

router = APIRouter()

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
    """WebSocket endpoint for map viewers to receive real-time location updates"""
    viewer_id = str(uuid.uuid4())
    
    # Prepare filters
    filters = {}
    if project_id:
        filters["project_id"] = project_id
    
    if latitude is not None and longitude is not None and radius is not None:
        filters["center"] = {"latitude": latitude, "longitude": longitude}
        filters["radius"] = radius
    
    if status:
        filters["status"] = status
    
    # Connect the viewer
    await location_manager.connect_map_viewer(websocket, viewer_id, filters)
    
    try:
        # Get initial staff locations
        initial_locations = await location_manager.get_initial_staff_locations(db, filters)
        await location_manager.broadcast_initial_locations(viewer_id, initial_locations)    

        
        # Listen for filter updates from the client
        while True:
            data = await websocket.receive_text()
            try:
                message = json.loads(data)
                
                # Update filters
                if message.get("type") == "update_filters":
                    new_filters = message.get("filters", {})
                    if viewer_id in location_manager.map_viewers:
                        location_manager.map_viewers[viewer_id]["filters"] = new_filters
                        
                        # Send new initial locations based on updated filters
                        new_locations = await location_manager.get_initial_staff_locations(db, new_filters)
                        await location_manager.broadcast_initial_locations(viewer_id, new_locations)
            except json.JSONDecodeError:
                pass
    except WebSocketDisconnect:
        location_manager.disconnect_map_viewer(viewer_id)
    except Exception as e:
        print(f"Error in map viewer websocket: {str(e)}")
        location_manager.disconnect_map_viewer(viewer_id)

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
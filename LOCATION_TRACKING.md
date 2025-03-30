# Real-Time Location Tracking Implementation

This document provides a detailed explanation of the location tracking system for field staff in the Kiwanja backend application.

## Overview

The location tracking system enables real-time monitoring and management of field staff locations. It consists of several key components:

1. **Location Data Collection**: Field staff devices send location updates through WebSocket connections
2. **Geofence Management**: Defining geographic boundaries for work areas and tracking staff presence
3. **Real-Time Communication**: WebSocket-based architecture for instant location updates
4. **Location History**: Storage and retrieval of historical location data

## System Architecture

### Data Models

#### LocationPoint
Stores individual location updates from field staff:
- Geographic coordinates (latitude, longitude)
- Accuracy metrics (accuracy value, accuracy level)
- Device state (battery level, connection status)
- Movement data (speed, heading, is_moving)
- Relationship to geofences (is_inside_geofence, nearest_geofence_id)
- Technical metadata (device_info, network_info)
- Performance metrics (distance_from_last, time_since_last)

#### Geofence
Defines a circular geographic boundary:
- Geographic center (center as a PostgreSQL Geography point, latitude, longitude)
- Radius (in meters)
- Metadata (name, description, type, project_id)
- Behavior configuration (is_active, alert_type)

### Communication Flow

1. **Field Staff Location Updates**:
   - Mobile devices send location data to the `/ws/map/viewer` or `/ws/location/staff/{staff_id}` WebSocket endpoint
   - Updates include coordinates, accuracy, battery level, connection status, and other metadata

2. **Location Processing**:
   - `LocationService.update_staff_location()` processes incoming location updates
   - Stores the location point in the database
   - Updates staff's current_location
   - Checks for geofence violations

3. **Geofence Processing**:
   - `LocationService.check_geofence_violations()` determines if the staff has entered or exited geofences
   - Generates GeofenceAlert objects when a staff member enters or exits a geofence

4. **Real-Time Broadcasting**:
   - `LocationConnectionManager` broadcasts updates to interested clients:
     - Staff-specific connections (for the staff's own updates)
     - Project-specific connections (for project managers monitoring a project)
     - Map viewers (for general monitoring interfaces)

## WebSocket Connection Management

The system uses a centralized `LocationConnectionManager` singleton to track and manage all WebSocket connections:

### Connection Types
- **Staff Connections**: Used by field staff to send their location updates
- **Project Connections**: Used to monitor all staff in a specific project
- **Map Viewer Connections**: General-purpose connections with optional filters

### Connection Methods
- `connect_staff()`: Register a connection for a specific staff member
- `connect_project()`: Register a connection for a project
- `connect_map_viewer()`: Register a map viewer with filters
- Corresponding disconnect methods for cleanup

### Broadcasting Methods
- `broadcast_location_update()`: Send a location update to all relevant connections
- `broadcast_geofence_alert()`: Send geofence alerts to interested connections
- `broadcast_initial_locations()`: Send initial staff locations to newly connected viewers

## Geofence System

### Geofence Types
- `work_site`: Regular work locations
- `restricted`: Areas with restricted access
- `checkpoint`: Specific check-in/check-out points

### Alert Types
- `entry_exit`: Alert on both entry and exit
- `entry`: Alert only when entering
- `exit`: Alert only when exiting
- `none`: No alerts

### Geofence Detection Logic
1. Query for geofences near the staff's location
2. Check if the staff is inside each geofence using PostgreSQL's spatial functions
3. Compare with previous location to determine if the staff has entered or exited
4. Generate appropriate alerts based on the geofence's alert_type

## API Endpoints

### REST Endpoints
- `POST /location/staff/{staff_id}/location`: Update a staff member's location via REST
- `POST /location/geofences`: Create a new geofence
- `GET /location/geofences`: List all geofences with filtering options
- `GET /location/geofences/staff`: Get geofences associated with the current staff
- `PUT /location/geofences/{geofence_id}`: Update a geofence
- `GET /location/staff/{staff_id}/route`: Get a staff member's location history within a time period

### WebSocket Endpoints
- `WebSocket /ws/map/viewer`: Primary endpoint supporting both field staff updates and map viewers
- `WebSocket /ws/location/staff/{staff_id}`: Dedicated endpoint for a specific staff member
- `WebSocket /ws/location/project/{project_id}`: Endpoint for monitoring all staff in a project

## Technical Implementation Details

### Spatial Database Features
The system leverages PostgreSQL's PostGIS extension:
- Geography type for location storage
- Spatial functions (ST_DWithin, ST_Distance, ST_AsGeoJSON) for geofence calculations
- Spatial indexing for efficient queries

### Location Data Processing
1. Convert coordinates to PostgreSQL POINT format
2. Store in both raw form (latitude, longitude columns) and geographic form (Geography column)
3. Calculate performance metrics like distance_from_last and time_since_last
4. Determine geofence presence using spatial queries

### Real-Time Performance Optimizations
- Connection pooling through the LocationConnectionManager
- Targeted broadcasts to minimize unnecessary messages
- Filter-based subscriptions for map viewers
- Automatic cleanup of disconnected clients

## Security Considerations

- Staff authentication for WebSocket connections via token validation
- Role-based access control for viewing locations:
  - Field staff can only view their own location
  - Project managers can view all staff in their projects
  - Admins can view all staff locations
- Authorization checks on all location update endpoints

## Client Integration

Mobile clients connect to the WebSocket endpoints and:
1. Establish a persistent WebSocket connection
2. Send location updates in JSON format matching the LocationUpdate schema
3. Receive acknowledgments for successful updates
4. Receive geofence alerts when entering or exiting designated areas

Web dashboard clients:
1. Connect to the WebSocket endpoint with appropriate filters
2. Receive initial staff locations immediately after connection
3. Receive real-time updates as staff locations change
4. Can update their filters to adjust which staff locations they receive

## Location Data Format

Example location update from a mobile client:
```json
{
  "type": "location_update",
  "location": {
    "latitude": 37.7749,
    "longitude": -122.4194,
    "accuracy": 10.5,
    "accuracy_level": "HIGH",
    "battery_level": 75,
    "connection_status": "ONLINE",
    "speed": 0,
    "heading": 90,
    "altitude": 12,
    "is_moving": false
  },
  "project_id": "550e8400-e29b-41d4-a716-446655440000",
  "timestamp": "2025-03-30T14:28:23.382Z"
}
```

Example geofence alert:
```json
{
  "type": "geofence_alert",
  "alert": {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "geofence_id": "550e8400-e29b-41d4-a716-446655440001",
    "staff_id": "550e8400-e29b-41d4-a716-446655440002",
    "alert_type": "entry",
    "timestamp": "2025-03-30T14:28:23.382Z",
    "coordinates": {
      "latitude": 37.7749,
      "longitude": -122.4194
    }
  },
  "timestamp": "2025-03-30T14:28:23.382Z"
}
```
from typing import Dict, Set
from fastapi import WebSocket
from uuid import UUID


class ConnectionManager:
    def __init__(self):
        # User connections: {user_id: set(websocket)}
        self.user_connections: Dict[UUID, Set[WebSocket]] = {}
        # General connections
        self.connections: Set[WebSocket] = set()

    async def connect(self, websocket: WebSocket):
        """Connect a general websocket client"""
        await websocket.accept()
        self.connections.add(websocket)

    async def connect_user(self, websocket: WebSocket, user_id: UUID):
        """Connect a user-specific websocket client"""
        await websocket.accept()
        if user_id not in self.user_connections:
            self.user_connections[user_id] = set()
        self.user_connections[user_id].add(websocket)

    def disconnect(self, websocket: WebSocket):
        """Disconnect a general websocket client"""
        self.connections.remove(websocket)

    def disconnect_user(self, user_id: UUID):
        """Disconnect all websockets for a user"""
        if user_id in self.user_connections:
            del self.user_connections[user_id]

    async def send_to_user(self, message: dict, user_id: UUID):
        """Send a message to a specific user"""
        if user_id in self.user_connections:
            disconnected_websockets = set()
            for websocket in self.user_connections[user_id]:
                try:
                    await websocket.send_json(message)
                except Exception:
                    disconnected_websockets.add(websocket)

            # Remove any disconnected websockets
            for websocket in disconnected_websockets:
                self.user_connections[user_id].remove(websocket)

            # Clean up if all connections are gone
            if not self.user_connections[user_id]:
                del self.user_connections[user_id]

    async def broadcast(self, message: dict):
        """Broadcast a message to all general connections"""
        disconnected_websockets = set()
        for websocket in self.connections:
            try:
                await websocket.send_json(message)
            except Exception:
                disconnected_websockets.add(websocket)

        # Remove disconnected websockets
        for websocket in disconnected_websockets:
            self.connections.remove(websocket)


# Create a singleton instance
manager = ConnectionManager()

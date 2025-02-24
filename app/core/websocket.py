from typing import Dict, Set
from fastapi import WebSocket
from uuid import UUID


class ConnectionManager:
    def __init__(self):
        # Store project connections: {project_id: set(websocket)}
        self.project_connections: Dict[UUID, Set[WebSocket]] = {}
        # Store user connections: {user_id: websocket}
        self.user_connections: Dict[UUID, WebSocket] = {}

    async def connect_to_project(self, websocket: WebSocket, project_id: UUID):
        await websocket.accept()
        if project_id not in self.project_connections:
            self.project_connections[project_id] = set()
        self.project_connections[project_id].add(websocket)

    async def connect_user(self, websocket: WebSocket, user_id: UUID):
        await websocket.accept()
        self.user_connections[user_id] = websocket

    def disconnect_from_project(self, websocket: WebSocket, project_id: UUID):
        self.project_connections[project_id].remove(websocket)
        if len(self.project_connections[project_id]) == 0:
            del self.project_connections[project_id]

    def disconnect_user(self, user_id: UUID):
        if user_id in self.user_connections:
            del self.user_connections[user_id]

    async def broadcast_to_project(self, message: dict, project_id: UUID):
        if project_id in self.project_connections:
            disconnected = set()
            for connection in self.project_connections[project_id]:
                try:
                    await connection.send_json(message)
                except:
                    disconnected.add(connection)

            # Clean up disconnected clients
            for connection in disconnected:
                self.project_connections[project_id].remove(connection)

    async def send_to_user(self, message: dict, user_id: UUID):
        if user_id in self.user_connections:
            try:
                await self.user_connections[user_id].send_json(message)
            except:
                self.disconnect_user(user_id)


# Create global instance
manager = ConnectionManager()

from typing import Dict, Set
from fastapi import WebSocket
from uuid import UUID


class TaskConnectionManager:
    def __init__(self):
        # Project task connections: {project_id: set(websocket)}
        self.project_connections: Dict[UUID, Set[WebSocket]] = {}
        # Task-specific connections: {task_id: set(websocket)}
        self.task_connections: Dict[UUID, Set[WebSocket]] = {}
        # User task connections: {user_id: set(websocket)}
        self.user_task_connections: Dict[UUID, Set[WebSocket]] = {}

    async def connect_to_project_tasks(self, websocket: WebSocket, project_id: UUID):
        await websocket.accept()
        if project_id not in self.project_connections:
            self.project_connections[project_id] = set()
        self.project_connections[project_id].add(websocket)

    async def connect_to_task(self, websocket: WebSocket, task_id: UUID):
        await websocket.accept()
        if task_id not in self.task_connections:
            self.task_connections[task_id] = set()
        self.task_connections[task_id].add(websocket)

    async def connect_user_tasks(self, websocket: WebSocket, user_id: UUID):
        await websocket.accept()
        if user_id not in self.user_task_connections:
            self.user_task_connections[user_id] = set()
        self.user_task_connections[user_id].add(websocket)

    def disconnect_from_project(self, websocket: WebSocket, project_id: UUID):
        if project_id in self.project_connections:
            self.project_connections[project_id].remove(websocket)
            if not self.project_connections[project_id]:
                del self.project_connections[project_id]

    def disconnect_from_task(self, websocket: WebSocket, task_id: UUID):
        if task_id in self.task_connections:
            self.task_connections[task_id].remove(websocket)
            if not self.task_connections[task_id]:
                del self.task_connections[task_id]

    def disconnect_user_tasks(self, websocket: WebSocket, user_id: UUID):
        if user_id in self.user_task_connections:
            self.user_task_connections[user_id].remove(websocket)
            if not self.user_task_connections[user_id]:
                del self.user_task_connections[user_id]

    async def broadcast_task_update(self, task_id: UUID, message: dict):
        """Broadcast task update to all relevant connections"""
        if task_id in self.task_connections:
            for connection in self.task_connections[task_id].copy():
                try:
                    await connection.send_json(message)
                except:
                    self.disconnect_from_task(connection, task_id)

    async def broadcast_project_task_update(self, project_id: UUID, message: dict):
        """Broadcast task update to all project watchers"""
        if project_id in self.project_connections:
            for connection in self.project_connections[project_id].copy():
                try:
                    await connection.send_json(message)
                except:
                    self.disconnect_from_project(connection, project_id)

    async def send_user_task_update(self, user_id: UUID, message: dict):
        """Send task update to specific user"""
        if user_id in self.user_task_connections:
            for connection in self.user_task_connections[user_id].copy():
                try:
                    await connection.send_json(message)
                except:
                    self.disconnect_user_tasks(connection, user_id)


task_manager = TaskConnectionManager()

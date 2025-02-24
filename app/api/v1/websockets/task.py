from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends
from sqlalchemy.orm import Session
from uuid import UUID

from app.core.deps import get_db
from app.services.task import TaskService
from app.core.websocket import task_manager

router = APIRouter()


@router.websocket("/ws/tasks/project/{project_id}")
async def project_tasks_websocket(
    websocket: WebSocket,
    project_id: UUID,
    db: Session = Depends(get_db)
):
    """WebSocket endpoint for project-wide task updates"""
    await task_manager.connect_to_project_tasks(websocket, project_id)
    try:
        while True:
            data = await websocket.receive_json()
            task_id = UUID(data["task_id"])

            # Handle task updates
            if data["type"] == "status_update":
                task = await TaskService.update_task_status(
                    db, task_id, data["status"]
                )
                if task:
                    await task_manager.broadcast_project_task_update(
                        project_id,
                        {
                            "type": "task_update",
                            "task_id": str(task_id),
                            "status": task.status,
                            "updated_at": task.updated_at.isoformat()
                        }
                    )

            # Handle task comments
            elif data["type"] == "comment":
                comment = await TaskService.add_comment(
                    db, task_id, data["user_id"], data["content"]
                )
                if comment:
                    await task_manager.broadcast_project_task_update(
                        project_id,
                        {
                            "type": "task_comment",
                            "task_id": str(task_id),
                            "comment": comment.dict()
                        }
                    )
    except WebSocketDisconnect:
        task_manager.disconnect_from_project(websocket, project_id)


@router.websocket("/ws/tasks/{task_id}")
async def task_websocket(
    websocket: WebSocket,
    task_id: UUID,
    db: Session = Depends(get_db)
):
    """WebSocket endpoint for specific task updates"""
    await task_manager.connect_to_task(websocket, task_id)
    try:
        while True:
            data = await websocket.receive_json()

            # Handle task status updates
            if data["type"] == "status_update":
                task = await TaskService.update_task_status(
                    db, task_id, data["status"]
                )
                if task:
                    await task_manager.broadcast_task_update(
                        task_id,
                        {
                            "type": "status_update",
                            "status": task.status,
                            "updated_at": task.updated_at.isoformat()
                        }
                    )

            # Handle task comments
            elif data["type"] == "comment":
                comment = await TaskService.add_comment(
                    db, task_id, data["user_id"], data["content"]
                )
                if comment:
                    await task_manager.broadcast_task_update(
                        task_id,
                        {
                            "type": "comment",
                            "comment": comment.dict()
                        }
                    )

            # Handle task assignments
            elif data["type"] == "assignment":
                assignment = await TaskService.assign_user(
                    db, task_id, UUID(data["user_id"])
                )
                if assignment:
                    await task_manager.broadcast_task_update(
                        task_id,
                        {
                            "type": "assignment",
                            "user_id": data["user_id"]
                        }
                    )
    except WebSocketDisconnect:
        task_manager.disconnect_from_task(websocket, task_id)


@router.websocket("/ws/tasks/user/{user_id}")
async def user_tasks_websocket(
    websocket: WebSocket,
    user_id: UUID,
    db: Session = Depends(get_db)
):
    """WebSocket endpoint for user's task updates"""
    await task_manager.connect_user_tasks(websocket, user_id)
    try:
        while True:
            # Listen for user acknowledgments or interactions
            data = await websocket.receive_json()
            if data["type"] == "ack":
                # Handle user acknowledgment of task updates
                await TaskService.mark_task_update_seen(
                    db, UUID(data["task_id"]), user_id
                )
    except WebSocketDisconnect:
        task_manager.disconnect_user_tasks(websocket, user_id)

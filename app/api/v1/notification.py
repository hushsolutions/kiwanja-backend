from typing import List
from fastapi import APIRouter, Depends, HTTPException, WebSocket, status
from sqlalchemy.orm import Session
from uuid import UUID

from app.core.deps import get_db, get_pagination_params
from app.middleware.auth import get_current_active_user, check_roles
from app.models.profile import User
from app.schemas.notification import (
    NotificationCreate, NotificationUpdate, NotificationResponse, NotificationFilters
)
from app.services.notification import NotificationService
from app.core.websocket import manager

router = APIRouter()


@router.websocket("/ws/notifications/{user_id}")
async def notifications_websocket(
    websocket: WebSocket,
    user_id: UUID,
    db: Session = Depends(get_db)
):
    await manager.connect_user(websocket, user_id)
    try:
        while True:
            data = await websocket.receive_json()
            # Handle acknowledgments or user interactions
            if data.get("type") == "ack":
                notification_id = UUID(data["notification_id"])
                await NotificationService.update_notification(
                    db,
                    notification_id,
                    NotificationUpdate(read=True)
                )
    except:
        manager.disconnect_user(user_id)


@router.post("/", response_model=NotificationResponse)
async def create_notification(
    notification: NotificationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(check_roles(["admin", "project_manager"]))
):
    return await NotificationService.create_notification(db, notification)


@router.get("/", response_model=List[NotificationResponse])
async def get_notifications(
    unread_only: bool = False,
    include_archived: bool = False,
    pagination: tuple[int, int] = Depends(get_pagination_params),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    skip, limit = pagination
    filters = NotificationFilters(
        user_id=current_user.id,
        read=False if unread_only else None,
        archived=None if include_archived else False
    )
    notifications, total = await NotificationService.get_notifications(
        db, filters, skip, limit
    )
    return {
        "items": notifications,
        "total": total,
        "unread_count": len([n for n in notifications if not n.read])
    }


@router.patch("/{notification_id}", response_model=NotificationResponse)
async def update_notification(
    notification_id: UUID,
    notification_update: NotificationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    updated = await NotificationService.update_notification(
        db, notification_id, notification_update
    )
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found"
        )
    return updated


@router.post("/mark-all-read")
async def mark_all_notifications_read(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    count = await NotificationService.mark_all_read(db, current_user.id)
    return {"marked_read": count}


@router.delete("/{notification_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_notification(
    notification_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    success = await NotificationService.delete_notification(db, notification_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found"
        )

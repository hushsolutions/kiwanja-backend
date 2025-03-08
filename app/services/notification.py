from typing import List, Optional, Tuple
from datetime import datetime
from uuid import UUID
from sqlalchemy.orm import Session
from app.models.notification import Notification
from app.schemas.notification import NotificationCreate, NotificationUpdate, NotificationFilters
from app.core.websocket import manager


class NotificationService:
    @staticmethod
    async def create_notification(
        db: Session,
        notification_data: NotificationCreate
    ) -> Notification:
        db_notification = Notification(**notification_data.dict())
        db.add(db_notification)
        await db.commit()
        await db.refresh(db_notification)

        # Send real-time notification
        await manager.send_to_user(
            {"type": "notification", "data": db_notification.dict()},
            notification_data.user_id
        )

        return db_notification

    @staticmethod
    async def bulk_create_notifications(
        db: Session,
        notifications: List[NotificationCreate]
    ) -> List[Notification]:
        db_notifications = [
            Notification(**notification.dict())
            for notification in notifications
        ]
        db.add_all(db_notifications)
        await db.commit()

        # Send real-time notifications
        for db_notification in db_notifications:
            await manager.send_to_user(
                {"type": "notification", "data": db_notification.dict()},
                db_notification.user_id
            )

        return db_notifications

    @staticmethod
    async def update_notification(
        db: Session,
        notification_id: UUID,
        notification_data: NotificationUpdate
    ) -> Optional[Notification]:
        db_notification = await db.query(Notification).filter(
            Notification.id == notification_id
        ).first()

        if not db_notification:
            return None

        for field, value in notification_data.dict(exclude_unset=True).items():
            setattr(db_notification, field, value)

        await db.commit()
        await db.refresh(db_notification)
        return db_notification

    @staticmethod
    def get_notifications(
        db: Session,
        filters: NotificationFilters,
        skip: int = 0,
        limit: int = 20
    ) -> Tuple[List[Notification], int]:
        query = db.query(Notification)

        if filters.user_id:
            query = query.filter(Notification.staff_id == filters.user_id)
        if filters.type is not None:
            query = query.filter(Notification.type == filters.type)
        if filters.priority is not None:
            query = query.filter(Notification.priority == filters.priority)
        if filters.read is not None:
            query = query.filter(Notification.read == filters.read)
        if filters.archived is not None:
            query = query.filter(Notification.archived == filters.archived)
        if filters.from_date is not None:
            query = query.filter(Notification.created_at >= filters.from_date)
        if filters.to_date is not None:
            query = query.filter(Notification.created_at <= filters.to_date)

        total = query.count()
        notifications = query.order_by(Notification.created_at.desc()).offset(skip).limit(limit).all()

        return notifications, total

    @staticmethod
    async def mark_all_read(
        db: Session,
        user_id: UUID
    ) -> int:
        result = await db.query(Notification).filter(
            Notification.user_id == user_id,
            Notification.read == False
        ).update({"read": True})
        await db.commit()
        return result

    @staticmethod
    async def delete_notification(
        db: Session,
        notification_id: UUID
    ) -> bool:
        result = await db.query(Notification).filter(
            Notification.id == notification_id
        ).delete()
        await db.commit()
        return result > 0

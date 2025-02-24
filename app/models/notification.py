from sqlalchemy import Column, String, Boolean, Enum as SQLEnum, JSON, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.models.base import BaseModel
from app.schemas.notification import NotificationType, NotificationPriority


class Notification(BaseModel):
    __tablename__ = "notifications"

    type = Column(SQLEnum(NotificationType), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey(
        "users.id"), nullable=False)
    title = Column(String, nullable=False)
    message = Column(String, nullable=False)
    priority = Column(SQLEnum(NotificationPriority),
                      nullable=False, default=NotificationPriority.MEDIUM)
    read = Column(Boolean, nullable=False, default=False)
    archived = Column(Boolean, nullable=False, default=False)
    related_id = Column(UUID(as_uuid=True), nullable=True)
    extra_data = Column(JSON, nullable=True)

    # Relationships
    user = relationship("User", back_populates="notifications")

from sqlalchemy import Column, String, Boolean, Enum as SQLEnum, JSON, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.models.base import BaseModel
from app.schemas.notification import NotificationType, NotificationPriority, RelatedType


class Notification(BaseModel):
    __tablename__ = "notifications"

    type = Column(SQLEnum(NotificationType), nullable=False)
    staff_id = Column(UUID(as_uuid=True), ForeignKey("staffs.id"), nullable=False, index=True)
    title = Column(String, nullable=False)
    message = Column(String, nullable=False)
    priority = Column(SQLEnum(NotificationPriority),
                      nullable=False, default=NotificationPriority.MEDIUM)
    read = Column(Boolean, nullable=False, default=False)
    archived = Column(Boolean, nullable=False, default=False)
    related_id = Column(UUID(as_uuid=True), nullable=True)
    related_type = Column(SQLEnum(RelatedType), nullable=True)
    extra_data = Column(JSON, nullable=True)

    # Relationships
    staff = relationship("Staff", back_populates="notifications")

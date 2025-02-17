from sqlalchemy import Column, String, DateTime, CheckConstraint, Index
from app.models.base import BaseModel


class User(BaseModel):
    __tablename__ = "users"

    email = Column(String, unique=True, nullable=False, index=True)
    password_hash = Column(String, nullable=False)
    full_name = Column(String, nullable=True)

    # Ensure role is restricted to specific values
    role = Column(
        String,
        CheckConstraint(
            "role IN ('admin', 'project_manager', 'field_staff')",
            name="role_check"
        ),
        nullable=False,
        default="field_staff"
    )

    department = Column(String(100), nullable=True)
    contact_info = Column(String(255), nullable=True)
    last_login = Column(DateTime, nullable=True)
    deleted_at = Column(DateTime, nullable=True)

    # Index on created_at for performance in queries related to user creation times
    __table_args__ = (
        Index('ix_users_created_at', 'created_at'),
    )

    @property
    def is_active(self):
        return self.deleted_at is None

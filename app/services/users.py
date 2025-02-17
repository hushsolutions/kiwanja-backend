from sqlalchemy.orm import Session
from app.models.user import User
from app.schemas.users import UserCreate, UserUpdate
from app.utils.auth import get_password_hash
from uuid import UUID
from datetime import datetime


def create_user(db: Session, user_data: UserCreate):
    # Check if email already exists
    if db.query(User).filter(User.email == user_data.email).first():
        raise ValueError("Email is already registered.")

    hashed_password = get_password_hash(user_data.password)
    db_user = User(
        email=user_data.email,
        full_name=user_data.full_name,
        password_hash=hashed_password,
        role=user_data.role,
        department=user_data.department,
        contact_info=user_data.contact_info
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


def get_user_by_email(db: Session, email: str):
    return db.query(User).filter(User.email == email).first()


def get_user_by_id(db: Session, user_id: UUID):
    return db.query(User).filter(User.id == user_id).first()


def update_user(db: Session, user_id: UUID, user_data: UserUpdate, current_user_role: str = None):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return None

    # Admin check for role updates
    if user_data.role and current_user_role != "admin":
        raise PermissionError("Only admin can update user roles.")

    if user_data.full_name:
        user.full_name = user_data.full_name
    if user_data.role:
        user.role = user_data.role
    if user_data.department:
        user.department = user_data.department
    if user_data.contact_info:
        user.contact_info = user_data.contact_info

    db.commit()
    db.refresh(user)
    return user


def delete_user(db: Session, user_id: UUID, current_user_role: str = None):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return False

    # Admin check for deletion
    if current_user_role != "admin":
        raise PermissionError("Only admin can delete users.")

    # Soft delete
    user.deleted_at = datetime.utcnow()
    db.commit()
    return True

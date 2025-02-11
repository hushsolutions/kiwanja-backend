from sqlalchemy.orm import Session
from app.models import User
from app.schemas.users import UserCreate, UserUpdate
from app.kiwanja import get_password_hash

def create_user(db: Session, user_data: UserCreate):
    # Check if email already exists
    if db.query(User).filter(User.email == user_data.email).first():
        raise ValueError("Email is already registered.")

    hashed_password = get_password_hash(user_data.password)
    db_user = User(
        email=user_data.email,
        password_hash=hashed_password,
        role="field_staff",  # Default role
        department=user_data.department,
        contact_info=user_data.contact_info
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

def get_user_by_email(db: Session, email: str):
    return db.query(User).filter(User.email == email).first()

def get_user_by_id(db: Session, user_id: int):
    return db.query(User).filter(User.id == user_id).first()

def update_user(db: Session, user_id: int, user_data: UserUpdate, current_user_role: str = None):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return None

    # Admin check for role updates
    if current_user_role != "admin":
        raise PermissionError("Only admin can update user roles.")
    
    if user_data.role:
        user.role = user_data.role
    if user_data.department:
        user.department = user_data.department
    if user_data.contact_info:
        user.contact_info = user_data.contact_info

    db.commit()
    db.refresh(user)
    return user

def delete_user(db: Session, user_id: int, current_user_role: str = None):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return False
    
    # Admin check for deletion
    if current_user_role != "admin":
        raise PermissionError("Only admin can delete users.")
    
    db.delete(user)
    db.commit()
    return True

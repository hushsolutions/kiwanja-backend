from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.schemas.users import UserCreate, UserResponse, UserUpdate
from app.services.users import create_user, get_user_by_id, get_user_by_email, update_user, delete_user
from app.services.auth import get_current_user
from app.models.user import User
from app.db import get_db

router = APIRouter(
    prefix="/users",
    tags=["users"]
)


@router.get("/me", response_model=UserResponse)
async def get_current_user_profile(
    current_user: User = Depends(get_current_user)
):
    """
    Get the profile of the currently authenticated user
    """
    return current_user


@router.post("/", response_model=UserResponse)
def register_user(user_data: UserCreate, db: Session = Depends(get_db)):
    # Check if the email is already in use
    if get_user_by_email(db, user_data.email):
        raise HTTPException(
            status_code=400, detail="Email is already registered.")

    new_user = create_user(db, user_data)
    return new_user


@router.put("/{user_id}", response_model=UserResponse)
def modify_user(user_id: str, user_data: UserUpdate, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    # Regular users can update only themselves, except for roles
    if current_user.id != user_id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Not authorized")

    # Only admins can change roles
    if user_data.role and current_user.role != "admin":
        raise HTTPException(
            status_code=403, detail="Only admins can update roles")

    # Update user
    user = update_user(db, user_id, user_data)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return user


@router.delete("/{user_id}")
def remove_user(user_id: str, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    # Only admins can delete users
    if current_user.role != "admin":
        raise HTTPException(
            status_code=403, detail="Only admins can delete users")

    # Delete user
    success = delete_user(db, user_id)
    if not success:
        raise HTTPException(status_code=404, detail="User not found")

    return {"message": "User deleted successfully"}

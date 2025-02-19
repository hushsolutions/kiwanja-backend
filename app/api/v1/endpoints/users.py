from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.api import deps
from app.services.user import crud_user
from app.schemas.user import UserUpdate, UserResponse, UserDetailResponse
from app.models.user import User

router = APIRouter()


@router.get("/me", response_model=UserDetailResponse)
def read_user_me(current_user: User = Depends(deps.get_current_user)):
    return current_user


@router.put("/me", response_model=UserResponse)
def update_user_me(
    *,
    db: Session = Depends(deps.get_db),
    user_in: UserUpdate,
    current_user: User = Depends(deps.get_current_user),
):
    return crud_user.update(db, db_obj=current_user, obj_in=user_in)


@router.get("/{user_id}", response_model=UserDetailResponse)
def read_user(
    user_id: str,
    db: Session = Depends(deps.get_db),
    current_user: User = Depends(deps.get_current_user),
):
    user = crud_user.get(db, id=user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    return user

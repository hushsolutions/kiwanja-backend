from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.deps import get_db
from app.middleware.auth import get_current_active_staff
from app.models.profile import Profile
from app.models.staff import Staff
from app.schemas.auth import Token, UserCreate, UserResponse, UserLogin
from app.services.auth import AuthService

router = APIRouter()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(user_create: UserCreate, db: Session = Depends(get_db)):
    """
    Register a new user.
    """
    try:
        staff: Staff = AuthService.create_user(db, user_create)

        # fit the user model to the response model
        staff_response = {
            "id": str(staff.id),
            "email": staff.profile.email,
            "full_name": staff.profile.full_name,
            "role": staff.role,
            "department": staff.department,
            "contact_info": staff.profile.contact_info,
            "is_active": staff.profile.is_active,
            "created_at": staff.profile.created_at,
            "updated_at": staff.profile.updated_at
        }
        return staff_response
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/login", response_model=Token)
async def login(user_login: UserLogin, db: Session = Depends(get_db)):
    staff: Staff = AuthService.authenticate_user(db, user_login.email, user_login.password)
    if not staff:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Generate tokens
    access_token = AuthService.create_access_token(
        data={"sub": str(staff.id), "role": staff.role}
    )
    refresh_token = AuthService.create_refresh_token(
        data={"sub": str(staff.id)}
    )
    
    # Return both tokens AND user data
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "user": {
            "id": str(staff.id),
            "email": staff.profile.email,
            "full_name": staff.profile.full_name,
            "role": staff.role,
            "department": staff.department,
            "contact_info": staff.profile.contact_info,
            "is_active": staff.profile.is_active,
            "created_at": staff.profile.created_at,
            "updated_at": staff.profile.updated_at
        }
    }

@router.post("/refresh", response_model=Token)
def refresh_token(token: str = Depends(oauth2_scheme)):
    """
    Refresh access token.
    """
    try:
        token_data = AuthService.decode_token(token)
        access_token_expires = timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = AuthService.create_access_token(
            data={"sub": token_data.user_id, "role": token_data.role},
            expires_delta=access_token_expires
        )
        refresh_token = AuthService.create_refresh_token(
            data={"sub": token_data.user_id, "role": token_data.role}
        )
        return Token(
            access_token=access_token,
            refresh_token=refresh_token
        )
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate refresh token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
@router.get("/me", response_model=UserResponse)
def get_current_user(current_staff: Staff = Depends(get_current_active_staff)):
    return UserResponse(
        id=str(current_staff.id),
        email=current_staff.profile.email,
        full_name=current_staff.profile.full_name,
        role=current_staff.role,
        department=current_staff.department,
        contact_info=current_staff.profile.contact_info
    )

# TODO: add logic for checking if a user can manage a specific project or task

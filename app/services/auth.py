from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session
from app.core.config import settings
from app.models.profile import Profile
from app.models.staff import Staff
from app.schemas.auth import TokenData, UserCreate, UserLogin
from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class AuthService:
    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        return pwd_context.verify(plain_password, hashed_password)

    @staticmethod
    def get_password_hash(password: str) -> str:
        return pwd_context.hash(password)

    @staticmethod
    def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        to_encode.update({"exp": expire})
        encoded_jwt = jwt.encode(
            to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM
        )
        return encoded_jwt

    @staticmethod
    def create_refresh_token(data: dict) -> str:
        to_encode = data.copy()
        expire = datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        to_encode.update({"exp": expire})
        encoded_jwt = jwt.encode(
            to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM
        )
        return encoded_jwt

    @staticmethod
    def decode_token(token: str) -> TokenData:
        try:
            payload = jwt.decode(
                token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
            )

            print(payload)
            user_id: str = payload.get("sub")
            role: str = payload.get("role")
            if user_id is None:
                raise JWTError
            token_data = TokenData(user_id=user_id, role=role)
            return token_data
        except JWTError:
            raise JWTError

    @staticmethod
    def authenticate_user(db: Session, email: str, password: str) -> Optional[Staff]:
        staff: Staff = db.query(Profile).filter(Profile.email == email).first().staff
        if not staff:
            return None
        if not AuthService.verify_password(password, staff.profile.hashed_password):
            return None
        return staff

    @staticmethod
    def create_user(db: Session, user_create: UserCreate) -> Staff:
        if user_create.password != user_create.confirm_password:
            raise HTTPException(status_code=400, detail="Passwords do not match")

        # Check if user already exists
        existing_user = db.query(Profile).filter(Profile.email == user_create.email).first()
        if existing_user:
            raise HTTPException(status_code=400, detail="Email already registered")

        db_user = Profile(
            email=user_create.email,
            hashed_password=AuthService.get_password_hash(user_create.password),
            full_name=user_create.full_name,
        )


        db.add(db_user)

        try:
            db.flush()
            db.commit()
            db.refresh(db_user)
        except IntegrityError:
            db.rollback()
            raise HTTPException(status_code=500, detail="Database error while creating user")

        
        if hasattr(user_create, 'department') or hasattr(user_create, 'contact_info'):
            db_user.contact_info = getattr(user_create, 'contact_info', None)

            staff = Staff(
                department=getattr(user_create, 'department', None),
                role=getattr(user_create, 'role', None),
            )

            db_user.staff = staff

            db.add(staff)
            db.commit()
        
        return staff
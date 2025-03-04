from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from enum import Enum
from uuid import UUID
from datetime import datetime


class UserRole(str, Enum):
    ADMIN = "admin"
    PROJECT_MANAGER = "project_manager"
    FIELD_STAFF = "field_staff"


class UserBase(BaseModel):
    email: EmailStr
    full_name: str
    role: UserRole
    department: Optional[str] = None
    contact_info: Optional[str] = None


class UserCreate(UserBase):
    password: str = Field(min_length=8)
    confirm_password: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class TokenPayload(BaseModel):
    sub: str  # user id
    exp: int  # expiration time
    role: UserRole

class UserResponse(BaseModel):
    id: str
    email: EmailStr
    full_name: str
    role: UserRole
    department: Optional[str] = None
    contact_info: Optional[str] = None
    is_active: bool = True
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

        # Add JSON encoders for UUID
        json_encoders = {
            UUID: lambda v: str(v)
        }


class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserResponse


class TokenData(BaseModel):
    staff_id: str
    role: UserRole
        
from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from enum import Enum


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


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    refresh_token: str


class TokenData(BaseModel):
    user_id: str
    role: UserRole


class UserResponse(UserBase):
    id: str
    is_active: bool

    class Config:
        from_attributes = True

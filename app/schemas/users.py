# app/schemas/users.py
from pydantic import BaseModel, EmailStr, Field, UUID4
from typing import Optional
from datetime import datetime


class UserBase(BaseModel):
    email: EmailStr
    full_name: str
    role: str  # Admin, Project Manager, Field Staff
    department: Optional[str] = None
    contact_info: Optional[str] = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    user_id: UUID4


class UserCreate(UserBase):
    password: str = Field(..., min_length=6)


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    role: Optional[str] = None
    department: Optional[str] = None
    contact_info: Optional[str] = None


class UserResponse(UserBase):
    id: UUID4
    created_at: datetime
    last_login: Optional[datetime] = None

    class Config:
        from_attributes = True

from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime

# Base schema for common user fields
class UserBase(BaseModel):
    email: EmailStr
    role: str  # Admin, Project Manager, Field Staff
    department: Optional[str] = None
    contact_info: Optional[str] = None

# Schema for user login (for authentication)
class UserLogin(BaseModel):
    email: EmailStr
    password: str

# Schema for the token returned upon successful login
class Token(BaseModel):
    access_token: str
    token_type: str

# TokenData will store user data from the decoded JWT (e.g., user ID and role)
class TokenData(BaseModel):
    sub: int  # User ID
    role: str

# Schema for creating a new user (requires password)
class UserCreate(UserBase):
    password: str = Field(..., min_length=6)  # Ensure password is at least 6 characters

# Schema for updating an existing user (partial updates)
class UserUpdate(BaseModel):
    role: Optional[str] = None
    department: Optional[str] = None
    contact_info: Optional[str] = None

# Schema for user data returned in response (e.g., after creating or fetching a user)
class UserResponse(UserBase):
    id: int
    created_at: datetime
    last_login: Optional[datetime] = None

    class Config:
        orm_mode = True 

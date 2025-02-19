# app/schemas/token.py
from pydantic import BaseModel, UUID4
from typing import Optional
from datetime import datetime


class TokenData(BaseModel):
    user_id: UUID4
    exp: Optional[datetime] = None
    role: Optional[str] = None


class Token(BaseModel):
    access_token: str
    token_type: str


class TokenPayload(BaseModel):
    sub: str
    exp: int
    role: Optional[str] = None

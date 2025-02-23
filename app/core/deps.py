from typing import Generator, Any
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from app.core.config import settings
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
from app.schemas.auth import TokenData

# Create SQLAlchemy engine
engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)

# Create SessionLocal class
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# OAuth2 scheme for token authentication
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")


def get_db() -> Generator[Session, Any, None]:
    """
    Dependency function to get DB session.
    Yields a SQLAlchemy session and ensures it's closed after use.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


async def get_token_data(token: str = Depends(oauth2_scheme)) -> TokenData:
    """
    Dependency to decode and validate JWT token.
    Returns TokenData if valid, raises HTTPException if not.
    """
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM]
        )
        user_id: str = payload.get("sub")
        role: str = payload.get("role")
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return TokenData(user_id=user_id, role=role)
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

# Pagination dependency


def get_pagination_params(page: int = 1, page_size: int = 10) -> tuple[int, int]:
    """
    Dependency for pagination parameters.
    Returns tuple of (skip, limit) for database queries.
    """
    if page < 1:
        page = 1
    if page_size < 1:
        page_size = 10
    if page_size > 100:  # Maximum page size
        page_size = 100

    skip = (page - 1) * page_size
    return skip, page_size

# Example usage in routes:
# @router.get("/items/")
# async def get_items(
#     db: Session = Depends(get_db),
#     token_data: TokenData = Depends(get_token_data),
#     pagination: tuple[int, int] = Depends(get_pagination_params)
# ):
#     skip, limit = pagination
#     items = db.query(Item).offset(skip).limit(limit).all()
#     return items

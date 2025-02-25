from typing import Any, Dict, List, Optional, TypeVar, Generic
from pydantic import BaseModel

T = TypeVar('T')


class PaginatedResponse(BaseModel, Generic[T]):
    items: List[T]
    total: int
    page: int
    page_size: int


def paginated_response(items: List[Any], total: int, skip: int, limit: int) -> Dict:
    """Create a standard paginated response"""
    return {
        "items": items,
        "total": total,
        "page": skip // limit + 1 if limit else 1,
        "page_size": limit
    }


def error_response(message: str, status_code: int = 400) -> Dict:
    """Create a standard error response"""
    return {
        "error": {
            "message": message,
            "status_code": status_code
        }
    }

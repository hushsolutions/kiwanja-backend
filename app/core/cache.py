import json
import pickle
from typing import Any, Optional, Union
from datetime import timedelta
import redis
from app.core.config import settings

# Create Redis connection
redis_client = redis.Redis.from_url(
    settings.REDIS_URL,
    decode_responses=False,  # Keep as bytes for pickle compatibility
    socket_timeout=5,
)


class RedisCache:
    @staticmethod
    def get(key: str) -> Optional[Any]:
        """Get a cached value by key"""
        data = redis_client.get(key)
        if data:
            try:
                return pickle.loads(data)
            except Exception:
                return None
        return None

    @staticmethod
    def set(
        key: str,
        value: Any,
        expiration: Optional[Union[int, timedelta]] = None
    ) -> bool:
        """Set a value in cache with optional expiration"""
        try:
            data = pickle.dumps(value)
            if expiration:
                if isinstance(expiration, timedelta):
                    expiration = int(expiration.total_seconds())
                return redis_client.setex(key, expiration, data)
            return redis_client.set(key, data)
        except Exception:
            return False

    @staticmethod
    def delete(key: str) -> bool:
        """Delete a value from cache"""
        return redis_client.delete(key) > 0

    @staticmethod
    def clear_pattern(pattern: str) -> int:
        """Clear keys matching a pattern"""
        keys = redis_client.keys(pattern)
        if keys:
            return redis_client.delete(*keys)
        return 0

    @staticmethod
    def increment(key: str, amount: int = 1) -> int:
        """Increment a numeric value"""
        return redis_client.incrby(key, amount)

    @staticmethod
    def get_hash(hash_key: str, field: str) -> Optional[Any]:
        """Get a field from a hash"""
        data = redis_client.hget(hash_key, field)
        if data:
            try:
                return pickle.loads(data)
            except Exception:
                return None
        return None

    @staticmethod
    def set_hash(hash_key: str, field: str, value: Any) -> bool:
        """Set a field in a hash"""
        try:
            data = pickle.dumps(value)
            return redis_client.hset(hash_key, field, data) > 0
        except Exception:
            return False

# Cache decorators


def cached(expiration: int = 300):
    """Decorator to cache function results"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            # Create a unique key based on function name and arguments
            key = f"cache:{func.__name__}:{hash(str(args) + str(kwargs))}"

            # Try to get from cache
            cached_result = RedisCache.get(key)
            if cached_result is not None:
                return cached_result

            # Call function and cache result
            result = func(*args, **kwargs)
            RedisCache.set(key, result, expiration)
            return result
        return wrapper
    return decorator

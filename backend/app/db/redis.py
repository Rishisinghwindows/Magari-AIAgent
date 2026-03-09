"""
Magari AiGENT Redis Client

Async Redis client for OTPs and short-lived caches.
"""

from typing import Optional

import redis.asyncio as redis

from app.core.config import settings

_redis: Optional[redis.Redis] = None


async def close_redis() -> None:
    """Close the Redis client."""
    global _redis
    if _redis is not None:
        await _redis.close()
        _redis = None

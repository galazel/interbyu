"""Optional Redis cache.

Every call degrades to a miss when Redis is absent, so the app runs locally with
no infrastructure at all.
"""

import json
import logging
from typing import Any, Optional

from app.core.config import settings

logger = logging.getLogger(__name__)

_client: Any = None
_unavailable = False


async def _get_client() -> Any:
    global _client, _unavailable

    if _unavailable or not settings.redis_url:
        return None
    if _client is not None:
        return _client

    try:
        from redis.asyncio import from_url

        _client = from_url(settings.redis_url, decode_responses=True)
        await _client.ping()
    except Exception as exc:
        logger.warning("Redis unavailable, continuing without cache: %s", exc)
        _unavailable = True
        _client = None

    return _client


async def cache_get(key: str) -> Optional[Any]:
    client = await _get_client()
    if client is None:
        return None
    try:
        raw = await client.get(key)
        return json.loads(raw) if raw else None
    except Exception:
        logger.debug("Cache read failed for %s", key, exc_info=True)
        return None


async def cache_set(key: str, value: Any, ttl_seconds: int) -> None:
    client = await _get_client()
    if client is None:
        return
    try:
        await client.setex(key, ttl_seconds, json.dumps(value, default=str))
    except Exception:
        logger.debug("Cache write failed for %s", key, exc_info=True)


async def close_cache() -> None:
    global _client
    if _client is not None:
        try:
            await _client.aclose()
        finally:
            _client = None


def reset_cache_state() -> None:
    """Test hook: forget the memoized client and the unavailable flag."""
    global _client, _unavailable
    _client = None
    _unavailable = False

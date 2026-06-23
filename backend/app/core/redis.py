"""Async Redis with graceful degradation.

If Redis is unreachable, an in-memory fallback keeps the app working in dev
(rate limits, OTP, caches still function within a single process).
"""
from __future__ import annotations

import logging
import time
from typing import Any

from app.core.config import get_settings

log = logging.getLogger("redis")
settings = get_settings()

_client = None
_checked = False


async def get_redis():
    global _client, _checked
    if _checked:
        return _client
    _checked = True
    try:
        import redis.asyncio as aioredis

        c = aioredis.from_url(settings.redis_url, decode_responses=True)
        await c.ping()
        _client = c
        log.info("Connected to Redis.")
    except Exception as e:  # noqa: BLE001
        log.warning("Redis unavailable (%s) — using in-memory fallback.", e)
        _client = None
    return _client


# ---- In-memory fallback store ----
_mem: dict[str, tuple[Any, float | None]] = {}


def _alive(key: str) -> bool:
    item = _mem.get(key)
    if not item:
        return False
    _, exp = item
    if exp is not None and exp < time.time():
        _mem.pop(key, None)
        return False
    return True


async def cache_get(key: str) -> str | None:
    r = await get_redis()
    if r:
        return await r.get(key)
    return _mem[key][0] if _alive(key) else None


async def cache_set(key: str, value: str, ttl: int | None = None) -> None:
    r = await get_redis()
    if r:
        await r.set(key, value, ex=ttl)
    else:
        _mem[key] = (value, time.time() + ttl if ttl else None)


async def incr_with_ttl(key: str, ttl: int) -> int:
    """Increment a counter, setting TTL on first write. Returns the new count."""
    r = await get_redis()
    if r:
        n = await r.incr(key)
        if n == 1:
            await r.expire(key, ttl)
        return int(n)
    n = (int(_mem[key][0]) + 1) if _alive(key) else 1
    exp = _mem[key][1] if _alive(key) else time.time() + ttl
    _mem[key] = (str(n), exp)
    return n

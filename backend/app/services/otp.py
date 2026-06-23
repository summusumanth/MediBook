"""Phone OTP. Stored in Redis (or in-memory fallback) with TTL. Delivery is
stubbed to the console here — swap `_send` for MSG91/Twilio in production.
"""
from __future__ import annotations

import logging
import random

from app.core.config import get_settings
from app.core.redis import cache_get, cache_set

log = logging.getLogger("otp")
settings = get_settings()


async def _send(phone: str, code: str) -> None:
    log.info("[OTP] %s -> %s", phone, code)  # replace with SMS provider


async def send_otp(phone: str) -> None:
    code = "".join(random.choices("0123456789", k=settings.otp_length))
    await cache_set(f"otp:{phone}", code, ttl=settings.otp_ttl_seconds)
    await cache_set(f"otp:tries:{phone}", "0", ttl=settings.otp_ttl_seconds)
    await _send(phone, code)


async def verify_otp(phone: str, code: str) -> bool:
    tries = int(await cache_get(f"otp:tries:{phone}") or 0)
    if tries >= 5:
        return False
    await cache_set(f"otp:tries:{phone}", str(tries + 1), ttl=settings.otp_ttl_seconds)
    expected = await cache_get(f"otp:{phone}")
    return bool(expected and expected == code)

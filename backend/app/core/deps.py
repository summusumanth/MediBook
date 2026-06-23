"""FastAPI dependencies: rate limiting and JWT auth."""
from __future__ import annotations

from fastapi import Depends, Header, HTTPException, Request

from app.core.config import get_settings
from app.core.redis import incr_with_ttl
from app.core.security import decode_token

settings = get_settings()


async def rate_limit(request: Request) -> None:
    ip = request.client.host if request.client else "unknown"
    n = await incr_with_ttl(f"rl:min:{ip}", 60)
    if n > settings.rate_limit_per_min:
        raise HTTPException(429, "Too many requests. Slow down a moment.")


async def book_quota(phone: str) -> None:
    n = await incr_with_ttl(f"rl:book:{phone}", 86400)
    if n > settings.book_attempts_per_day:
        raise HTTPException(429, "Daily booking limit reached for this number.")


async def current_user(authorization: str | None = Header(default=None)) -> dict | None:
    if not authorization or not authorization.lower().startswith("bearer "):
        return None
    return decode_token(authorization.split(" ", 1)[1])


async def require_user(user: dict | None = Depends(current_user)) -> dict:
    """Enforce auth only when AUTH_REQUIRED is true (dev defaults to open)."""
    if not settings.auth_required:
        return user or {"sub": "anonymous", "role": "patient"}
    if not user:
        raise HTTPException(401, "Verify your phone first.")
    return user

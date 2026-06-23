"""Append-only audit logging for bookings and schedule/leave changes."""
from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AuditLog


async def record(
    db: AsyncSession,
    *,
    action: str,
    entity: str,
    entity_id: str | None = None,
    actor: str = "system",
    detail: dict | None = None,
) -> None:
    db.add(
        AuditLog(actor=actor, action=action, entity=entity, entity_id=entity_id, detail=detail or {})
    )
    await db.commit()

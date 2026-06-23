"""Fuzzy entity resolution for direct booking ("Book Dr. Sumanth at Apollo").

Uses rapidfuzz for tolerant name matching. A pg_trgm GIN index on
doctors.full_name (created on startup) keeps DB-side search fast at scale.
"""
from __future__ import annotations

from rapidfuzz import fuzz
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Doctor, Hospital


async def resolve_hospital(db: AsyncSession, query: str, *, city: str | None = None) -> dict | None:
    rows = (await db.execute(select(Hospital).where(Hospital.active.is_(True)))).scalars().all()
    best, best_score = None, 0.0
    for h in rows:
        score = fuzz.partial_ratio(query.lower(), h.name.lower())
        if city and h.branch_name and city.lower() in h.branch_name.lower():
            score += 10
        if score > best_score:
            best, best_score = h, score
    if best and best_score >= 70:
        return {"hospital_id": str(best.id), "name": best.name, "score": best_score}
    return None


async def resolve_doctor(
    db: AsyncSession, query: str, *, hospital_id: str | None = None
) -> dict | None:
    stmt = select(Doctor).options(selectinload(Doctor.hospital)).where(Doctor.active.is_(True))
    rows = (await db.execute(stmt)).scalars().all()
    best, best_score = None, 0.0
    for doc in rows:
        if hospital_id and str(doc.hospital_id) != hospital_id:
            continue
        score = fuzz.partial_ratio(query.lower(), doc.full_name.lower())
        if score > best_score:
            best, best_score = doc, score
    if best and best_score >= 70:
        return {
            "doctor_id": str(best.id),
            "name": best.full_name,
            "hospital_id": str(best.hospital_id),
            "hospital_name": best.hospital.name,
            "score": best_score,
        }
    return None

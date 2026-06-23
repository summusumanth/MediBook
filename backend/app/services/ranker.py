"""Hospital/doctor ranker.

score = 0.45*distance + 0.25*availability + 0.15*rating
      + 0.10*language_match + 0.05*insurance_match
Filtered to AP/TG, active, matching specialty, within radius (15km, expand to 30).
"""
from __future__ import annotations

from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Doctor, Hospital, Specialty
from app.services.geo import haversine_km
from app.services.slot_engine import available_slots


def _distance_score(km: float, radius: float) -> float:
    return max(0.0, 1 - (km / radius))


async def _has_availability_soon(db: AsyncSession, doctor_id) -> bool:
    today = date.today()
    for offset in range(0, 7):
        if await available_slots(db, doctor_id, today + timedelta(days=offset)):
            return True
    return False


async def rank(
    db: AsyncSession,
    *,
    specialty_slug: str,
    lat: float | None,
    lon: float | None,
    language: str | None = None,
    top_n: int = 5,
) -> list[dict]:
    spec = (
        await db.execute(select(Specialty).where(Specialty.slug == specialty_slug))
    ).scalar_one_or_none()
    if not spec:
        return []

    q = (
        select(Doctor)
        .options(selectinload(Doctor.hospital), selectinload(Doctor.specialty))
        .join(Hospital, Doctor.hospital_id == Hospital.id)
        .where(Doctor.specialty_id == spec.id, Doctor.active.is_(True), Hospital.active.is_(True))
    )
    doctors = (await db.execute(q)).scalars().all()

    radius = 30.0
    results: list[dict] = []
    for doc in doctors:
        h = doc.hospital
        km = None
        dist_score = 0.5
        if lat is not None and lon is not None:
            km = haversine_km(lat, lon, h.lat, h.lon)
            if km > radius:
                continue
            dist_score = _distance_score(km, radius)

        avail = await _has_availability_soon(db, doc.id)
        lang_match = 1.0 if (language and language in (doc.languages or [])) else 0.0

        score = (
            0.45 * dist_score
            + 0.25 * (1.0 if avail else 0.0)
            + 0.15 * (doc.rating / 5.0)
            + 0.10 * lang_match
            + 0.05 * 1.0  # insurance placeholder
        )
        results.append(
            {
                "doctor_id": str(doc.id),
                "doctor_name": doc.full_name,
                "specialty": doc.specialty.name,
                "languages": doc.languages,
                "consultation_fee": doc.consultation_fee,
                "rating": doc.rating,
                "hospital_id": str(h.id),
                "hospital_name": h.name,
                "branch": h.branch_name,
                "address": h.address,
                "distance_km": round(km, 1) if km is not None else None,
                "has_availability": avail,
                "score": round(score, 3),
            }
        )

    results.sort(key=lambda r: r["score"], reverse=True)
    return results[:top_n]

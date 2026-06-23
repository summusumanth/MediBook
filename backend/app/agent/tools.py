"""Tools exposed to the deep agent and its sub-agents.

Each tool opens its own AsyncSession so it is self-contained inside the agent
loop. Booking/cancel/reschedule remain deterministic — correctness is enforced
by the DB layer they call, not by the LLM.
"""
from __future__ import annotations

import uuid
from datetime import date as date_cls
from datetime import datetime

from langchain_core.tools import tool

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.services import booking as booking_svc
from app.services.geo import resolve_city
from app.services.ranker import rank
from app.services.slot_engine import available_slots
from app.services.specialty import map_specialty

settings = get_settings()


@tool
async def classify_specialty(problem: str) -> dict:
    """Map a free-text medical problem to a specialty slug and urgency level."""
    slug, urgency = map_specialty(problem)
    return {"specialty": slug, "urgency": urgency}


@tool
async def find_doctors(
    problem: str = "",
    specialty: str = "",
    city: str = "",
    language: str = "",
) -> list[dict]:
    """Find and rank doctors for a problem or specialty near a city.

    Provide either `problem` (free text) or `specialty` (slug). `city` should be
    an AP/Telangana city name. Returns ranked doctor cards with hospital, fee,
    rating, distance and availability.
    """
    if specialty:
        slug = specialty
    elif problem:
        slug, _ = map_specialty(problem)
    else:
        return []
    geo = resolve_city(city) if city else None
    lat, lon = geo if geo else (None, None)
    async with SessionLocal() as db:
        return await rank(db, specialty_slug=slug, lat=lat, lon=lon, language=language or None)


@tool
async def get_slots(doctor_id: str, date: str) -> list[dict]:
    """Get available appointment slots for a doctor on a date (YYYY-MM-DD)."""
    try:
        did = uuid.UUID(doctor_id)
        d = date_cls.fromisoformat(date)
    except ValueError:
        return [{"error": "doctor_id must be a UUID and date must be YYYY-MM-DD"}]
    async with SessionLocal() as db:
        return await available_slots(db, did, d)


@tool
async def book_appointment(
    doctor_id: str,
    slot_start: str,
    patient_name: str,
    patient_phone: str,
    patient_age: int | None = None,
    patient_gender: str = "",
    patient_email: str = "",
) -> dict:
    """Book a confirmed appointment. slot_start is an ISO datetime returned by
    get_slots. This is transactional and idempotent at the database level.
    """
    try:
        did = uuid.UUID(doctor_id)
        when = datetime.fromisoformat(slot_start)
    except ValueError:
        return {"error": "doctor_id must be a UUID and slot_start an ISO datetime"}
    patient = {
        "name": patient_name,
        "phone": patient_phone,
        "age": patient_age,
        "gender": patient_gender or None,
        "email": patient_email or None,
    }
    async with SessionLocal() as db:
        try:
            appt = await booking_svc.book(db, doctor_id=did, slot_start=when, patient=patient)
        except booking_svc.SlotTaken as e:
            return {"status": "conflict", "message": str(e)}
        except booking_svc.BookingError as e:
            return {"status": "error", "message": str(e)}
        from app.services.notify import notify_booking

        await notify_booking(db, appt)
        return {
            "status": "confirmed",
            "confirmation_code": appt.confirmation_code,
            "slot_start": appt.slot_start.isoformat(),
        }


@tool
async def cancel_appointment(confirmation_code: str) -> dict:
    """Cancel an appointment by its confirmation code (e.g. APT-AB12CD)."""
    async with SessionLocal() as db:
        try:
            appt = await booking_svc.cancel(db, confirmation_code)
        except booking_svc.BookingError as e:
            return {"status": "error", "message": str(e)}
        return {"status": "cancelled", "confirmation_code": appt.confirmation_code}


@tool
async def reschedule_appointment(confirmation_code: str, new_slot_start: str) -> dict:
    """Move an existing appointment to a new ISO datetime slot."""
    try:
        when = datetime.fromisoformat(new_slot_start)
    except ValueError:
        return {"error": "new_slot_start must be an ISO datetime"}
    async with SessionLocal() as db:
        try:
            appt = await booking_svc.reschedule(db, confirmation_code, when)
        except booking_svc.SlotTaken as e:
            return {"status": "conflict", "message": str(e)}
        except booking_svc.BookingError as e:
            return {"status": "error", "message": str(e)}
        return {"status": "rescheduled", "slot_start": appt.slot_start.isoformat()}


@tool
async def web_search(query: str) -> dict:
    """Search the web for factual info (e.g. a doctor's reputation, procedure
    stats). Returns snippets with source URLs plus a disclaimer. Results are
    cached 24h. Never use this for slot/availability data.
    """
    if not settings.search_enabled:
        return {"results": [], "error": "web search is not configured (TAVILY_API_KEY missing)"}

    import json

    from app.core.redis import cache_get, cache_set

    key = f"search:{query.lower().strip()}"
    cached = await cache_get(key)
    if cached:
        return json.loads(cached)

    from tavily import TavilyClient

    client = TavilyClient(api_key=settings.tavily_api_key)
    res = client.search(query, max_results=5)
    out = {
        "results": [
            {"title": r.get("title"), "url": r.get("url"), "content": r.get("content")}
            for r in res.get("results", [])
        ],
        "disclaimer": "Informational only, sourced from the web — verify with the hospital directly.",
    }
    await cache_set(key, json.dumps(out), ttl=86400)
    return out


@tool
async def resolve_booking_target(
    doctor_query: str = "", hospital_query: str = "", city: str = ""
) -> dict:
    """Resolve free-text hospital/doctor names to IDs for direct booking
    (e.g. 'Book Dr. Sumanth at Apollo'). Returns matched doctor_id/hospital_id.
    """
    from app.services.entities import resolve_doctor, resolve_hospital

    async with SessionLocal() as db:
        hospital = await resolve_hospital(db, hospital_query, city=city) if hospital_query else None
        hid = hospital["hospital_id"] if hospital else None
        doctor = await resolve_doctor(db, doctor_query, hospital_id=hid) if doctor_query else None
        return {"hospital": hospital, "doctor": doctor}


DISCOVERY_TOOLS = [classify_specialty, find_doctors, resolve_booking_target]
BOOKING_TOOLS = [get_slots, book_appointment]
MANAGE_TOOLS = [cancel_appointment, reschedule_appointment]
RESEARCH_TOOLS = [web_search]
ALL_TOOLS = DISCOVERY_TOOLS + BOOKING_TOOLS + MANAGE_TOOLS + RESEARCH_TOOLS

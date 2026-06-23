from __future__ import annotations

import uuid
from datetime import date as date_cls
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.core.deps import book_quota, rate_limit
from app.schemas import (
    AppointmentOut,
    BookRequest,
    SearchRequest,
    SearchResponse,
    SessionOut,
    SlotResponse,
)
from app.services import booking as booking_svc
from app.services.geo import resolve_city
from app.services.ranker import rank
from app.services.slot_engine import available_slots
from app.services.specialty import map_specialty

router = APIRouter(prefix="/api/v1", dependencies=[Depends(rate_limit)])


@router.get("/health")
async def health():
    return {"status": "ok"}


@router.post("/sessions", response_model=SessionOut)
async def create_session():
    sid = uuid.uuid4().hex
    return SessionOut(session_id=sid, thread_id=sid)


@router.post("/search", response_model=SearchResponse)
async def search(req: SearchRequest, db: AsyncSession = Depends(get_db)):
    if not req.specialty and not req.problem:
        raise HTTPException(400, "Provide a problem description or a specialty.")
    if req.specialty:
        specialty, urgency = req.specialty, "routine"
    else:
        specialty, urgency = map_specialty(req.problem or "")

    geo = resolve_city(req.city)
    lat, lon = (geo if geo else (None, None))
    results = await rank(db, specialty_slug=specialty, lat=lat, lon=lon, language=req.language)
    return SearchResponse(specialty=specialty, urgency=urgency, results=results)


@router.get("/doctors/{doctor_id}/slots", response_model=SlotResponse)
async def slots(doctor_id: str, date: str = Query(...), db: AsyncSession = Depends(get_db)):
    try:
        d = date_cls.fromisoformat(date)
        did = uuid.UUID(doctor_id)
    except ValueError:
        raise HTTPException(400, "Bad doctor_id or date (YYYY-MM-DD).")
    free = await available_slots(db, did, d)
    return SlotResponse(doctor_id=doctor_id, date=date, slots=free)


@router.post("/appointments", response_model=AppointmentOut)
async def create_appointment(req: BookRequest, db: AsyncSession = Depends(get_db)):
    try:
        did = uuid.UUID(req.doctor_id)
    except ValueError:
        raise HTTPException(400, "Bad doctor_id.")
    await book_quota(req.patient.phone)
    try:
        appt = await booking_svc.book(
            db,
            doctor_id=did,
            slot_start=req.slot_start,
            patient=req.patient.model_dump(),
            client_request_id=req.client_request_id,
        )
    except booking_svc.SlotTaken as e:
        raise HTTPException(409, str(e))
    except booking_svc.BookingError as e:
        raise HTTPException(400, str(e))

    from app.services.notify import notify_booking

    await notify_booking(db, appt)
    return AppointmentOut(
        confirmation_code=appt.confirmation_code,
        doctor_id=str(appt.doctor_id),
        hospital_id=str(appt.hospital_id),
        slot_start=appt.slot_start,
        status=appt.status,
    )


@router.post("/appointments/{code}/cancel", response_model=AppointmentOut)
async def cancel_appointment(code: str, db: AsyncSession = Depends(get_db)):
    try:
        appt = await booking_svc.cancel(db, code)
    except booking_svc.BookingError as e:
        raise HTTPException(404, str(e))
    return AppointmentOut(
        confirmation_code=appt.confirmation_code,
        doctor_id=str(appt.doctor_id),
        hospital_id=str(appt.hospital_id),
        slot_start=appt.slot_start,
        status=appt.status,
    )


@router.post("/appointments/{code}/reschedule", response_model=AppointmentOut)
async def reschedule_appointment(
    code: str, new_slot: datetime, db: AsyncSession = Depends(get_db)
):
    try:
        appt = await booking_svc.reschedule(db, code, new_slot)
    except booking_svc.SlotTaken as e:
        raise HTTPException(409, str(e))
    except booking_svc.BookingError as e:
        raise HTTPException(404, str(e))
    return AppointmentOut(
        confirmation_code=appt.confirmation_code,
        doctor_id=str(appt.doctor_id),
        hospital_id=str(appt.hospital_id),
        slot_start=appt.slot_start,
        status=appt.status,
    )

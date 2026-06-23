"""Booking transactions. Correctness is enforced at the DB level (unique
partial index on active doctor+slot), consistent with the deepagents
'enforce boundaries at the tool level' model — the LLM cannot bypass this.
"""
from __future__ import annotations

import random
import string
from datetime import date as date_cls
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Appointment, Doctor
from app.core.security import encrypt_patient
from app.services.slot_engine import IST, available_slots


class BookingError(Exception):
    pass


class SlotTaken(BookingError):
    pass


def _code() -> str:
    return "APT-" + "".join(random.choices(string.ascii_uppercase + string.digits, k=6))


async def _slot_is_free(db: AsyncSession, doctor_id, slot_start: datetime) -> bool:
    d = slot_start.astimezone(IST).date()
    return any(s["slot_start"] == slot_start.isoformat() for s in await available_slots(db, doctor_id, d))


async def book(
    db: AsyncSession,
    *,
    doctor_id,
    slot_start: datetime,
    patient: dict,
    client_request_id: str | None = None,
) -> Appointment:
    # Idempotency: replay the same request returns the same appointment.
    if client_request_id:
        existing = (
            await db.execute(
                select(Appointment).where(Appointment.client_request_id == client_request_id)
            )
        ).scalar_one_or_none()
        if existing:
            return existing

    doctor = await db.get(Doctor, doctor_id)
    if not doctor or not doctor.active:
        raise BookingError("Doctor not available.")

    if not await _slot_is_free(db, doctor_id, slot_start):
        raise SlotTaken("That slot is no longer available.")

    appt = Appointment(
        confirmation_code=_code(),
        patient_snapshot=encrypt_patient(patient),
        doctor_id=doctor_id,
        hospital_id=doctor.hospital_id,
        slot_start=slot_start,
        status="confirmed",
        client_request_id=client_request_id,
    )
    db.add(appt)
    try:
        await db.commit()
    except IntegrityError as e:
        await db.rollback()
        # Unique partial index fired: another request grabbed the slot first.
        raise SlotTaken("That slot was just booked by someone else.") from e
    await db.refresh(appt)
    from app.services.audit import record

    await record(db, action="book", entity="appointment", entity_id=appt.confirmation_code,
                 detail={"doctor_id": str(doctor_id), "slot": slot_start.isoformat()})
    return appt


async def cancel(db: AsyncSession, confirmation_code: str) -> Appointment:
    appt = (
        await db.execute(
            select(Appointment).where(Appointment.confirmation_code == confirmation_code)
        )
    ).scalar_one_or_none()
    if not appt:
        raise BookingError("No appointment found with that code.")
    appt.status = "cancelled"
    await db.commit()
    await db.refresh(appt)
    from app.services.audit import record

    await record(db, action="cancel", entity="appointment", entity_id=confirmation_code)
    return appt


async def reschedule(db: AsyncSession, confirmation_code: str, new_slot: datetime) -> Appointment:
    appt = (
        await db.execute(
            select(Appointment).where(Appointment.confirmation_code == confirmation_code)
        )
    ).scalar_one_or_none()
    if not appt:
        raise BookingError("No appointment found with that code.")
    if not await _slot_is_free(db, appt.doctor_id, new_slot):
        raise SlotTaken("The new slot is not available.")
    appt.slot_start = new_slot
    appt.status = "confirmed"
    await db.commit()
    await db.refresh(appt)
    from app.services.audit import record

    await record(db, action="reschedule", entity="appointment", entity_id=confirmation_code,
                 detail={"slot": new_slot.isoformat()})
    return appt

"""Slot engine — the single source of truth for availability.

slots(doctor, date) = base_schedule
                      - hospital_holidays
                      - doctor_leaves
                      - existing_appointments
All times in Asia/Kolkata.
"""
from __future__ import annotations

from datetime import date as date_cls
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    Appointment,
    Doctor,
    DoctorLeave,
    DoctorSchedule,
    HospitalHoliday,
    ManualBlock,
)

IST = ZoneInfo("Asia/Kolkata")


async def _on_leave(db: AsyncSession, doctor_id, d: date_cls) -> bool:
    q = select(DoctorLeave).where(
        DoctorLeave.doctor_id == doctor_id,
        DoctorLeave.from_date <= d,
        DoctorLeave.to_date >= d,
    )
    return (await db.execute(q)).first() is not None


async def _is_holiday(db: AsyncSession, hospital_id, d: date_cls) -> bool:
    q = select(HospitalHoliday).where(
        HospitalHoliday.hospital_id == hospital_id,
        HospitalHoliday.from_date <= d,
        HospitalHoliday.to_date >= d,
    )
    return (await db.execute(q)).first() is not None


async def available_slots(db: AsyncSession, doctor_id, d: date_cls) -> list[dict]:
    doctor = await db.get(Doctor, doctor_id)
    if not doctor or not doctor.active:
        return []

    if await _is_holiday(db, doctor.hospital_id, d) or await _on_leave(db, doctor_id, d):
        return []

    weekday = d.weekday()  # Mon=0
    sched = (
        await db.execute(
            select(DoctorSchedule).where(
                DoctorSchedule.doctor_id == doctor_id,
                DoctorSchedule.weekday == weekday,
            )
        )
    ).scalars().all()
    if not sched:
        return []

    # Existing live bookings for that day.
    day_start = datetime(d.year, d.month, d.day, 0, 0, tzinfo=IST)
    day_end = day_start + timedelta(days=1)
    booked = {
        a.slot_start
        for a in (
            await db.execute(
                select(Appointment).where(
                    Appointment.doctor_id == doctor_id,
                    Appointment.slot_start >= day_start,
                    Appointment.slot_start < day_end,
                    Appointment.status != "cancelled",
                )
            )
        ).scalars()
    }

    # Manual blocks (admin-placed) for this doctor/hospital on the day.
    blocks = (
        await db.execute(
            select(ManualBlock).where(
                ManualBlock.block_date == d,
                (ManualBlock.doctor_id == doctor_id) | (ManualBlock.hospital_id == doctor.hospital_id),
            )
        )
    ).scalars().all()

    def _blocked(t: datetime) -> bool:
        return any(
            datetime.combine(d, b.start_time, tzinfo=IST) <= t < datetime.combine(d, b.end_time, tzinfo=IST)
            for b in blocks
        )

    now = datetime.now(IST)
    slots: list[dict] = []
    for block in sched:
        cursor = datetime.combine(d, block.start_time, tzinfo=IST)
        end = datetime.combine(d, block.end_time, tzinfo=IST)
        step = timedelta(minutes=block.slot_duration_min)
        while cursor + step <= end:
            if cursor > now and cursor not in booked and not _blocked(cursor):
                slots.append(
                    {
                        "slot_start": cursor.isoformat(),
                        "label": cursor.strftime("%I:%M %p"),
                        "duration_min": block.slot_duration_min,
                    }
                )
            cursor += step
    return slots

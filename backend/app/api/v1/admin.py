"""Minimal hospital-admin operations (v1). In production, guard every route
with require_user + an 'admin' role check; left open here for local testing.
"""
from __future__ import annotations

import uuid
from datetime import date as date_cls
from datetime import datetime, time

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.session import get_db
from app.models import (
    Appointment,
    Doctor,
    DoctorLeave,
    HospitalHoliday,
    ManualBlock,
)
from app.services import audit

router = APIRouter(prefix="/api/v1/admin")


class LeaveIn(BaseModel):
    doctor_id: str
    from_date: date_cls
    to_date: date_cls
    reason: str | None = None


class HolidayIn(BaseModel):
    hospital_id: str
    from_date: date_cls
    to_date: date_cls
    reason: str | None = None


class BlockIn(BaseModel):
    hospital_id: str
    doctor_id: str | None = None
    block_date: date_cls
    start_time: time
    end_time: time
    reason: str | None = None


@router.get("/doctors")
async def list_doctors(db: AsyncSession = Depends(get_db)):
    rows = (
        await db.execute(select(Doctor).options(selectinload(Doctor.hospital), selectinload(Doctor.specialty)))
    ).scalars().all()
    return [
        {
            "doctor_id": str(d.id),
            "name": d.full_name,
            "specialty": d.specialty.name,
            "hospital": d.hospital.name,
            "active": d.active,
        }
        for d in rows
    ]


@router.post("/leaves")
async def add_leave(body: LeaveIn, db: AsyncSession = Depends(get_db)):
    db.add(DoctorLeave(doctor_id=uuid.UUID(body.doctor_id), from_date=body.from_date,
                       to_date=body.to_date, reason=body.reason))
    await db.commit()
    await audit.record(db, action="leave_add", entity="doctor", entity_id=body.doctor_id, actor="admin")
    return {"ok": True}


@router.post("/holidays")
async def add_holiday(body: HolidayIn, db: AsyncSession = Depends(get_db)):
    db.add(HospitalHoliday(hospital_id=uuid.UUID(body.hospital_id), from_date=body.from_date,
                           to_date=body.to_date, reason=body.reason))
    await db.commit()
    await audit.record(db, action="holiday_add", entity="hospital", entity_id=body.hospital_id, actor="admin")
    return {"ok": True}


@router.post("/blocks")
async def add_block(body: BlockIn, db: AsyncSession = Depends(get_db)):
    db.add(ManualBlock(hospital_id=uuid.UUID(body.hospital_id),
                       doctor_id=uuid.UUID(body.doctor_id) if body.doctor_id else None,
                       block_date=body.block_date, start_time=body.start_time,
                       end_time=body.end_time, reason=body.reason))
    await db.commit()
    await audit.record(db, action="block_add", entity="doctor", entity_id=body.doctor_id, actor="admin")
    return {"ok": True}


@router.get("/appointments/today")
async def todays_appointments(db: AsyncSession = Depends(get_db)):
    today = date_cls.today()
    start = datetime(today.year, today.month, today.day)
    end = datetime(today.year, today.month, today.day, 23, 59, 59)
    rows = (
        await db.execute(
            select(Appointment).where(Appointment.slot_start >= start, Appointment.slot_start <= end)
        )
    ).scalars().all()
    return [
        {
            "confirmation_code": a.confirmation_code,
            "doctor_id": str(a.doctor_id),
            "slot_start": a.slot_start.isoformat(),
            "status": a.status,
        }
        for a in rows
    ]


@router.post("/appointments/{code}/status")
async def set_status(code: str, status: str, db: AsyncSession = Depends(get_db)):
    if status not in {"completed", "no_show", "confirmed", "cancelled"}:
        raise HTTPException(400, "Invalid status.")
    appt = (
        await db.execute(select(Appointment).where(Appointment.confirmation_code == code))
    ).scalar_one_or_none()
    if not appt:
        raise HTTPException(404, "Not found.")
    appt.status = status
    await db.commit()
    await audit.record(db, action="status_change", entity="appointment", entity_id=code,
                       actor="admin", detail={"status": status})
    return {"ok": True, "status": status}

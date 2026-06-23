"""Notification service.

Provider interface + retry with exponential backoff + .ics calendar invite.
Delivery is STUBBED to logs in this build; implement `_PROVIDERS` for MSG91/
Twilio (SMS), SendGrid/SES (email), and WhatsApp Business to go live. The
retry/queue scaffolding and recipient fan-out are real.
"""
from __future__ import annotations

import asyncio
import logging
from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Appointment, Doctor, Notification
from app.services.slot_engine import IST

log = logging.getLogger("notify")


async def _console_send(channel: str, recipient_type: str, payload: dict) -> bool:
    log.info("[NOTIFY:%s->%s] %s", channel, recipient_type, payload.get("summary"))
    return True


# Swap these for real provider coroutines (must return True on success).
_PROVIDERS = {"sms": _console_send, "email": _console_send, "whatsapp": _console_send}


async def _deliver_with_retry(channel: str, recipient_type: str, payload: dict, attempts: int = 3) -> str:
    send = _PROVIDERS.get(channel, _console_send)
    for i in range(attempts):
        try:
            if await send(channel, recipient_type, payload):
                return "sent"
        except Exception as e:  # noqa: BLE001
            log.warning("notify attempt %d failed: %s", i + 1, e)
        await asyncio.sleep(2 ** i)  # 1s, 2s, 4s backoff
    return "failed"


def build_ics(appt: Appointment, doctor_name: str) -> str:
    start = appt.slot_start.astimezone(IST)
    end = start + timedelta(minutes=20)
    fmt = "%Y%m%dT%H%M%S"
    return (
        "BEGIN:VCALENDAR\nVERSION:2.0\nPRODID:-//MediBook//EN\nBEGIN:VEVENT\n"
        f"UID:{appt.confirmation_code}@medibook\n"
        f"DTSTART;TZID=Asia/Kolkata:{start.strftime(fmt)}\n"
        f"DTEND;TZID=Asia/Kolkata:{end.strftime(fmt)}\n"
        f"SUMMARY:Appointment with Dr. {doctor_name}\n"
        f"DESCRIPTION:Confirmation {appt.confirmation_code}\nEND:VEVENT\nEND:VCALENDAR\n"
    )


async def notify_booking(db: AsyncSession, appt: Appointment) -> None:
    doctor = await db.get(Doctor, appt.doctor_id)
    name = doctor.full_name if doctor else "?"
    summary = f"Appointment {appt.confirmation_code} confirmed with Dr. {name} at {appt.slot_start.isoformat()}"
    ics = build_ics(appt, name)
    targets = [("sms", "patient"), ("email", "patient"), ("email", "doctor"), ("email", "admin")]
    for channel, who in targets:
        payload = {"summary": summary, "code": appt.confirmation_code}
        if who == "patient" and channel == "email":
            payload["ics"] = ics
        status = await _deliver_with_retry(channel, who, payload)
        db.add(Notification(appointment_id=appt.id, channel=channel, recipient_type=who,
                            status=status, payload={"summary": summary, "code": appt.confirmation_code}))
    await db.commit()

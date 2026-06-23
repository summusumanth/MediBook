"""Deterministic emergency guard. This runs BEFORE the deep agent — emergency
detection is never left to LLM discretion, per the no-diagnosis safety policy.
"""
from __future__ import annotations

from app.services.specialty import is_emergency

EMERGENCY_MESSAGE = (
    "This may be a medical emergency. Please call 108 (ambulance) or go to the "
    "nearest emergency room right away. I can't book an appointment for an "
    "emergency — getting immediate in-person care matters most now."
)


def check(text: str) -> str | None:
    """Return an emergency message if the text trips the guard, else None."""
    return EMERGENCY_MESSAGE if is_emergency(text) else None

"""JWT auth + PII field encryption.

PII (phone, address, email) is encrypted at rest with Fernet. If
PII_ENCRYPTION_KEY is unset a key is generated at process start — fine for dev,
but set a stable key in prod or stored ciphertext won't decrypt after a restart.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

import jwt
from cryptography.fernet import Fernet, InvalidToken

from app.core.config import get_settings

log = logging.getLogger("security")
settings = get_settings()

_key = settings.pii_encryption_key.encode() if settings.pii_encryption_key else Fernet.generate_key()
if not settings.pii_encryption_key:
    log.warning("PII_ENCRYPTION_KEY not set — using an ephemeral key (dev only).")
_fernet = Fernet(_key)


# ---- PII encryption ----
def encrypt(value: str | None) -> str | None:
    if value is None:
        return None
    return _fernet.encrypt(value.encode()).decode()


def decrypt(token: str | None) -> str | None:
    if token is None:
        return None
    try:
        return _fernet.decrypt(token.encode()).decode()
    except (InvalidToken, ValueError):
        return token  # tolerate legacy plaintext


def encrypt_patient(patient: dict) -> dict:
    out = dict(patient)
    for field in ("phone", "email", "address"):
        if out.get(field):
            out[field] = encrypt(out[field])
    return out


def decrypt_patient(patient: dict) -> dict:
    out = dict(patient)
    for field in ("phone", "email", "address"):
        if out.get(field):
            out[field] = decrypt(out[field])
    return out


# ---- JWT ----
def create_token(subject: str, role: str = "patient") -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": subject,
        "role": role,
        "iat": now,
        "exp": now + timedelta(minutes=settings.jwt_ttl_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_token(token: str) -> dict | None:
    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except jwt.PyJWTError:
        return None

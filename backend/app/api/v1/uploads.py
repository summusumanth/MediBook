"""Patient report upload. Size-capped; AV scan is stubbed (wire ClamAV in prod).
Files are stored under UPLOAD_DIR and served back by an opaque token path.
"""
from __future__ import annotations

import logging
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile

from app.core.config import get_settings
from app.core.deps import rate_limit

log = logging.getLogger("uploads")
settings = get_settings()
router = APIRouter(prefix="/api/v1/uploads", dependencies=[Depends(rate_limit)])

ALLOWED = {".pdf", ".png", ".jpg", ".jpeg"}


async def _av_scan_ok(_: bytes) -> bool:
    return True  # stub — integrate ClamAV / VirusTotal here


@router.post("/reports")
async def upload_report(file: UploadFile):
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED:
        raise HTTPException(400, f"Unsupported type {ext}. Allowed: {', '.join(sorted(ALLOWED))}")

    data = await file.read()
    if len(data) > settings.upload_max_mb * 1024 * 1024:
        raise HTTPException(413, f"File exceeds {settings.upload_max_mb} MB.")
    if not await _av_scan_ok(data):
        raise HTTPException(422, "File failed virus scan.")

    Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
    token = uuid.uuid4().hex
    dest = Path(settings.upload_dir) / f"{token}{ext}"
    dest.write_bytes(data)
    log.info("stored report %s (%d bytes)", token, len(data))
    return {"token": token, "url": f"/api/v1/uploads/reports/{token}{ext}", "size": len(data)}

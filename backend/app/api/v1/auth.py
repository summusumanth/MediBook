from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.core.deps import rate_limit
from app.core.security import create_token
from app.services.otp import send_otp, verify_otp

router = APIRouter(prefix="/api/v1/otp", dependencies=[Depends(rate_limit)])


class OtpSend(BaseModel):
    phone: str


class OtpVerify(BaseModel):
    phone: str
    code: str


@router.post("/send")
async def otp_send(body: OtpSend):
    if len(body.phone) < 8:
        raise HTTPException(400, "Enter a valid phone number.")
    await send_otp(body.phone)
    return {"sent": True}


@router.post("/verify")
async def otp_verify(body: OtpVerify):
    if not await verify_otp(body.phone, body.code):
        raise HTTPException(401, "Invalid or expired code.")
    return {"verified": True, "token": create_token(body.phone, role="patient")}

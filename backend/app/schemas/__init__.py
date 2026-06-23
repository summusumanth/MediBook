from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class SearchRequest(BaseModel):
    problem: str | None = None
    specialty: str | None = None  # slug; if omitted, derived from problem
    city: str | None = None
    language: str | None = None


class DoctorCard(BaseModel):
    doctor_id: str
    doctor_name: str
    specialty: str
    languages: list[str]
    consultation_fee: int
    rating: float
    hospital_id: str
    hospital_name: str
    branch: str | None
    address: str
    distance_km: float | None
    has_availability: bool
    score: float


class SearchResponse(BaseModel):
    specialty: str
    urgency: str
    results: list[DoctorCard]


class Slot(BaseModel):
    slot_start: str
    label: str
    duration_min: int


class SlotResponse(BaseModel):
    doctor_id: str
    date: str
    slots: list[Slot]


class Patient(BaseModel):
    name: str
    age: int | None = None
    gender: str | None = None
    phone: str
    email: str | None = None


class BookRequest(BaseModel):
    doctor_id: str
    slot_start: datetime
    patient: Patient
    client_request_id: str | None = Field(default=None)


class AppointmentOut(BaseModel):
    confirmation_code: str
    doctor_id: str
    hospital_id: str
    slot_start: datetime
    status: str


class SessionOut(BaseModel):
    session_id: str
    thread_id: str

"""Idempotent seed: runs on startup if the DB is empty. Gives you real-ish
AP & Telangana hospitals/doctors to test against immediately.
"""
from __future__ import annotations

from datetime import date, time, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    City,
    Doctor,
    DoctorLeave,
    DoctorSchedule,
    Hospital,
    HospitalHoliday,
    Specialty,
    State,
)
from app.services.geo import CITY_CENTROIDS

SPECIALTIES = [
    ("Cardiology", "cardiology"),
    ("Neurology", "neurology"),
    ("Orthopedics", "orthopedics"),
    ("ENT", "ent"),
    ("Dermatology", "dermatology"),
    ("Pediatrics", "pediatrics"),
    ("Gynecology", "gynecology"),
    ("Gastroenterology", "gastroenterology"),
    ("Pulmonology", "pulmonology"),
    ("Ophthalmology", "ophthalmology"),
    ("Dentistry", "dentistry"),
    ("General Medicine", "general medicine"),
]

# city -> state
CITIES = {
    "Hyderabad": "TG", "Secunderabad": "TG", "Warangal": "TG", "Karimnagar": "TG",
    "Nizamabad": "TG", "Visakhapatnam": "AP", "Vijayawada": "AP", "Guntur": "AP",
    "Nellore": "AP", "Tirupati": "AP", "Kakinada": "AP", "Rajahmundry": "AP",
}

# hospital_name, city, lat_offset, lon_offset (around centroid), type
HOSPITALS = [
    ("Apollo Hospitals", "Hyderabad", 0.01, 0.01, "private"),
    ("KIMS Hospitals", "Hyderabad", -0.02, 0.015, "private"),
    ("Yashoda Hospitals", "Hyderabad", 0.02, -0.01, "private"),
    ("Care Hospitals", "Secunderabad", 0.0, 0.0, "private"),
    ("MGM Hospital", "Warangal", 0.0, 0.0, "govt"),
    ("Seven Hills Hospital", "Visakhapatnam", 0.0, 0.0, "private"),
    ("Andhra Hospitals", "Vijayawada", 0.0, 0.0, "private"),
    ("Government General Hospital", "Guntur", 0.0, 0.0, "govt"),
    ("SVIMS", "Tirupati", 0.0, 0.0, "govt"),
]

# (full_name, specialty_slug, hospital_name, fee, rating, languages)
DOCTORS = [
    ("Sumanth Reddy", "cardiology", "Apollo Hospitals", 800, 4.7, ["te", "en"]),
    ("Priya Sharma", "neurology", "Apollo Hospitals", 900, 4.6, ["te", "en", "hi"]),
    ("Ravi Kumar", "orthopedics", "KIMS Hospitals", 600, 4.5, ["te", "en"]),
    ("Anjali Rao", "dermatology", "KIMS Hospitals", 500, 4.8, ["te", "en"]),
    ("Suresh Babu", "general medicine", "Yashoda Hospitals", 400, 4.3, ["te", "en"]),
    ("Lakshmi Devi", "gynecology", "Yashoda Hospitals", 700, 4.6, ["te", "en", "hi"]),
    ("Venkat Rao", "pulmonology", "Care Hospitals", 650, 4.4, ["te", "en"]),
    ("Mohan Das", "ent", "MGM Hospital", 300, 4.1, ["te", "hi"]),
    ("Geetha Krishnan", "pediatrics", "Seven Hills Hospital", 550, 4.7, ["te", "en"]),
    ("Naveen Chandra", "gastroenterology", "Andhra Hospitals", 700, 4.5, ["te", "en"]),
    ("Padma Latha", "ophthalmology", "Government General Hospital", 250, 4.2, ["te"]),
    ("Kiran Mehta", "cardiology", "SVIMS", 500, 4.4, ["te", "en", "hi"]),
]


async def seed_if_empty(db: AsyncSession) -> None:
    count = (await db.execute(select(func.count(State.code)))).scalar_one()
    if count:
        return

    db.add_all([State(code="AP", name="Andhra Pradesh"), State(code="TG", name="Telangana")])
    await db.flush()

    city_map: dict[str, City] = {}
    for name, state_code in CITIES.items():
        lat, lon = CITY_CENTROIDS[name]
        c = City(name=name, state_code=state_code, lat=lat, lon=lon)
        db.add(c)
        city_map[name] = c
    await db.flush()

    spec_map: dict[str, Specialty] = {}
    for name, slug in SPECIALTIES:
        s = Specialty(name=name, slug=slug)
        db.add(s)
        spec_map[slug] = s
    await db.flush()

    hosp_map: dict[str, Hospital] = {}
    for name, city, dlat, dlon, htype in HOSPITALS:
        c = city_map[city]
        h = Hospital(
            name=name,
            branch_name=city,
            city_id=c.id,
            address=f"{name}, {city}",
            lat=c.lat + dlat,
            lon=c.lon + dlon,
            phone="040-00000000",
            admin_email=f"admin@{name.split()[0].lower()}.example",
            type=htype,
            active=True,
        )
        db.add(h)
        hosp_map[name] = h
    await db.flush()

    doctors: list[Doctor] = []
    for full_name, slug, hosp_name, fee, rating, langs in DOCTORS:
        doc = Doctor(
            hospital_id=hosp_map[hosp_name].id,
            specialty_id=spec_map[slug].id,
            full_name=full_name,
            languages=langs,
            consultation_fee=fee,
            rating=rating,
            active=True,
        )
        db.add(doc)
        doctors.append(doc)
    await db.flush()

    # Schedules: Mon–Sat, two blocks (morning + evening), 20-min slots.
    for doc in doctors:
        for weekday in range(0, 6):  # Mon..Sat
            db.add(DoctorSchedule(doctor_id=doc.id, weekday=weekday,
                                  start_time=time(9, 0), end_time=time(12, 0), slot_duration_min=20))
            db.add(DoctorSchedule(doctor_id=doc.id, weekday=weekday,
                                  start_time=time(17, 0), end_time=time(20, 0), slot_duration_min=20))

    # A sample leave + holiday so the slot engine has something to subtract.
    next_sun = date.today() + timedelta(days=(6 - date.today().weekday()) % 7)
    db.add(DoctorLeave(doctor_id=doctors[0].id, from_date=next_sun, to_date=next_sun, reason="Conference"))
    db.add(HospitalHoliday(hospital_id=hosp_map["MGM Hospital"].id,
                           from_date=next_sun, to_date=next_sun, reason="Maintenance"))

    await db.commit()

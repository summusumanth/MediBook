"""Lightweight geo. Real street geocoding (Mapbox/Google/OSM) is pluggable here;
for the MVP we resolve to city centroids and compute great-circle distance.
"""
from __future__ import annotations

import math

# Approximate centroids for major AP & Telangana cities.
CITY_CENTROIDS: dict[str, tuple[float, float]] = {
    "Hyderabad": (17.3850, 78.4867),
    "Secunderabad": (17.4399, 78.4983),
    "Warangal": (17.9784, 79.6000),
    "Karimnagar": (18.4386, 79.1288),
    "Nizamabad": (18.6725, 78.0941),
    "Visakhapatnam": (17.6868, 83.2185),
    "Vijayawada": (16.5062, 80.6480),
    "Guntur": (16.3067, 80.4365),
    "Nellore": (14.4426, 79.9865),
    "Tirupati": (13.6288, 79.4192),
    "Kakinada": (16.9891, 82.2475),
    "Rajahmundry": (17.0005, 81.8040),
}


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlambda / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def resolve_city(city: str | None) -> tuple[float, float] | None:
    if not city:
        return None
    return CITY_CENTROIDS.get(city.strip().title())

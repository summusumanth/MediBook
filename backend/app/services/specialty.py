"""Rule-first specialty mapper. The agent provides the LLM fallback for
phrasing the rules miss; this table is the deterministic core.
"""
from __future__ import annotations

# slug -> trigger keywords
_RULES: dict[str, list[str]] = {
    "cardiology": ["chest pain", "heart", "palpitation", "bp", "blood pressure", "cardiac"],
    "neurology": ["headache", "migraine", "seizure", "numbness", "stroke", "dizzy", "fits"],
    "orthopedics": ["bone", "fracture", "joint", "knee", "back pain", "spine", "shoulder"],
    "ent": ["ear", "nose", "throat", "sinus", "hearing", "tonsil"],
    "dermatology": ["skin", "rash", "acne", "hair fall", "itching"],
    "pediatrics": ["child", "baby", "infant", "kid"],
    "gynecology": ["pregnan", "menstrual", "period", "gynec"],
    "gastroenterology": ["stomach", "acidity", "liver", "digest", "loose motion"],
    "pulmonology": ["cough", "breath", "asthma", "lung", "wheez"],
    "ophthalmology": ["eye", "vision", "blur", "cataract"],
    "dentistry": ["tooth", "teeth", "gum", "dental", "cavity"],
    "general medicine": ["fever", "cold", "weakness", "body pain", "viral"],
}

_EMERGENCY = [
    "heart attack", "can't breathe", "cannot breathe", "unconscious", "severe bleeding",
    "suicide", "stroke now", "chest pain and sweating", "not breathing", "seizure now",
    "accident", "overdose", "poison",
]


def is_emergency(text: str) -> bool:
    t = (text or "").lower()
    return any(k in t for k in _EMERGENCY)


def map_specialty(problem: str) -> tuple[str, str]:
    """Return (specialty_slug, urgency). urgency in {routine, urgent, emergency}."""
    t = (problem or "").lower()
    if is_emergency(t):
        return "general medicine", "emergency"
    for slug, keywords in _RULES.items():
        if any(k in t for k in keywords):
            urgency = "urgent" if slug in {"cardiology", "neurology", "pulmonology"} else "routine"
            return slug, urgency
    return "general medicine", "routine"

"""Zodiac signs and angle helpers.

Sign boundaries are exact multiples of 30 degrees. To keep classification
stable at boundaries, longitudes are rounded to 1e-9 arcminute (about
6e-8 arcseconds) before integer division; this only removes floating-point
noise and is many orders of magnitude below ephemeris precision.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

ARCMIN_PER_SIGN = 30 * 60
_ROUND_ARCMIN_DIGITS = 9


@dataclass(frozen=True)
class Sign:
    number: int  # 1 = Aries ... 12 = Pisces
    name: str
    sanskrit: str
    hindi: str


SIGNS: tuple[Sign, ...] = (
    Sign(1, "Aries", "Mesha", "मेष"),
    Sign(2, "Taurus", "Vrishabha", "वृषभ"),
    Sign(3, "Gemini", "Mithuna", "मिथुन"),
    Sign(4, "Cancer", "Karka", "कर्क"),
    Sign(5, "Leo", "Simha", "सिंह"),
    Sign(6, "Virgo", "Kanya", "कन्या"),
    Sign(7, "Libra", "Tula", "तुला"),
    Sign(8, "Scorpio", "Vrishchika", "वृश्चिक"),
    Sign(9, "Sagittarius", "Dhanu", "धनु"),
    Sign(10, "Capricorn", "Makara", "मकर"),
    Sign(11, "Aquarius", "Kumbha", "कुम्भ"),
    Sign(12, "Pisces", "Meena", "मीन"),
)


def normalize_degrees(value: float) -> float:
    """Map any angle into [0, 360)."""
    if not math.isfinite(value):
        raise ValueError("Angle must be a finite number")
    result = value % 360.0
    return 0.0 if result >= 360.0 else result


def to_arcminutes(longitude: float) -> float:
    """Normalized longitude in arcminutes, rounded to remove float noise."""
    arcmin = round(normalize_degrees(longitude) * 60.0, _ROUND_ARCMIN_DIGITS)
    return 0.0 if arcmin >= 360 * 60 else arcmin


def sign_of(longitude: float) -> Sign:
    return SIGNS[int(to_arcminutes(longitude) // ARCMIN_PER_SIGN)]


def degree_in_sign(longitude: float) -> float:
    return (to_arcminutes(longitude) % ARCMIN_PER_SIGN) / 60.0


def format_dms(degrees: float) -> str:
    """Format a non-negative angle as D°MM'SS" (seconds rounded)."""
    if degrees < 0:
        raise ValueError("format_dms expects a non-negative angle")
    total_seconds = round(degrees * 3600)
    d, rem = divmod(total_seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{d}°{m:02d}′{s:02d}″"

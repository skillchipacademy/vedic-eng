"""Independent re-implementations of textbook formulas, for cross-checking.

Source: J. Meeus, *Astronomical Algorithms*, 2nd ed. (Willmann-Bell, 1998).
These deliberately do NOT use Swiss Ephemeris, so agreement is meaningful.
Accuracy notes are Meeus' own.
"""

from __future__ import annotations

import math

J2000 = 2451545.0


def centuries(jd: float) -> float:
    return (jd - J2000) / 36525.0


def mean_lunar_node(jd_tt: float) -> float:
    """Mean longitude of the Moon's ascending node, mean equinox of date (eq. 47.7)."""
    t = centuries(jd_tt)
    omega = 125.0445479 - 1934.1362891 * t + 0.0020754 * t**2 + t**3 / 467441 - t**4 / 60616000
    return omega % 360.0


def nutation(jd_tt: float) -> tuple[float, float]:
    """(Δψ, Δε) in degrees; abridged series of ch. 22, accurate to ~0.5" / 0.1"."""
    t = centuries(jd_tt)
    omega = math.radians(125.04452 - 1934.136261 * t)
    sun_l = math.radians(280.4665 + 36000.7698 * t)
    moon_l = math.radians(218.3165 + 481267.8813 * t)
    dpsi = (
        -17.20 * math.sin(omega)
        - 1.32 * math.sin(2 * sun_l)
        - 0.23 * math.sin(2 * moon_l)
        + 0.21 * math.sin(2 * omega)
    )
    deps = (
        9.20 * math.cos(omega)
        + 0.57 * math.cos(2 * sun_l)
        + 0.10 * math.cos(2 * moon_l)
        - 0.09 * math.cos(2 * omega)
    )
    return dpsi / 3600.0, deps / 3600.0


def true_obliquity(jd_tt: float) -> float:
    """Mean obliquity (eq. 22.2) plus nutation in obliquity, degrees."""
    t = centuries(jd_tt)
    eps0 = 23 + 26 / 60 + (21.448 - 46.8150 * t - 0.00059 * t**2 + 0.001813 * t**3) / 3600
    return eps0 + nutation(jd_tt)[1]


def apparent_sidereal_time_greenwich(jd_ut: float, jd_tt: float) -> float:
    """GMST (eq. 12.4) + equation of the equinoxes, degrees."""
    t = centuries(jd_ut)
    gmst = (
        280.46061837
        + 360.98564736629 * (jd_ut - J2000)
        + 0.000387933 * t**2
        - t**3 / 38710000
    )
    dpsi, _ = nutation(jd_tt)
    return (gmst + dpsi * math.cos(math.radians(true_obliquity(jd_tt)))) % 360.0


def tropical_ascendant(jd_ut: float, jd_tt: float, latitude: float, east_longitude: float) -> float:
    """Ecliptic longitude of the eastern horizon point, degrees (tropical, of date)."""
    ramc = math.radians(apparent_sidereal_time_greenwich(jd_ut, jd_tt) + east_longitude)
    eps = math.radians(true_obliquity(jd_tt))
    phi = math.radians(latitude)
    denominator = -(math.sin(ramc) * math.cos(eps) + math.tan(phi) * math.sin(eps))
    asc = math.atan2(math.cos(ramc), denominator)
    return math.degrees(asc) % 360.0


def angular_difference(a: float, b: float) -> float:
    """Signed smallest difference a - b in degrees, in (-180, 180]."""
    return ((a - b + 180.0) % 360.0) - 180.0

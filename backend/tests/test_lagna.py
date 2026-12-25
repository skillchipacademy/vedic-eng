"""Ascendant (Lagna) against an independent spherical-astronomy implementation.

The expected tropical Ascendant is computed in tests/independent_astronomy.py
from Meeus' sidereal-time, obliquity and nutation formulas; the sidereal
Lagna then subtracts the Ayanamsa (validated separately). Tolerance 10":
the abridged nutation series alone is good to ~0.5", GMST formula to ~0.1s.
"""

import pytest
import swisseph as swe

from app.astrology.ephemeris.swiss import SwissEphemeris
from tests.independent_astronomy import angular_difference, tropical_ascendant

ARCSEC = 1 / 3600
TOLERANCE = 10 * ARCSEC

LOCATIONS = [
    ("New Delhi 1947", 2432412.2708333335, 28.6139, 77.2090),
    ("Mumbai 1990", 2447892.5 + 0.2, 19.0760, 72.8777),
    ("Chennai 2000", 2451545.0, 13.0827, 80.2707),
    ("Kolkata 2024", 2460389.625, 22.5726, 88.3639),
    ("London 1975", 2442428.9, 51.5074, -0.1278),
    ("New York 2010", 2455197.75, 40.7128, -74.0060),
    ("Sydney 1985", 2446066.1, -33.8688, 151.2093),
    ("Tromso 2005", 2453500.3, 69.6492, 18.9553),
]


@pytest.fixture(scope="module")
def eph():
    return SwissEphemeris()


@pytest.mark.parametrize(("label", "jd_ut", "lat", "lon"), LOCATIONS, ids=[c[0] for c in LOCATIONS])
def test_lagna_matches_independent_formula(eph, label, jd_ut, lat, lon):
    jd_tt = jd_ut + swe.deltat(jd_ut)
    snap = eph.snapshot(jd_ut, lat, lon)
    expected_sidereal = tropical_ascendant(jd_ut, jd_tt, lat, lon) - snap.ayanamsa
    diff = angular_difference(snap.ascendant, expected_sidereal)
    assert abs(diff) <= TOLERANCE, f"{label}: {diff / ARCSEC:+.2f}\""


def test_ascendant_advances_through_all_signs_in_a_day(eph):
    signs = {
        int(eph.snapshot(2451545.0 + h / 24, 28.6139, 77.2090).ascendant // 30) for h in range(24)
    }
    assert len(signs) == 12

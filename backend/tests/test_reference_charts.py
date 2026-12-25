"""Complete Kundli examples against published charts.

Reference 1: Independence of India, 15 August 1947, 00:00 IST, New Delhi.
This chart is widely reproduced in Jyotish literature with a Taurus Lagna,
Sun-Moon-Mercury-Venus-Saturn in Cancer (3rd house), Mars in Gemini, Jupiter
in Libra, Rahu in Taurus, Ketu in Scorpio, and Moon in Pushya Nakshatra.
Published sources agree at sign/Nakshatra level; quoted degrees vary with
the coordinates and Ayanamsa variant used, so degrees are not asserted.

Add further charts here once verified against established software
(e.g. Jagannatha Hora / AstroSage) with the exact settings recorded.
"""

from datetime import date, time

import pytest

from app.astrology.ephemeris.swiss import SwissEphemeris
from app.astrology.kundli.engine import BirthInput, CalculationSettings, generate_kundli


@pytest.fixture(scope="module")
def india_1947():
    birth = BirthInput(
        name="Independence of India",
        birth_date=date(1947, 8, 15),
        birth_time=time(0, 0),
        latitude=28.6139,
        longitude=77.2090,
        timezone="Asia/Kolkata",
    )
    return generate_kundli(birth, CalculationSettings(), SwissEphemeris())


def test_lagna_is_taurus(india_1947):
    assert india_1947.lagna.sign.name == "Taurus"


@pytest.mark.parametrize(
    ("planet", "sign", "house"),
    [
        ("sun", "Cancer", 3),
        ("moon", "Cancer", 3),
        ("mercury", "Cancer", 3),
        ("venus", "Cancer", 3),
        ("saturn", "Cancer", 3),
        ("mars", "Gemini", 2),
        ("jupiter", "Libra", 6),
        ("rahu", "Taurus", 1),
        ("ketu", "Scorpio", 7),
    ],
)
def test_planet_signs_and_houses(india_1947, planet, sign, house):
    p = next(p for p in india_1947.planets if p.id == planet)
    assert (p.position.sign.name, p.house) == (sign, house)


def test_moon_nakshatra_is_pushya(india_1947):
    assert india_1947.moon.position.nakshatra.nakshatra.name == "Pushya"


def test_utc_conversion(india_1947):
    assert india_1947.time.utc.isoformat() == "1947-08-14T18:30:00+00:00"

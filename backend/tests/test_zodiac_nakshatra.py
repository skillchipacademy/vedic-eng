"""Sign, Nakshatra and pada boundaries.

Expected values derive from the traditional definitions (12 signs of 30°,
27 Nakshatras of 13°20', 4 padas of 3°20' starting at 0° sidereal Aries) and
classical facts such as "Krittika pada 1 lies in Aries, padas 2-4 in Taurus".
"""

from fractions import Fraction

import pytest

from app.astrology.nakshatra import NAKSHATRAS, nakshatra_of
from app.astrology.zodiac import degree_in_sign, format_dms, normalize_degrees, sign_of

EPS = 1e-7  # degrees (0.00036"), well below ephemeris precision


def test_twelve_signs_start_at_multiples_of_30():
    names = [sign_of(30.0 * i).name for i in range(12)]
    assert names == [
        "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
        "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces",
    ]


@pytest.mark.parametrize("boundary", [30.0 * i for i in range(1, 12)])
def test_sign_boundary_inclusive_lower_exclusive_upper(boundary):
    assert sign_of(boundary).number == sign_of(boundary - EPS).number + 1
    assert degree_in_sign(boundary) == pytest.approx(0.0, abs=1e-9)
    assert degree_in_sign(boundary - EPS) == pytest.approx(30.0, abs=1e-6)


@pytest.mark.parametrize(
    ("value", "expected"),
    [(360.0, 0.0), (-10.0, 350.0), (725.5, 5.5), (359.9999999, 359.9999999)],
)
def test_normalize(value, expected):
    assert normalize_degrees(value) == pytest.approx(expected)


def test_wraparound_end_of_pisces():
    assert sign_of(359.9999999).name == "Pisces"
    nak = nakshatra_of(359.9999999)
    assert (nak.nakshatra.name, nak.pada) == ("Revati", 4)
    assert sign_of(360.0).name == "Aries"
    assert (nakshatra_of(360.0).nakshatra.name, nakshatra_of(360.0).pada) == ("Ashwini", 1)


def test_twenty_seven_nakshatras_with_vimshottari_lords_in_order():
    assert len(NAKSHATRAS) == 27
    lords = ["Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"]
    assert [n.lord for n in NAKSHATRAS] == lords * 3
    assert NAKSHATRAS[0].name == "Ashwini" and NAKSHATRAS[-1].name == "Revati"


@pytest.mark.parametrize("index", range(27))
def test_each_nakshatra_boundary(index):
    start = float(Fraction(40, 3) * index)
    at = nakshatra_of(start)
    assert at.nakshatra.number == index + 1
    assert at.pada == 1
    assert at.degrees_into_nakshatra == pytest.approx(0.0, abs=1e-9)
    if index:
        before = nakshatra_of(start - EPS)
        assert before.nakshatra.number == index
        assert before.pada == 4


@pytest.mark.parametrize("pada", [1, 2, 3, 4])
def test_pada_boundaries_within_rohini(pada):
    rohini_start = float(Fraction(40, 3) * 3)  # 40°00'
    start = rohini_start + float(Fraction(10, 3) * (pada - 1))
    assert nakshatra_of(start).pada == pada
    assert nakshatra_of(start + float(Fraction(10, 3)) - EPS).pada == pada


@pytest.mark.parametrize(
    ("longitude", "sign", "nakshatra", "pada"),
    [
        # Nakshatras that straddle sign boundaries (classical layout).
        (29.0, "Aries", "Krittika", 1),  # Krittika 1 in Aries
        (31.0, "Taurus", "Krittika", 2),  # Krittika 2-4 in Taurus
        (91.0, "Cancer", "Punarvasu", 4),  # Punarvasu 4 in Cancer
        (149.0, "Leo", "Uttara Phalguni", 1),
        (151.0, "Virgo", "Uttara Phalguni", 2),
        (179.0, "Virgo", "Chitra", 2),  # Chitra splits Virgo/Libra at 180°
        (181.0, "Libra", "Chitra", 3),
        (211.0, "Scorpio", "Vishakha", 4),
        (269.0, "Sagittarius", "Uttara Ashadha", 1),
        (271.0, "Capricorn", "Uttara Ashadha", 2),
        (299.0, "Capricorn", "Dhanishta", 2),
        (301.0, "Aquarius", "Dhanishta", 3),
        (331.0, "Pisces", "Purva Bhadrapada", 4),
    ],
)
def test_nakshatras_spanning_signs(longitude, sign, nakshatra, pada):
    nak = nakshatra_of(longitude)
    assert sign_of(longitude).name == sign
    assert (nak.nakshatra.name, nak.pada) == (nakshatra, pada)


def test_position_within_nakshatra():
    nak = nakshatra_of(40.0 + 10.0)  # 10° into Rohini
    assert nak.degrees_into_nakshatra == pytest.approx(10.0)
    assert nak.fraction_elapsed == pytest.approx(0.75)


@pytest.mark.parametrize(
    ("degrees", "expected"),
    [(0.0, "0°00′00″"), (7.732222, "7°43′56″"), (29.99999, "30°00′00″"), (23.25, "23°15′00″")],
)
def test_format_dms(degrees, expected):
    assert format_dms(degrees) == expected

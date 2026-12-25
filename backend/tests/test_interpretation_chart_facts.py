"""Consistency validation for client-submitted chart facts (no birth data)."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.astrology.interpretations.chart_facts import ChartFacts, house_of_sign, sign_in_house

VALID_PLANETS = [
    {"id": "sun", "sign": 4, "house": 3},
    {"id": "moon", "sign": 4, "house": 3},
    {"id": "mars", "sign": 1, "house": 12},
    {"id": "mercury", "sign": 3, "house": 2},
    {"id": "jupiter", "sign": 9, "house": 8},
    {"id": "venus", "sign": 2, "house": 1},
    {"id": "saturn", "sign": 10, "house": 9},
    {"id": "rahu", "sign": 6, "house": 5},
    {"id": "ketu", "sign": 12, "house": 11},
]
VALID_CHART = {"lagna_sign": 2, "moon_sign": 4, "birth_nakshatra": 8, "planets": VALID_PLANETS}


def _planets(**overrides_by_id):
    out = []
    for p in VALID_PLANETS:
        p = dict(p)
        if p["id"] in overrides_by_id:
            p.update(overrides_by_id[p["id"]])
        out.append(p)
    return out


def test_house_of_sign_wraps_around():
    assert house_of_sign(sign=2, lagna_sign=2) == 1
    assert house_of_sign(sign=1, lagna_sign=2) == 12
    assert house_of_sign(sign=12, lagna_sign=1) == 12


def test_sign_in_house_is_the_inverse_of_house_of_sign():
    for lagna in range(1, 13):
        for house in range(1, 13):
            sign = sign_in_house(house, lagna)
            assert house_of_sign(sign, lagna) == house


def test_valid_chart_is_accepted():
    facts = ChartFacts.model_validate(VALID_CHART)
    assert facts.lagna_sign == 2
    assert facts.occupants_of_house(3) == ["sun", "moon"]
    assert facts.occupants_of_house(7) == []


def test_missing_a_graha_is_rejected():
    chart = {**VALID_CHART, "planets": VALID_PLANETS[:-1]}
    with pytest.raises(ValidationError):
        ChartFacts.model_validate(chart)


def test_duplicate_graha_is_rejected():
    chart = {**VALID_CHART, "planets": [*VALID_PLANETS[:-1], VALID_PLANETS[0]]}
    with pytest.raises(ValidationError, match="exactly once"):
        ChartFacts.model_validate(chart)


def test_unknown_graha_id_is_rejected():
    chart = {**VALID_CHART, "planets": _planets(sun={"id": "pluto"})}
    with pytest.raises(ValidationError):
        ChartFacts.model_validate(chart)


def test_house_inconsistent_with_sign_and_lagna_is_rejected():
    chart = {**VALID_CHART, "planets": _planets(sun={"house": 1})}
    with pytest.raises(ValidationError, match="inconsistent"):
        ChartFacts.model_validate(chart)


def test_moon_sign_mismatch_is_rejected():
    chart = {**VALID_CHART, "moon_sign": 5}
    with pytest.raises(ValidationError, match="moon_sign"):
        ChartFacts.model_validate(chart)


def test_rahu_ketu_not_opposite_is_rejected():
    chart = {**VALID_CHART, "planets": _planets(ketu={"sign": 7, "house": 6})}
    with pytest.raises(ValidationError, match="opposite"):
        ChartFacts.model_validate(chart)


def test_nakshatra_not_overlapping_moon_sign_is_rejected():
    # Nakshatra 1 (Ashwini, 0-800') is entirely within sign 1 (Aries);
    # moon_sign 4 (Cancer, 2700'-3600') does not overlap it.
    chart = {**VALID_CHART, "birth_nakshatra": 1}
    with pytest.raises(ValidationError, match="overlap"):
        ChartFacts.model_validate(chart)


def _single_sign_chart(lagna_sign: int, moon_sign: int, birth_nakshatra: int) -> dict:
    """Every graha conjunct in `moon_sign` except Ketu, opposite Rahu."""
    rahu_sign = moon_sign
    ketu_sign = ((rahu_sign - 1 + 6) % 12) + 1
    planets = [
        {"id": gid, "sign": moon_sign, "house": house_of_sign(moon_sign, lagna_sign)}
        for gid in ("sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn", "rahu")
    ]
    planets.append(
        {"id": "ketu", "sign": ketu_sign, "house": house_of_sign(ketu_sign, lagna_sign)}
    )
    return {
        "lagna_sign": lagna_sign,
        "moon_sign": moon_sign,
        "birth_nakshatra": birth_nakshatra,
        "planets": planets,
    }


def test_nakshatra_spanning_a_sign_boundary_is_accepted_on_either_side():
    # Nakshatra 3 (Krittika) spans arcminutes 1600-2400: the tail of sign 1
    # (Aries, 0-1800) and the head of sign 2 (Taurus, 1800-3600). Both are
    # legitimate overlaps.
    ChartFacts.model_validate(_single_sign_chart(lagna_sign=1, moon_sign=1, birth_nakshatra=3))
    ChartFacts.model_validate(_single_sign_chart(lagna_sign=1, moon_sign=2, birth_nakshatra=3))


def test_out_of_range_sign_is_rejected():
    chart = {**VALID_CHART, "lagna_sign": 13}
    with pytest.raises(ValidationError):
        ChartFacts.model_validate(chart)


def test_out_of_range_nakshatra_is_rejected():
    chart = {**VALID_CHART, "birth_nakshatra": 28}
    with pytest.raises(ValidationError):
        ChartFacts.model_validate(chart)


def test_extra_field_is_rejected():
    chart = {**VALID_CHART, "birth_date": "1990-01-01"}
    with pytest.raises(ValidationError):
        ChartFacts.model_validate(chart)

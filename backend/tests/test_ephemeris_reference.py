"""Planetary positions, Ayanamsa and lunar nodes against independent references.

References
----------
1. NASA/JPL Horizons (DE441 and satellite-system solutions), geocentric
   apparent ecliptic-of-date longitudes, fetched by
   scripts/fetch_horizons_reference.py into reference_data/.
2. Meeus, *Astronomical Algorithms* 2nd ed., Example 47.a (Moon).
3. Lahiri Ayanamsa definition: 23°15'00.658" on 1956-03-21 0h TT
   (Indian Calendar Reform Committee value as adopted by Swiss Ephemeris).
4. Meeus eq. 47.7 mean lunar node + abridged nutation (ch. 22).

Tolerances (documented in docs/reference-validation.md)
-------------------------------------------------------
Moshier ephemeris vs JPL: Sun 0.5", planets 1.0", Moon 2.0".
"""

import json
from pathlib import Path

import pytest
import swisseph as swe

from app.astrology.ephemeris.swiss import Ayanamsa, NodeType, SwissEphemeris
from tests.independent_astronomy import angular_difference, mean_lunar_node, nutation

ARCSEC = 1 / 3600
HORIZONS = json.loads(
    (Path(__file__).parent / "reference_data" / "horizons_geocentric.json").read_text("utf-8")
)
TOLERANCE_ARCSEC = {
    "sun": 0.5,
    "moon": 2.0,
    "mercury": 1.0,
    "venus": 1.0,
    "mars": 1.0,
    "jupiter": 1.0,
    "saturn": 1.0,
}


@pytest.fixture(scope="module")
def eph():
    return SwissEphemeris()


def tt_to_ut(jd_tt: float) -> float:
    """TT -> UT using Swiss Ephemeris' ΔT model (ΔT is not under test here)."""
    jd_ut = jd_tt
    for _ in range(3):
        jd_ut = jd_tt - swe.deltat(jd_ut)
    return jd_ut


HORIZONS_CASES = [
    (body, row) for body, rows in HORIZONS["bodies"].items() for row in rows
]


@pytest.mark.parametrize(
    ("body", "row"), HORIZONS_CASES, ids=[f"{b}-{r['utc'][:11]}" for b, r in HORIZONS_CASES]
)
def test_tropical_longitude_matches_jpl_horizons(eph, body, row):
    ours = eph.tropical_position(row["jd_ut"], body).longitude
    diff = angular_difference(ours, row["ecliptic_longitude"])
    assert abs(diff) <= TOLERANCE_ARCSEC[body] * ARCSEC, f"{body}: {diff / ARCSEC:+.2f}\""


def test_moon_matches_meeus_example_47a(eph):
    # 1992 April 12, 0h TD -> apparent λ = 133.167265° (Meeus' truncated ELP-2000/82,
    # accuracy ~10" in longitude per Meeus). Tolerance 10".
    jd_tt = 2448724.5
    ours = eph.tropical_position(tt_to_ut(jd_tt), "moon").longitude
    assert abs(angular_difference(ours, 133.167265)) <= 10 * ARCSEC


def test_lahiri_ayanamsa_definition(eph):
    # Defined as 23°15'00.658" (true, i.e. including nutation) at 1956-03-21 0h TT.
    expected = 23 + 15 / 60 + 0.658 / 3600
    value = eph.ayanamsa(tt_to_ut(2435553.5), Ayanamsa.LAHIRI)
    assert value == pytest.approx(expected, abs=0.5 * ARCSEC)


def test_ayanamsa_precesses_about_50_arcsec_per_year(eph):
    # The true Ayanamsa includes nutation (±17", 18.6-yr period); remove it with the
    # independent nutation series so only precession remains.
    years = 100
    jd1, jd2 = 2451545.0, 2451545.0 + 365.25 * years
    mean1 = eph.ayanamsa(jd1) - nutation(jd1)[0]
    mean2 = eph.ayanamsa(jd2) - nutation(jd2)[0]
    rate = (mean2 - mean1) / years / ARCSEC
    assert rate == pytest.approx(50.29, abs=0.1)  # general precession in longitude


def test_sidereal_equals_tropical_minus_ayanamsa(eph):
    """Internal consistency of the sidereal pipeline (not an external reference)."""
    jd = 2451545.0
    snap = eph.snapshot(jd, 28.6139, 77.2090)
    for body in ("sun", "moon", "mars", "saturn"):
        tropical = eph.tropical_position(jd, body).longitude
        assert angular_difference(snap.bodies[body].longitude + snap.ayanamsa, tropical) == (
            pytest.approx(0.0, abs=1e-6)
        )


@pytest.mark.parametrize("jd_ut", [2432412.27083, 2447892.5, 2451545.0, 2460389.625])
def test_mean_rahu_matches_meeus_mean_node(eph, jd_ut):
    snap = eph.snapshot(jd_ut, 28.6139, 77.2090, node_type=NodeType.MEAN)
    tropical_rahu = snap.bodies["rahu"].longitude + snap.ayanamsa
    jd_tt = jd_ut + swe.deltat(jd_ut)
    expected = mean_lunar_node(jd_tt) + nutation(jd_tt)[0]  # apparent: equinox of date
    assert abs(angular_difference(tropical_rahu, expected)) <= 2 * ARCSEC


@pytest.mark.parametrize("node_type", list(NodeType))
def test_ketu_is_exactly_opposite_rahu(eph, node_type):
    snap = eph.snapshot(2451545.0, 19.076, 72.8777, node_type=node_type)
    rahu, ketu = snap.bodies["rahu"], snap.bodies["ketu"]
    assert angular_difference(ketu.longitude, rahu.longitude + 180.0) == pytest.approx(0, abs=1e-9)
    assert ketu.speed_longitude == rahu.speed_longitude


def test_true_and_mean_node_differ_but_stay_close(eph):
    jd = 2451545.0
    mean = eph.snapshot(jd, 0, 0, node_type=NodeType.MEAN).bodies["rahu"].longitude
    true = eph.snapshot(jd, 0, 0, node_type=NodeType.TRUE).bodies["rahu"].longitude
    diff = abs(angular_difference(mean, true))
    assert 0 < diff < 2.0  # true node oscillates within about ±1.7° of the mean node


def test_moshier_ephemeris_reported(eph):
    assert eph.snapshot(2451545.0, 0, 0).ephemeris == "moshier"

"""Boundary-crossing tests for sign, Nakshatra and pada classification.

Phase 2.1 Task 4: verify that classification is deterministic and correct
for longitudes extremely close to a boundary. This is read-only
verification; the calculation engine is NOT modified, because no defect
was found (see note below on an initial incorrect test assumption).

Note on `math.nextafter`: the single float adjacent to a boundary (e.g. the
double just below 30.0) differs from the boundary by about 3.6e-15 degree,
which is *smaller* than the module's documented rounding tolerance of 1e-9
arcminute (~1.67e-11 degree, see app/astrology/zodiac.py). By design, such a
value rounds into the SAME bucket as the boundary, not the previous one.
This is correct: it is exactly the floating-point noise the rounding exists
to absorb (e.g. trigonometric round-trip error in the ephemeris, which is of
this same order of magnitude). A first draft of this test file wrongly
asserted the opposite and was corrected after measuring the actual float
delta; no engine change was needed.
"""

import math
from fractions import Fraction

import pytest

from app.astrology.nakshatra import ARCMIN_PER_NAKSHATRA, ARCMIN_PER_PADA, nakshatra_of
from app.astrology.zodiac import ARCMIN_PER_SIGN, degree_in_sign, sign_of, to_arcminutes

SIGN_BOUNDARIES = [30.0 * i for i in range(12)]
NAKSHATRA_BOUNDARIES = [float(Fraction(40, 3) * i) for i in range(27)]
PADA_BOUNDARIES = [float(Fraction(10, 3) * i) for i in range(4 * 27)]

# Offset well above the 1e-9 arcmin (~1.67e-11 deg) rounding tolerance, but far
# below realistic ephemeris precision (~1e-6 deg) -- a genuine "other side of
# the boundary" value, as used in test_zodiac_nakshatra.py.
GENUINE_OFFSET_DEG = 1e-7


def just_below_float(x: float) -> float:
    return math.nextafter(x, -math.inf)


def just_above_float(x: float) -> float:
    return math.nextafter(x, math.inf)


@pytest.mark.parametrize("longitude", SIGN_BOUNDARIES + NAKSHATRA_BOUNDARIES + PADA_BOUNDARIES)
def test_classification_is_pure_and_repeatable(longitude):
    """Calling twice with an identical float must never disagree (no hidden state,
    no reliance on call order) -- true for every boundary and the adjacent floats."""
    for value in (longitude, just_below_float(longitude), just_above_float(longitude)):
        assert sign_of(value).number == sign_of(value).number
        assert degree_in_sign(value) == degree_in_sign(value)
        a, b = nakshatra_of(value), nakshatra_of(value)
        assert (a.nakshatra.number, a.pada) == (b.nakshatra.number, b.pada)


@pytest.mark.parametrize("boundary", SIGN_BOUNDARIES)
def test_sign_boundary_lower_bound_is_inclusive(boundary):
    at = sign_of(boundary).number
    assert sign_of(boundary + GENUINE_OFFSET_DEG).number == at
    if boundary > 0:
        assert sign_of(boundary - GENUINE_OFFSET_DEG).number == at - 1


@pytest.mark.parametrize("boundary", SIGN_BOUNDARIES)
def test_sign_boundary_adjacent_float_rounds_into_same_bucket_as_boundary(boundary):
    """The nearest representable float to a boundary differs by ~3.6e-15 deg,
    well inside the module's 1e-9-arcmin noise tolerance, so it must classify
    identically to the exact boundary (not as the previous sign)."""
    at = sign_of(boundary).number
    assert sign_of(just_below_float(boundary)).number == at
    assert sign_of(just_above_float(boundary)).number == at


@pytest.mark.parametrize("boundary", NAKSHATRA_BOUNDARIES)
def test_nakshatra_boundary_lower_bound_is_inclusive(boundary):
    at = nakshatra_of(boundary)
    assert at.pada == 1
    assert at.degrees_into_nakshatra == 0.0
    after = nakshatra_of(boundary + GENUINE_OFFSET_DEG)
    assert after.nakshatra.number == at.nakshatra.number
    assert after.pada == 1
    if boundary > 0:
        before = nakshatra_of(boundary - GENUINE_OFFSET_DEG)
        assert before.nakshatra.number == at.nakshatra.number - 1
        assert before.pada == 4


@pytest.mark.parametrize("boundary", NAKSHATRA_BOUNDARIES)
def test_nakshatra_boundary_adjacent_float_rounds_into_same_bucket(boundary):
    at = nakshatra_of(boundary)
    for value in (just_below_float(boundary), just_above_float(boundary)):
        nak = nakshatra_of(value)
        assert (nak.nakshatra.number, nak.pada) == (at.nakshatra.number, at.pada)


@pytest.mark.parametrize("boundary", PADA_BOUNDARIES)
def test_pada_boundary_lower_bound_is_inclusive(boundary):
    at = nakshatra_of(boundary)
    after = nakshatra_of(boundary + GENUINE_OFFSET_DEG)
    assert (after.nakshatra.number, after.pada) == (at.nakshatra.number, at.pada)


def test_arcminute_rounding_absorbs_typical_ephemeris_floating_point_noise():
    """Simulated double-precision round-trip noise (~1e-12 deg, consistent
    with real trigonometric floating-point error) must not cause a spurious
    boundary flip. The module's documented tolerance is 1e-9 arcmin
    (~1.67e-11 deg); 1e-12 deg is comfortably inside it."""
    noise = 1e-12
    boundary = 90.0  # Gemini/Cancer sign boundary
    assert sign_of(boundary - noise).number == sign_of(boundary).number
    assert sign_of(boundary + noise).number == sign_of(boundary).number


def test_noise_larger_than_the_tolerance_is_correctly_treated_as_a_genuine_value():
    """A value outside the documented ~1.67e-11 deg tolerance (here 4e-10 deg,
    24x larger) must NOT be absorbed -- it is a real value on the other side
    of the boundary and must classify accordingly."""
    boundary = 90.0
    assert sign_of(boundary - 4e-10).number == sign_of(boundary).number - 1


@pytest.mark.parametrize("boundary", SIGN_BOUNDARIES)
def test_sign_boundaries_land_exactly_on_the_pada_grid(boundary):
    """A sign boundary (multiple of 1800') must coincide with a Nakshatra/pada
    grid line (multiples of 200'), since 1800 is divisible by 200. This is
    what guarantees a sign change and a pada change are never "half-applied"
    at the same longitude."""
    arcmin = to_arcminutes(boundary)
    assert arcmin % ARCMIN_PER_PADA == 0
    assert ARCMIN_PER_SIGN % ARCMIN_PER_PADA == 0
    assert math.lcm(ARCMIN_PER_SIGN, ARCMIN_PER_NAKSHATRA) % ARCMIN_PER_PADA == 0

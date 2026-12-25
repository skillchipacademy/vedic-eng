"""Vimshottari engine invariants, boundaries, rounding, calendar and time-zone behaviour.

Expected calendar instants are derived with stdlib `datetime`/`timedelta`
arithmetic and hand-computed fractions, independently of the engine's
integer-microsecond implementation.
"""

import math
import random
from datetime import UTC, datetime, timedelta
from fractions import Fraction

import pytest

from app.astrology.dasha.vimshottari import (
    DASHA_YEARS,
    MAHADASHA_COUNT,
    SEQUENCE,
    DashaYear,
    calculate_vimshottari,
    from_microseconds,
    nakshatra_progress,
    subperiods,
    to_microseconds,
    traditional_ymd,
    year_length_us,
)
from app.astrology.nakshatra import NAKSHATRAS, nakshatra_of

US = timedelta(microseconds=1)
BIRTH = datetime(2000, 1, 1, tzinfo=UTC)
NAKSHATRA_SPAN = 40 / 3
CLASSICAL_ORDER = ["ketu", "venus", "sun", "moon", "mars", "rahu", "jupiter", "saturn", "mercury"]
CLASSICAL_YEARS = [7, 20, 6, 10, 7, 18, 16, 19, 17]

_rng = random.Random(20261020)
SAMPLE_LONGITUDES = [0.0, 93.9835379917483, 359.9] + [_rng.uniform(0, 360) for _ in range(40)]


def year_days(convention: DashaYear) -> float:
    return {DashaYear.JULIAN: 365.25, DashaYear.SAVANA: 360.0}[convention]


def all_levels(timeline):
    """Every Mahadasha, Antardasha and Pratyantardasha (10 + 90 + 810 periods)."""
    for md in timeline.mahadashas:
        ads = subperiods(md)
        yield md, ads
        for ad in ads:
            yield ad, subperiods(ad)


# --- Sequence and durations -------------------------------------------------


def test_sequence_and_years_are_the_classical_vimshottari_scheme():
    assert list(SEQUENCE) == CLASSICAL_ORDER
    assert [DASHA_YEARS[lord] for lord in SEQUENCE] == CLASSICAL_YEARS
    assert sum(DASHA_YEARS.values()) == 120


def test_sequence_reuses_the_nakshatra_lord_table():
    for i, nakshatra in enumerate(NAKSHATRAS):
        assert nakshatra.lord.lower() == SEQUENCE[i % 9]


@pytest.mark.parametrize("convention", list(DashaYear))
def test_one_full_cycle_is_exactly_120_dasha_years(convention):
    timeline = calculate_vimshottari(123.456, BIRTH, convention)
    cycle = timeline.mahadashas[9].start - timeline.mahadashas[0].start
    assert from_microseconds(cycle) - from_microseconds(0) == timedelta(
        days=120 * year_days(convention)
    )


@pytest.mark.parametrize("convention", list(DashaYear))
@pytest.mark.parametrize("moon", SAMPLE_LONGITUDES[:10])
def test_mahadasha_lengths_and_order(moon, convention):
    timeline = calculate_vimshottari(moon, BIRTH, convention)
    lords = [md.lord for md in timeline.mahadashas]
    first = CLASSICAL_ORDER.index(lords[0])
    assert lords == [CLASSICAL_ORDER[(first + i) % 9] for i in range(MAHADASHA_COUNT)]
    for md in timeline.mahadashas:
        expected = timedelta(days=DASHA_YEARS[md.lord] * year_days(convention))
        assert md.duration * US == expected


@pytest.mark.parametrize("moon", SAMPLE_LONGITUDES)
def test_timeline_covers_at_least_120_years_after_birth(moon):
    timeline = calculate_vimshottari(moon, BIRTH)
    assert timeline.mahadashas[0].start <= timeline.birth
    assert from_microseconds(timeline.end) >= BIRTH + timedelta(days=120 * 365.25)


# --- Sub-period ordering ----------------------------------------------------


def test_antardasha_and_pratyantardasha_start_with_their_parent_lord():
    timeline = calculate_vimshottari(200.0, BIRTH)
    for parent, children in all_levels(timeline):
        lords = [c.lord for c in children]
        first = CLASSICAL_ORDER.index(parent.lord)
        assert lords == [CLASSICAL_ORDER[(first + i) % 9] for i in range(9)]
        assert [c.path for c in children] == [(*parent.path, i) for i in range(9)]


def test_sub_period_lengths_are_proportional_to_lord_years():
    timeline = calculate_vimshottari(200.0, BIRTH)
    for parent, children in all_levels(timeline):
        for child in children:
            assert Fraction(child.duration, parent.duration) == Fraction(
                DASHA_YEARS[child.lord], 120
            )


def test_pratyantardasha_is_the_deepest_level():
    timeline = calculate_vimshottari(200.0, BIRTH)
    pd = subperiods(subperiods(timeline.mahadashas[0])[0])[0]
    with pytest.raises(ValueError):
        subperiods(pd)


# --- No overlaps, no gaps, no drift ------------------------------------------


@pytest.mark.parametrize("convention", list(DashaYear))
@pytest.mark.parametrize("moon", SAMPLE_LONGITUDES[:8])
def test_every_level_tiles_its_parent_exactly(moon, convention):
    timeline = calculate_vimshottari(moon, BIRTH, convention)
    mds = timeline.mahadashas
    for a, b in zip(mds, mds[1:], strict=False):
        assert a.end == b.start
    for parent, children in all_levels(timeline):
        assert children[0].start == parent.start
        assert children[-1].end == parent.end
        for a, b in zip(children, children[1:], strict=False):
            assert a.end == b.start
            assert a.start < a.end


def test_boundaries_are_integer_microseconds_with_no_float_drift():
    timeline = calculate_vimshottari(93.9835379917483, BIRTH)
    for parent, children in all_levels(timeline):
        for child in (parent, *children):
            assert isinstance(child.start, int) and isinstance(child.end, int)
    # The last Pratyantardasha of the last Mahadasha ends exactly where the
    # Mahadasha does: nothing accumulates across 810 sub-sub-periods.
    last_md = timeline.mahadashas[-1]
    assert subperiods(subperiods(last_md)[-1])[-1].end == last_md.end


# --- Determinism ------------------------------------------------------------


@pytest.mark.parametrize("moon", SAMPLE_LONGITUDES[:5])
def test_identical_inputs_give_identical_results(moon):
    a = calculate_vimshottari(moon, BIRTH)
    b = calculate_vimshottari(moon, BIRTH)
    assert a == b
    assert [subperiods(x) for x in a.mahadashas] == [subperiods(x) for x in b.mahadashas]


# --- Birth balance ----------------------------------------------------------


@pytest.mark.parametrize(
    ("moon", "lord", "balance_years"),
    [
        (40 + 20 / 3, "moon", Fraction(5)),  # middle of Rohini: half of 10 years
        (40 / 3 + 10, "venus", Fraction(5)),  # 3/4 through Bharani: 1/4 of 20 years
        (120 + 10 / 3, "ketu", Fraction(21, 4)),  # 1/4 through Magha: 3/4 of 7 years
        (240 + 40 / 3 * 0.9, "ketu", Fraction(7, 10)),  # 90% through Mula
    ],
)
@pytest.mark.parametrize("convention", list(DashaYear))
def test_partial_birth_balance(moon, lord, balance_years, convention):
    timeline = calculate_vimshottari(moon, BIRTH, convention)
    assert timeline.balance.lord == lord
    expected_end = BIRTH + timedelta(days=float(balance_years) * year_days(convention))
    # The Moon values are binary floats, so allow 1 ms (~1e-12 degree of Moon).
    assert abs(from_microseconds(timeline.mahadashas[0].end) - expected_end) < timedelta(
        milliseconds=1
    )
    assert timeline.balance.remaining == timeline.mahadashas[0].end - timeline.birth


def test_balance_uses_full_precision_not_the_displayed_longitude():
    precise = 93.9835379917483
    displayed = round(precise, 6)  # what the Kundli API shows
    a = calculate_vimshottari(precise, BIRTH)
    b = calculate_vimshottari(displayed, BIRTH)
    expected_shift_s = (displayed - precise) / NAKSHATRA_SPAN * 19 * 365.25 * 86400
    shift_s = (a.balance.remaining - b.balance.remaining) / 1e6
    assert a.balance.remaining != b.balance.remaining
    assert shift_s == pytest.approx(expected_shift_s, abs=2e-6)


def test_single_rounding_step_is_within_half_a_microsecond():
    moon = 93.9835379917483
    timeline = calculate_vimshottari(moon, BIRTH)
    nakshatra_start = Fraction(280, 3)
    exact_elapsed = (Fraction(moon) - nakshatra_start) / Fraction(40, 3) * 19 * Fraction(
        1461, 4
    ) * 86_400_000_000
    assert abs(timeline.balance.elapsed - exact_elapsed) <= Fraction(1, 2)


# --- Nakshatra boundaries -----------------------------------------------------


@pytest.mark.parametrize("k", range(27))
def test_moon_at_start_of_nakshatra_gives_full_mahadasha(k):
    moon = float(Fraction(40, 3) * k)
    timeline = calculate_vimshottari(moon, BIRTH)
    assert timeline.balance.lord == SEQUENCE[k % 9]
    assert timeline.balance.elapsed <= 1  # at most float noise of the boundary value
    assert timeline.mahadashas[0].lord == SEQUENCE[k % 9]


@pytest.mark.parametrize("k", range(1, 28))
def test_genuinely_just_before_a_boundary_belongs_to_previous_nakshatra(k):
    boundary = float(Fraction(40, 3) * k)
    moon = boundary - 1e-7  # above the 1e-9' noise tolerance
    timeline = calculate_vimshottari(moon, BIRTH)
    previous = SEQUENCE[(k - 1) % 9]
    assert timeline.balance.lord == previous
    expected_s = 1e-7 / NAKSHATRA_SPAN * DASHA_YEARS[previous] * 365.25 * 86400
    assert timeline.balance.remaining / 1e6 == pytest.approx(expected_s, rel=1e-4)
    # The next Mahadasha starts almost at birth, with the next lord.
    assert timeline.mahadashas[1].lord == SEQUENCE[k % 9]


@pytest.mark.parametrize("k", range(1, 28))
def test_float_noise_below_a_boundary_follows_the_chart_classification(k):
    boundary = float(Fraction(40, 3) * k) % 360
    moon = math.nextafter(boundary if boundary else 360.0, -math.inf)
    position, fraction = nakshatra_progress(moon)
    assert position == nakshatra_of(moon)
    timeline = calculate_vimshottari(moon, BIRTH)
    assert timeline.balance.lord == position.nakshatra.lord.lower()
    assert 0 <= fraction < 1
    assert timeline.balance.elapsed <= 1


def test_wraparound_from_revati_to_ashwini():
    end_of_revati = calculate_vimshottari(360 - 1e-7, BIRTH)
    assert end_of_revati.balance.lord == "mercury"
    assert end_of_revati.mahadashas[1].lord == "ketu"
    start_of_ashwini = calculate_vimshottari(0.0, BIRTH)
    assert start_of_ashwini.balance.lord == "ketu"
    assert start_of_ashwini.balance.elapsed == 0
    assert start_of_ashwini.balance.remaining == 7 * 365.25 * 86400 * 10**6


def test_balance_crossing_a_boundary_changes_lord_and_jumps_balance():
    before = calculate_vimshottari(280 / 3 - 1e-6, BIRTH)  # end of Punarvasu
    after = calculate_vimshottari(280 / 3 + 1e-6, BIRTH)  # start of Pushya
    assert (before.balance.lord, after.balance.lord) == ("jupiter", "saturn")
    assert before.balance.remaining < timedelta(days=1) / US
    assert after.balance.remaining > timedelta(days=19 * 365.25 - 1) / US


# --- Calendar: leap years and multi-decade periods ---------------------------


def test_leap_day_birth_and_period_spanning_leap_years():
    birth = datetime(2020, 2, 29, tzinfo=UTC)
    timeline = calculate_vimshottari(0.0, birth)  # full Ketu Mahadasha from birth
    ketu, venus = timeline.mahadashas[:2]
    assert from_microseconds(ketu.start) == birth
    # 7 x 365.25 = 2556.75 days, independent of how many 29 Februaries occur.
    assert from_microseconds(ketu.end) == birth + timedelta(days=2556.75)
    assert from_microseconds(ketu.end) == datetime(2027, 2, 28, 18, tzinfo=UTC)
    assert from_microseconds(venus.end) == datetime(2047, 2, 28, 18, tzinfo=UTC)


def test_savana_years_are_exactly_360_days():
    birth = datetime(2020, 2, 29, tzinfo=UTC)
    timeline = calculate_vimshottari(0.0, birth, DashaYear.SAVANA)
    assert from_microseconds(timeline.mahadashas[0].end) == birth + timedelta(days=2520)


def test_period_spanning_multiple_decades_is_exact_to_the_microsecond():
    timeline = calculate_vimshottari(93.9835379917483, datetime(1947, 8, 14, 18, 30, tzinfo=UTC))
    venus = next(md for md in timeline.mahadashas if md.lord == "venus")
    start, end = from_microseconds(venus.start), from_microseconds(venus.end)
    assert start.year == 1989 and end.year == 2009
    assert end - start == timedelta(days=7305)  # 20 x 365.25
    assert sum(ad.duration for ad in subperiods(venus)) == venus.duration


def test_microsecond_conversion_round_trips_far_from_the_epoch():
    for moment in (
        datetime(1780, 3, 1, 12, 0, 0, 1, tzinfo=UTC),
        datetime(2240, 12, 31, 23, 59, 59, 999999, tzinfo=UTC),
    ):
        assert from_microseconds(to_microseconds(moment)) == moment
    with pytest.raises(ValueError):
        to_microseconds(datetime(2000, 1, 1))


# --- Active period ------------------------------------------------------------


def test_active_period_lookup_uses_half_open_intervals():
    timeline = calculate_vimshottari(93.9835379917483, BIRTH)
    md1 = timeline.mahadashas[1]
    at_boundary = timeline.active(md1.start)
    assert at_boundary[0] == md1
    assert [p.level for p in at_boundary] == [1, 2, 3]
    assert at_boundary[1].start == md1.start and at_boundary[2].start == md1.start
    just_before = timeline.active(md1.start - 1)
    assert just_before[0] == timeline.mahadashas[0]


def test_active_period_is_none_before_birth_and_after_timeline():
    timeline = calculate_vimshottari(93.9835379917483, BIRTH)
    assert timeline.active(timeline.birth - 1) is None
    assert timeline.active(timeline.end) is None
    assert timeline.active(timeline.birth)[0] == timeline.mahadashas[0]


def test_period_at_path_matches_nested_subperiods():
    timeline = calculate_vimshottari(93.9835379917483, BIRTH)
    assert timeline.period_at((3, 4, 5)) == subperiods(subperiods(timeline.mahadashas[3])[4])[5]
    with pytest.raises(IndexError):
        timeline.period_at((1, 2, 3, 4))


# --- Traditional notation -------------------------------------------------------


@pytest.mark.parametrize(
    ("years", "expected"),
    [
        (Fraction(361, 120), (3, 0, 3)),  # Saturn-Saturn
        (Fraction(49, 120), (0, 4, 27)),  # Ketu-Ketu
        (Fraction(20), (20, 0, 0)),
        (Fraction(1, 720), (0, 0, 0)),  # half a notation day rounds half to even -> 0
        (Fraction(3, 720), (0, 0, 2)),  # 1.5 notation days -> 2
    ],
)
@pytest.mark.parametrize("convention", list(DashaYear))
def test_traditional_ymd_notation(years, expected, convention):
    year = year_length_us(convention)
    assert traditional_ymd(int(years * year), year) == expected

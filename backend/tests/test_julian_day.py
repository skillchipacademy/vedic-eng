"""Julian Day conversion against Meeus, *Astronomical Algorithms* (2nd ed.), ch. 7.

Expected values are the worked examples/table in that chapter, not values
produced by this code. Tolerance: 1e-6 day (0.0864 s).
"""

from datetime import UTC, datetime, timedelta

import pytest
import swisseph as swe

from app.astrology.ephemeris.time import julian_day_from_utc

TOLERANCE_DAYS = 1e-6

MEEUS_EXAMPLES = [
    # (calendar date as datetime UTC, expected JD)
    (datetime(2000, 1, 1, 12, tzinfo=UTC), 2451545.0),
    (datetime(1957, 10, 4, tzinfo=UTC) + timedelta(days=0.81), 2436116.31),  # Example 7.a
    (datetime(1987, 1, 27, tzinfo=UTC), 2446822.5),
    (datetime(1987, 6, 19, 12, tzinfo=UTC), 2446966.0),
    (datetime(1988, 1, 27, tzinfo=UTC), 2447187.5),
    (datetime(1988, 6, 19, 12, tzinfo=UTC), 2447332.0),
    (datetime(1900, 1, 1, tzinfo=UTC), 2415020.5),
    (datetime(1600, 1, 1, tzinfo=UTC), 2305447.5),
    (datetime(1600, 12, 31, tzinfo=UTC), 2305812.5),
]


@pytest.mark.parametrize(("moment", "expected"), MEEUS_EXAMPLES)
def test_julian_day_matches_meeus(moment, expected):
    assert julian_day_from_utc(moment) == pytest.approx(expected, abs=TOLERANCE_DAYS)


def test_julian_day_uses_utc_instant_not_wall_clock():
    from zoneinfo import ZoneInfo

    ist = datetime(2000, 1, 1, 17, 30, tzinfo=ZoneInfo("Asia/Kolkata"))
    assert julian_day_from_utc(ist) == pytest.approx(2451545.0, abs=TOLERANCE_DAYS)


def test_julian_day_rejects_naive_datetime():
    with pytest.raises(ValueError):
        julian_day_from_utc(datetime(2000, 1, 1, 12))


@pytest.mark.parametrize(("moment", "_"), MEEUS_EXAMPLES)
def test_agrees_with_swiss_ephemeris_julday(moment, _):
    """Cross-check (consistency, not an independent reference)."""
    hours = moment.hour + moment.minute / 60 + moment.second / 3600 + moment.microsecond / 3.6e9
    expected = swe.julday(moment.year, moment.month, moment.day, hours, swe.GREG_CAL)
    assert julian_day_from_utc(moment) == pytest.approx(expected, abs=TOLERANCE_DAYS)

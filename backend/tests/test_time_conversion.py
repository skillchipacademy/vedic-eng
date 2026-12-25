"""Local birth time -> UTC, including historical offsets and DST edge cases.

Expected offsets come from the IANA tz database source ("asia", "europe",
"northamerica" files), e.g. for Asia/Kolkata:
  5:53:28 LMT -1854 Jun 28; 5:53:20 HMT -1870; 5:21:10 MMT -1906;
  5:30 IST -1941 Oct; +06:30 -1942 May 15; 5:30 IST -1942 Sep;
  +06:30 -1945 Oct 15; 5:30 IST thereafter.
"""

from datetime import UTC, date, datetime, time, timedelta

import pytest

from app.astrology.ephemeris.time import (
    AmbiguityResolution,
    AmbiguousLocalTimeError,
    NonexistentLocalTimeError,
    UnknownTimeZoneError,
    format_utc_offset,
    resolve_local_time,
)


def offset_of(d, t, tz, **kw):
    return format_utc_offset(resolve_local_time(d, t, tz, **kw).utc_offset)


@pytest.mark.parametrize(
    ("day", "expected_offset", "label"),
    [
        (date(1800, 6, 1), "+05:53:28", "Local Mean Time (pre-1854)"),
        (date(1900, 1, 1), "+05:21:10", "Madras Mean Time (1870-1906)"),
        (date(1930, 1, 1), "+05:30", "IST"),
        (date(1942, 1, 1), "+06:30", "war time (Oct 1941 - May 1942)"),
        (date(1942, 7, 1), "+05:30", "IST interlude (May - Sep 1942)"),
        (date(1943, 6, 1), "+06:30", "war time (Sep 1942 - Oct 1945)"),
        (date(1946, 1, 1), "+05:30", "IST"),
        (date(2024, 6, 1), "+05:30", "IST"),
    ],
)
def test_asia_kolkata_historical_offsets(day, expected_offset, label):
    assert offset_of(day, time(12, 0), "Asia/Kolkata") == expected_offset, label


def test_ist_conversion_to_utc():
    resolved = resolve_local_time(date(1990, 5, 10), time(10, 30), "Asia/Kolkata")
    assert resolved.utc == datetime(1990, 5, 10, 5, 0, tzinfo=UTC)
    assert resolved.dst_offset == timedelta(0)
    assert not resolved.was_ambiguous


def test_conversion_crosses_date_line_backwards():
    resolved = resolve_local_time(date(1947, 8, 15), time(0, 0), "Asia/Kolkata")
    assert resolved.utc == datetime(1947, 8, 14, 18, 30, tzinfo=UTC)


@pytest.mark.parametrize(
    ("day", "expected"),
    [(date(1985, 6, 1), "+05:30"), (date(1990, 6, 1), "+05:45")],
)
def test_nepal_offset_change_1986(day, expected):
    assert offset_of(day, time(12, 0), "Asia/Kathmandu") == expected


@pytest.mark.parametrize("day", [date(1970, 1, 15), date(1970, 7, 1)])
def test_british_standard_time_1968_1971_was_utc_plus_one_all_year(day):
    assert offset_of(day, time(12, 0), "Europe/London") == "+01:00"


def test_london_winter_offset_outside_bst_experiment():
    assert offset_of(date(1975, 1, 15), time(12, 0), "Europe/London") == "+00:00"


def test_nonexistent_time_in_spring_forward_gap_is_rejected():
    with pytest.raises(NonexistentLocalTimeError):
        resolve_local_time(date(2021, 3, 14), time(2, 30), "America/New_York")


def test_ambiguous_time_requires_explicit_choice():
    with pytest.raises(AmbiguousLocalTimeError) as info:
        resolve_local_time(date(2021, 11, 7), time(1, 30), "America/New_York")
    assert info.value.earlier.utcoffset() == timedelta(hours=-4)
    assert info.value.later.utcoffset() == timedelta(hours=-5)


@pytest.mark.parametrize(
    ("choice", "expected_utc"),
    [
        (AmbiguityResolution.EARLIER, datetime(2021, 11, 7, 5, 30, tzinfo=UTC)),
        (AmbiguityResolution.LATER, datetime(2021, 11, 7, 6, 30, tzinfo=UTC)),
    ],
)
def test_ambiguous_time_resolution(choice, expected_utc):
    resolved = resolve_local_time(date(2021, 11, 7), time(1, 30), "America/New_York", choice)
    assert resolved.utc == expected_utc
    assert resolved.was_ambiguous


def test_dst_flag_reported():
    summer = resolve_local_time(date(2021, 7, 1), time(12, 0), "America/New_York")
    winter = resolve_local_time(date(2021, 1, 15), time(12, 0), "America/New_York")
    assert summer.dst_offset == timedelta(hours=1)
    assert winter.dst_offset == timedelta(0)


def test_unknown_timezone():
    with pytest.raises(UnknownTimeZoneError):
        resolve_local_time(date(2000, 1, 1), time(0, 0), "Mars/Olympus_Mons")

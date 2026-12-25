"""Civil birth time -> UTC -> Julian Day.

Local wall-clock times are interpreted with the IANA tz database through
`zoneinfo`, which carries historical offsets (e.g. India's +06:30 war time
in 1942-45) and daylight-saving rules.

Wall-clock times can be:
- nonexistent: skipped by a forward DST transition -> always rejected;
- ambiguous: repeated by a backward transition -> rejected unless the caller
  chooses the earlier (first) or later (second) occurrence.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from enum import StrEnum
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

UNIX_EPOCH_JD = 2440587.5
SECONDS_PER_DAY = 86400.0


class AmbiguityResolution(StrEnum):
    EARLIER = "earlier"
    LATER = "later"


class BirthTimeError(ValueError):
    code = "invalid_birth_time"


class UnknownTimeZoneError(BirthTimeError):
    code = "unknown_timezone"


class NonexistentLocalTimeError(BirthTimeError):
    code = "nonexistent_local_time"


class AmbiguousLocalTimeError(BirthTimeError):
    code = "ambiguous_local_time"

    def __init__(self, message: str, earlier: datetime, later: datetime):
        super().__init__(message)
        self.earlier = earlier
        self.later = later


@dataclass(frozen=True)
class ResolvedBirthTime:
    local: datetime  # aware, in the birth time zone
    utc: datetime  # aware, UTC
    timezone: str
    utc_offset: timedelta
    dst_offset: timedelta | None
    tz_abbreviation: str | None
    was_ambiguous: bool


def load_timezone(name: str) -> ZoneInfo:
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise UnknownTimeZoneError(f"Unknown IANA time zone: {name!r}") from exc


def _roundtrips(candidate: datetime) -> bool:
    back = candidate.astimezone(UTC).astimezone(candidate.tzinfo)
    return back.replace(tzinfo=None) == candidate.replace(tzinfo=None)


def resolve_local_time(
    birth_date: date,
    birth_time: time,
    timezone: str,
    ambiguity: AmbiguityResolution | None = None,
) -> ResolvedBirthTime:
    tz = load_timezone(timezone)
    naive = datetime.combine(birth_date, birth_time.replace(tzinfo=None))
    first = naive.replace(tzinfo=tz, fold=0)
    second = naive.replace(tzinfo=tz, fold=1)

    if not _roundtrips(first) and not _roundtrips(second):
        raise NonexistentLocalTimeError(
            f"{naive.isoformat(sep=' ')} does not exist in {timezone} "
            "(clocks were moved forward). Please check the birth time."
        )

    ambiguous = first.utcoffset() != second.utcoffset()
    if ambiguous:
        if ambiguity is None:
            raise AmbiguousLocalTimeError(
                f"{naive.isoformat(sep=' ')} occurred twice in {timezone} "
                "(clocks were moved back). Choose the earlier or later occurrence.",
                earlier=first,
                later=second,
            )
        chosen = first if ambiguity is AmbiguityResolution.EARLIER else second
    else:
        chosen = first

    return ResolvedBirthTime(
        local=chosen,
        utc=chosen.astimezone(UTC),
        timezone=timezone,
        utc_offset=chosen.utcoffset() or timedelta(0),
        dst_offset=chosen.dst(),
        tz_abbreviation=chosen.tzname(),
        was_ambiguous=ambiguous,
    )


def julian_day_from_utc(moment: datetime) -> float:
    """Julian Day (UT) for an aware datetime; proleptic Gregorian calendar."""
    if moment.tzinfo is None:
        raise ValueError("julian_day_from_utc requires a timezone-aware datetime")
    utc = moment.astimezone(UTC)
    epoch = datetime(1970, 1, 1, tzinfo=UTC)
    return UNIX_EPOCH_JD + (utc - epoch) / timedelta(days=1)


def format_utc_offset(offset: timedelta) -> str:
    total = int(offset.total_seconds())
    sign = "+" if total >= 0 else "-"
    hours, rem = divmod(abs(total), 3600)
    minutes, seconds = divmod(rem, 60)
    text = f"{sign}{hours:02d}:{minutes:02d}"
    return f"{text}:{seconds:02d}" if seconds else text

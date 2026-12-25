"""Vimshottari Dasha: a 120-year cycle of planetary periods keyed to the Moon.

Time model
- Instants are integer microseconds since 1970-01-01T00:00Z (UTC). Python
  integers are unbounded, so all arithmetic on them is exact.
- One Dasha year is a configurable number of days (`DashaYear`). For both
  supported conventions every Mahadasha, Antardasha and Pratyantardasha length
  is an exact whole number of microseconds.
- The only inexact step is the birth balance: the Moon's elapsed fraction of its
  Nakshatra (an exact rational value of the binary Moon longitude) times the
  birth Mahadasha length, rounded once to the nearest microsecond, half to even.
- Every other boundary is parent start + exact rational offset, so sub-periods
  tile their parent with no gaps, overlaps or accumulated drift.
- Intervals are half-open: start inclusive, end exclusive.

Local (civil) time is used only for display, never in this arithmetic.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from fractions import Fraction

from app.astrology.kundli.engine import PLANET_NAMES
from app.astrology.nakshatra import (
    ARCMIN_PER_NAKSHATRA,
    NAKSHATRAS,
    NakshatraInfo,
    NakshatraPosition,
    nakshatra_of,
)
from app.astrology.zodiac import normalize_degrees

DASHA_ENGINE_VERSION = "3.0.0"

TOTAL_YEARS = 120
MICROSECONDS_PER_DAY = 86_400_000_000
EPOCH = datetime(1970, 1, 1, tzinfo=UTC)

# One full cycle after the (partly elapsed) birth Mahadasha, plus a repeat of
# the birth lord, guarantees coverage of at least 120 Dasha years after birth.
MAHADASHA_COUNT = 10

MAHADASHA, ANTARDASHA, PRATYANTARDASHA = 1, 2, 3
LEVEL_NAMES = {MAHADASHA: "mahadasha", ANTARDASHA: "antardasha", PRATYANTARDASHA: "pratyantardasha"}

DASHA_YEARS: dict[str, int] = {
    "ketu": 7,
    "venus": 20,
    "sun": 6,
    "moon": 10,
    "mars": 7,
    "rahu": 18,
    "jupiter": 16,
    "saturn": 19,
    "mercury": 17,
}


class DashaYear(StrEnum):
    JULIAN = "julian_365_25"
    SAVANA = "savana_360"


YEAR_LENGTH_DAYS: dict[DashaYear, Fraction] = {
    DashaYear.JULIAN: Fraction(1461, 4),
    DashaYear.SAVANA: Fraction(360),
}

_PLANET_ID_BY_NAME = {names[0]: pid for pid, names in PLANET_NAMES.items()}


def _sequence_from_nakshatras() -> tuple[str, ...]:
    """The lord order is defined once, by the Nakshatra table (Ashwini = Ketu ...)."""
    lords = [_PLANET_ID_BY_NAME[n.lord] for n in NAKSHATRAS]
    sequence = tuple(lords[:9])
    if any(lord != sequence[i % 9] for i, lord in enumerate(lords)):
        raise RuntimeError("Nakshatra lords must repeat the nine-lord Vimshottari sequence")
    if set(sequence) != set(DASHA_YEARS) or sum(DASHA_YEARS.values()) != TOTAL_YEARS:
        raise RuntimeError("Vimshottari years must cover the nine lords and total 120")
    return sequence


SEQUENCE: tuple[str, ...] = _sequence_from_nakshatras()


def year_length_us(convention: DashaYear) -> int:
    value = YEAR_LENGTH_DAYS[convention] * MICROSECONDS_PER_DAY
    if value.denominator != 1:
        raise RuntimeError("Dasha year length must be a whole number of microseconds")
    return int(value)


def to_microseconds(moment: datetime) -> int:
    if moment.tzinfo is None:
        raise ValueError("Dasha calculations require a timezone-aware datetime")
    delta = moment - EPOCH
    return (delta.days * 86_400 + delta.seconds) * 1_000_000 + delta.microseconds


def from_microseconds(instant: int) -> datetime:
    return EPOCH + timedelta(microseconds=instant)


def lord_of(nakshatra: NakshatraInfo) -> str:
    return _PLANET_ID_BY_NAME[nakshatra.lord]


def sequence_from(lord: str) -> tuple[str, ...]:
    i = SEQUENCE.index(lord)
    return SEQUENCE[i:] + SEQUENCE[:i]


def nakshatra_progress(moon_longitude: float) -> tuple[NakshatraPosition, Fraction]:
    """Nakshatra of the Moon and the exact elapsed fraction of it, in [0, 1).

    The Nakshatra comes from the shared classifier (so it always matches the
    chart). The fraction is computed from the exact binary value of the
    unrounded longitude. A Moon within the classifier's 1e-9 arcminute noise
    tolerance below a boundary is classified into the next Nakshatra; its tiny
    negative offset is clamped to the start of that Nakshatra.
    """
    position = nakshatra_of(moon_longitude)
    span = Fraction(ARCMIN_PER_NAKSHATRA, 60)
    start = span * (position.nakshatra.number - 1)
    offset = Fraction(normalize_degrees(moon_longitude)) - start
    if offset > 180:  # just below 360° classified as Ashwini
        offset -= 360
    fraction = min(max(offset / span, Fraction(0)), Fraction(1))
    return position, fraction


@dataclass(frozen=True)
class DashaPeriod:
    lord: str
    level: int
    path: tuple[int, ...]  # 0-based indices from the Mahadasha down
    start: int  # microseconds since epoch, inclusive
    end: int  # microseconds since epoch, exclusive
    nominal_years: Fraction  # exact length in Dasha years

    @property
    def duration(self) -> int:
        return self.end - self.start

    def contains(self, instant: int) -> bool:
        return self.start <= instant < self.end


def subperiods(parent: DashaPeriod) -> tuple[DashaPeriod, ...]:
    """The nine sub-periods of a period, starting with the parent's own lord."""
    if parent.level >= PRATYANTARDASHA:
        raise ValueError("Sub-periods are calculated down to Pratyantardasha only")
    children = []
    start = parent.start
    cumulative = 0
    for index, lord in enumerate(sequence_from(parent.lord)):
        cumulative += DASHA_YEARS[lord]
        end = parent.start + round(Fraction(parent.duration * cumulative, TOTAL_YEARS))
        children.append(
            DashaPeriod(
                lord=lord,
                level=parent.level + 1,
                path=(*parent.path, index),
                start=start,
                end=end,
                nominal_years=parent.nominal_years * DASHA_YEARS[lord] / TOTAL_YEARS,
            )
        )
        start = end
    return tuple(children)


@dataclass(frozen=True)
class BirthBalance:
    lord: str
    nakshatra: NakshatraPosition
    fraction_elapsed: Fraction
    elapsed: int  # microseconds of the birth Mahadasha before birth
    remaining: int  # microseconds from birth to the end of the birth Mahadasha


@dataclass(frozen=True)
class VimshottariTimeline:
    convention: DashaYear
    year_length: int  # microseconds per Dasha year
    birth: int  # microseconds since epoch
    moon_longitude: float
    balance: BirthBalance
    mahadashas: tuple[DashaPeriod, ...]

    @property
    def start(self) -> int:
        return self.mahadashas[0].start

    @property
    def end(self) -> int:
        return self.mahadashas[-1].end

    def period_at(self, path: tuple[int, ...]) -> DashaPeriod:
        if not 1 <= len(path) <= PRATYANTARDASHA:
            raise IndexError("Period path must have 1 to 3 indices")
        period = self.mahadashas[path[0]]
        for index in path[1:]:
            period = subperiods(period)[index]
        return period

    def active(self, instant: int) -> tuple[DashaPeriod, ...] | None:
        """Mahadasha, Antardasha and Pratyantardasha containing an instant.

        None before birth or after the generated timeline.
        """
        if instant < self.birth or instant >= self.end:
            return None
        chain = [next(p for p in self.mahadashas if p.contains(instant))]
        while chain[-1].level < PRATYANTARDASHA:
            chain.append(next(p for p in subperiods(chain[-1]) if p.contains(instant)))
        return tuple(chain)


def calculate_vimshottari(
    moon_longitude: float,
    birth_utc: datetime,
    convention: DashaYear = DashaYear.JULIAN,
) -> VimshottariTimeline:
    position, fraction = nakshatra_progress(moon_longitude)
    lord = lord_of(position.nakshatra)
    year = year_length_us(convention)
    birth = to_microseconds(birth_utc)

    birth_length = DASHA_YEARS[lord] * year
    elapsed = round(fraction * birth_length)

    mahadashas = []
    start = birth - elapsed
    for index, md_lord in enumerate((sequence_from(lord) * 2)[:MAHADASHA_COUNT]):
        end = start + DASHA_YEARS[md_lord] * year
        mahadashas.append(
            DashaPeriod(
                lord=md_lord,
                level=MAHADASHA,
                path=(index,),
                start=start,
                end=end,
                nominal_years=Fraction(DASHA_YEARS[md_lord]),
            )
        )
        start = end

    return VimshottariTimeline(
        convention=convention,
        year_length=year,
        birth=birth,
        moon_longitude=moon_longitude,
        balance=BirthBalance(
            lord=lord,
            nakshatra=position,
            fraction_elapsed=fraction,
            elapsed=elapsed,
            remaining=birth_length - elapsed,
        ),
        mahadashas=tuple(mahadashas),
    )


def traditional_ymd(duration: int, year_length: int) -> tuple[int, int, int]:
    """Years, months, days in the traditional notation of printed Dasha tables.

    1 year = 12 months and 1 month = 30 notation days (1/360 Dasha year), for
    either year convention; whole notation days are rounded half to even.
    """
    notation_days = round(Fraction(duration * 360, year_length))
    years, rest = divmod(notation_days, 360)
    months, days = divmod(rest, 30)
    return years, months, days

from __future__ import annotations

from datetime import date, datetime, time
from functools import lru_cache
from typing import Literal
from zoneinfo import available_timezones

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.astrology.dasha.vimshottari import MAHADASHA_COUNT, DashaYear
from app.astrology.ephemeris.swiss import Ayanamsa, NodeType
from app.astrology.ephemeris.time import AmbiguityResolution
from app.astrology.interpretations.chart_facts import ChartFacts
from app.astrology.interpretations.engine import DEFAULT_SECTIONS, SUPPORTED_SECTIONS

MIN_BIRTH_DATE = date(1800, 1, 1)
MAX_BIRTH_DATE = date(2100, 12, 31)
MAX_ABS_LATITUDE = 89.9
MIN_EVALUATION_YEAR = 1700
MAX_EVALUATION_YEAR = 2300
MAX_PRATYANTARDASHA_REQUESTS = 12


@lru_cache(maxsize=1)
def _known_timezones() -> frozenset[str]:
    return frozenset(available_timezones())


class CalculationSettingsIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ayanamsa: Ayanamsa = Ayanamsa.LAHIRI
    node_type: NodeType = NodeType.MEAN


class BirthDetailsIn(BaseModel):
    """Birth moment and place shared by every chart-based endpoint."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    birth_date: date
    birth_time: time
    latitude: float = Field(ge=-MAX_ABS_LATITUDE, le=MAX_ABS_LATITUDE, allow_inf_nan=False)
    longitude: float = Field(ge=-180.0, le=180.0, allow_inf_nan=False)
    timezone: str = Field(min_length=1, max_length=64)
    ambiguous_time_resolution: AmbiguityResolution | None = None
    settings: CalculationSettingsIn = Field(default_factory=CalculationSettingsIn)

    @field_validator("birth_date")
    @classmethod
    def _date_in_supported_range(cls, value: date) -> date:
        if not MIN_BIRTH_DATE <= value <= MAX_BIRTH_DATE:
            raise ValueError(
                f"Birth date must be between {MIN_BIRTH_DATE.isoformat()} "
                f"and {MAX_BIRTH_DATE.isoformat()}"
            )
        return value

    @field_validator("birth_time")
    @classmethod
    def _time_is_local(cls, value: time) -> time:
        if value.tzinfo is not None:
            raise ValueError("Birth time must be local wall-clock time without a UTC offset")
        return value

    @field_validator("timezone")
    @classmethod
    def _timezone_is_iana(cls, value: str) -> str:
        if value not in _known_timezones():
            raise ValueError("Unknown time zone; use an IANA name such as Asia/Kolkata")
        return value


class KundliGenerateRequest(BirthDetailsIn):
    name: str = Field(min_length=1, max_length=100)
    place_name: str | None = Field(default=None, max_length=200)


class PeriodRefIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mahadasha: int = Field(ge=0, le=MAHADASHA_COUNT - 1)
    antardasha: int = Field(ge=0, le=8)


class DashaOptionsIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    year_convention: DashaYear = DashaYear.JULIAN
    evaluation_datetime: datetime | None = None
    include_antardashas: bool = True
    pratyantardasha_for: list[PeriodRefIn] = Field(
        default_factory=list, max_length=MAX_PRATYANTARDASHA_REQUESTS
    )

    @field_validator("evaluation_datetime")
    @classmethod
    def _evaluation_is_aware_and_in_range(cls, value: datetime | None) -> datetime | None:
        if value is None:
            return value
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError(
                "Evaluation datetime must include a UTC offset, e.g. 2026-01-01T00:00Z"
            )
        if not MIN_EVALUATION_YEAR <= value.year <= MAX_EVALUATION_YEAR:
            raise ValueError(
                f"Evaluation year must be between {MIN_EVALUATION_YEAR} and {MAX_EVALUATION_YEAR}"
            )
        return value

    @model_validator(mode="after")
    def _pratyantardasha_needs_antardashas(self) -> DashaOptionsIn:
        if self.pratyantardasha_for and not self.include_antardashas:
            raise ValueError("pratyantardasha_for requires include_antardashas to be true")
        return self


class VimshottariRequest(BirthDetailsIn):
    dasha: DashaOptionsIn = Field(default_factory=DashaOptionsIn)


class InterpretationRequestIn(BaseModel):
    """Request for `/interpretation/kundli`. No birth date, time or location.

    `chart` is copied by the client from an existing `/kundli/generate`
    response; nothing is recalculated.
    """

    model_config = ConfigDict(extra="forbid")

    chart: ChartFacts
    # Allow-list mirrors `SUPPORTED_SECTIONS` (4 sections, Stage 2C). The
    # *default* when `sections` is omitted stays at `DEFAULT_SECTIONS` (the
    # original 2 sections) so existing clients see an unchanged response
    # shape (Stage 2C, requirement 15).
    sections: list[Literal["lagna", "houses", "moon_sign", "nakshatra"]] = Field(
        default_factory=lambda: list(DEFAULT_SECTIONS),
        min_length=1,
        max_length=len(SUPPORTED_SECTIONS),
    )
    locale: Literal["en"] = "en"

    @field_validator("sections")
    @classmethod
    def _sections_are_unique(cls, value: list[str]) -> list[str]:
        if len(set(value)) != len(value):
            raise ValueError("sections must not contain duplicate values")
        return value

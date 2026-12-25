"""Deterministic Kundli calculation (no interpretation)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, time

from app.astrology.ephemeris.swiss import Ayanamsa, NodeType, SwissEphemeris
from app.astrology.ephemeris.time import (
    AmbiguityResolution,
    ResolvedBirthTime,
    julian_day_from_utc,
    resolve_local_time,
)
from app.astrology.kundli.houses import house_of_sign, house_signs
from app.astrology.nakshatra import NakshatraPosition, nakshatra_of
from app.astrology.zodiac import Sign, degree_in_sign, sign_of

ENGINE_VERSION = "2.0.0"

PLANET_ORDER = ("sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn", "rahu", "ketu")
PLANET_NAMES = {
    "sun": ("Sun", "Surya", "सूर्य", "Su"),
    "moon": ("Moon", "Chandra", "चन्द्र", "Mo"),
    "mars": ("Mars", "Mangala", "मंगल", "Ma"),
    "mercury": ("Mercury", "Budha", "बुध", "Me"),
    "jupiter": ("Jupiter", "Guru", "गुरु", "Ju"),
    "venus": ("Venus", "Shukra", "शुक्र", "Ve"),
    "saturn": ("Saturn", "Shani", "शनि", "Sa"),
    "rahu": ("Rahu", "Rahu", "राहु", "Ra"),
    "ketu": ("Ketu", "Ketu", "केतु", "Ke"),
}
# The Sun and Moon never appear retrograde from Earth.
_NO_RETROGRADE = frozenset({"sun", "moon"})


@dataclass(frozen=True)
class BirthInput:
    name: str
    birth_date: date
    birth_time: time
    latitude: float
    longitude: float
    timezone: str
    place_name: str | None = None
    ambiguity: AmbiguityResolution | None = None


@dataclass(frozen=True)
class CalculationSettings:
    ayanamsa: Ayanamsa = Ayanamsa.LAHIRI
    node_type: NodeType = NodeType.MEAN


@dataclass(frozen=True)
class PointPosition:
    longitude: float
    sign: Sign
    degree_in_sign: float
    nakshatra: NakshatraPosition


@dataclass(frozen=True)
class PlanetPosition:
    id: str
    position: PointPosition
    latitude: float
    speed: float
    is_retrograde: bool | None
    house: int


@dataclass(frozen=True)
class House:
    number: int
    sign: Sign
    planets: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Kundli:
    birth: BirthInput
    time: ResolvedBirthTime
    jd_ut: float
    settings: CalculationSettings
    ayanamsa_value: float
    ephemeris: str
    lagna: PointPosition
    planets: list[PlanetPosition]
    houses: list[House]

    @property
    def moon(self) -> PlanetPosition:
        return next(p for p in self.planets if p.id == "moon")


def point(longitude: float) -> PointPosition:
    return PointPosition(
        longitude=longitude,
        sign=sign_of(longitude),
        degree_in_sign=degree_in_sign(longitude),
        nakshatra=nakshatra_of(longitude),
    )


def generate_kundli(
    birth: BirthInput,
    settings: CalculationSettings,
    ephemeris: SwissEphemeris,
) -> Kundli:
    resolved = resolve_local_time(
        birth.birth_date, birth.birth_time, birth.timezone, birth.ambiguity
    )
    jd_ut = julian_day_from_utc(resolved.utc)
    snap = ephemeris.snapshot(
        jd_ut, birth.latitude, birth.longitude, settings.ayanamsa, settings.node_type
    )

    lagna = point(snap.ascendant)
    asc_sign = lagna.sign.number

    planets = []
    for pid in PLANET_ORDER:
        body = snap.bodies[pid]
        pos = point(body.longitude)
        planets.append(
            PlanetPosition(
                id=pid,
                position=pos,
                latitude=body.latitude,
                speed=body.speed_longitude,
                is_retrograde=None if pid in _NO_RETROGRADE else body.speed_longitude < 0,
                house=house_of_sign(pos.sign.number, asc_sign),
            )
        )

    houses = []
    for number, sign_number in enumerate(house_signs(asc_sign), start=1):
        houses.append(
            House(
                number=number,
                sign=sign_of((sign_number - 1) * 30.0),
                planets=[p.id for p in planets if p.house == number],
            )
        )

    return Kundli(
        birth=birth,
        time=resolved,
        jd_ut=jd_ut,
        settings=settings,
        ayanamsa_value=snap.ayanamsa,
        ephemeris=snap.ephemeris,
        lagna=lagna,
        planets=planets,
        houses=houses,
    )

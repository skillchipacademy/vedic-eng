"""Thin adapter around Swiss Ephemeris (pysweph, `import swisseph`).

This is the only module that talks to Swiss Ephemeris. The library keeps
global state (sidereal mode, ephemeris path), so every call sequence runs
under a process-wide lock.

Conventions (see docs/calculation-settings.md):
- geocentric, apparent positions (light-time, aberration, deflection,
  nutation), ecliptic and equinox of date;
- sidereal positions = apparent tropical longitude - true Ayanamsa
  (Ayanamsa including nutation), as computed by SEFLG_SIDEREAL;
- Moshier analytical ephemeris unless a Swiss Ephemeris data path is set.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass
from enum import StrEnum

import swisseph as swe

from app.astrology.zodiac import normalize_degrees

_LOCK = threading.Lock()


class NodeType(StrEnum):
    MEAN = "mean"
    TRUE = "true"


class Ayanamsa(StrEnum):
    LAHIRI = "lahiri"


_AYANAMSA_MODES = {Ayanamsa.LAHIRI: swe.SIDM_LAHIRI}

PLANET_IDS = {
    "sun": swe.SUN,
    "moon": swe.MOON,
    "mars": swe.MARS,
    "mercury": swe.MERCURY,
    "jupiter": swe.JUPITER,
    "venus": swe.VENUS,
    "saturn": swe.SATURN,
}
_NODE_IDS = {NodeType.MEAN: swe.MEAN_NODE, NodeType.TRUE: swe.TRUE_NODE}


class EphemerisError(RuntimeError):
    pass


@dataclass(frozen=True)
class BodyPosition:
    longitude: float  # degrees, [0, 360)
    latitude: float  # degrees
    speed_longitude: float  # degrees/day (negative = retrograde)


@dataclass(frozen=True)
class EphemerisSnapshot:
    jd_ut: float
    ayanamsa: float  # true Ayanamsa in degrees
    bodies: dict[str, BodyPosition]  # sidereal, includes "rahu" and "ketu"
    ascendant: float  # sidereal degrees
    ephemeris: str  # "moshier" or "swiss"


def library_version() -> str:
    return swe.version


class SwissEphemeris:
    def __init__(self, ephemeris_path: str | None = None):
        self._path = ephemeris_path or None
        self._ephe_flag = swe.FLG_SWIEPH if self._path else swe.FLG_MOSEPH

    @property
    def ephemeris_name(self) -> str:
        return "swiss" if self._path else "moshier"

    def _check_source(self, retflag: int) -> None:
        if not retflag & self._ephe_flag:
            raise EphemerisError(
                "Swiss Ephemeris fell back to a different ephemeris than configured; "
                "check the ephemeris data path."
            )

    def _calc(self, jd_ut: float, body: int, flags: int) -> BodyPosition:
        try:
            values, retflag, message = swe.calc_ut(jd_ut, body, flags)
        except swe.Error as exc:
            raise EphemerisError(str(exc)) from exc
        self._check_source(retflag)
        lon, lat, _dist, speed_lon, *_ = values
        return BodyPosition(normalize_degrees(lon), lat, speed_lon)

    def _prepare(self, ayanamsa: Ayanamsa) -> None:
        if self._path:
            swe.set_ephe_path(self._path)
        swe.set_sid_mode(_AYANAMSA_MODES[ayanamsa], 0, 0)

    def tropical_position(self, jd_ut: float, planet: str) -> BodyPosition:
        with _LOCK:
            return self._calc(jd_ut, PLANET_IDS[planet], self._ephe_flag | swe.FLG_SPEED)

    def ayanamsa(self, jd_ut: float, ayanamsa: Ayanamsa = Ayanamsa.LAHIRI) -> float:
        with _LOCK:
            self._prepare(ayanamsa)
            retflag, value = swe.get_ayanamsa_ex_ut(jd_ut, self._ephe_flag)
            self._check_source(retflag)
            return value

    def snapshot(
        self,
        jd_ut: float,
        latitude: float,
        longitude: float,
        ayanamsa: Ayanamsa = Ayanamsa.LAHIRI,
        node_type: NodeType = NodeType.MEAN,
    ) -> EphemerisSnapshot:
        flags = self._ephe_flag | swe.FLG_SPEED | swe.FLG_SIDEREAL
        with _LOCK:
            self._prepare(ayanamsa)
            retflag, ayan = swe.get_ayanamsa_ex_ut(jd_ut, self._ephe_flag)
            self._check_source(retflag)

            bodies = {name: self._calc(jd_ut, pid, flags) for name, pid in PLANET_IDS.items()}
            rahu = self._calc(jd_ut, _NODE_IDS[node_type], flags)
            bodies["rahu"] = rahu
            bodies["ketu"] = BodyPosition(
                normalize_degrees(rahu.longitude + 180.0), -rahu.latitude, rahu.speed_longitude
            )

            try:
                _cusps, ascmc = swe.houses_ex(
                    jd_ut, latitude, longitude, b"W", self._ephe_flag | swe.FLG_SIDEREAL
                )
            except swe.Error as exc:
                raise EphemerisError(str(exc)) from exc

        return EphemerisSnapshot(
            jd_ut=jd_ut,
            ayanamsa=ayan,
            bodies=bodies,
            ascendant=normalize_degrees(ascmc[0]),
            ephemeris=self.ephemeris_name,
        )

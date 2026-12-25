"""Read-only search over a GeoNames place index.

Queries stay in the local SQLite file. This module does not contact the
network and does not load the index into process memory: each search opens a
read-only connection, uses the name index, and fetches only a small candidate
window.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from zoneinfo import available_timezones

from app.services.places_index import SCHEMA_VERSION, name_key, name_prefix_bounds

MAX_RESULTS = 8
MIN_QUERY_LENGTH = 2
MAX_QUERY_LENGTH = 100
# Extra rows so one incompatible record does not crowd out a valid result.
_CANDIDATE_FACTOR = 5

_SEARCH_SQL = """
WITH matched AS (
    SELECT
        p.geoname_id,
        p.name,
        p.country_code,
        p.country_name,
        p.admin1_code,
        p.admin1_name,
        p.latitude,
        p.longitude,
        p.timezone,
        p.population,
        n.name AS matched_name,
        n.kind AS matched_kind,
        CASE WHEN n.name_key = ? THEN 0 ELSE 1 END AS tier,
        ROW_NUMBER() OVER (
            PARTITION BY p.geoname_id
            ORDER BY
                CASE WHEN n.name_key = ? THEN 0 ELSE 1 END,
                CASE n.kind WHEN 'primary' THEN 0 WHEN 'ascii' THEN 1 ELSE 2 END,
                n.name
        ) AS pick
    FROM place_names AS n
    JOIN places AS p ON p.geoname_id = n.geoname_id
    WHERE n.name_key >= ? AND n.name_key < ?
      AND p.latitude BETWEEN ? AND ?
      AND p.longitude BETWEEN -180 AND 180
)
SELECT
    geoname_id, name, country_code, country_name, admin1_code, admin1_name,
    latitude, longitude, timezone, population, matched_name, matched_kind, tier
FROM matched
WHERE pick = 1
ORDER BY tier, population DESC, name, geoname_id
LIMIT ?
"""


class PlacesUnavailableError(RuntimeError):
    """The place index is not configured, missing, or not a readable index."""


@dataclass(frozen=True)
class PlaceMatch:
    geoname_id: int
    name: str
    matched_name: str
    matched_kind: str
    match: str
    country_code: str
    country_name: str
    admin1_code: str
    admin1_name: str
    latitude: float
    longitude: float
    timezone: str
    population: int

    def to_dict(self) -> dict[str, object]:
        return {
            "geoname_id": self.geoname_id,
            "name": self.name,
            "matched_name": self.matched_name,
            "matched_kind": self.matched_kind,
            "match": self.match,
            "country_code": self.country_code,
            "country_name": self.country_name,
            "admin1_code": self.admin1_code,
            "admin1_name": self.admin1_name,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "timezone": self.timezone,
            "population": self.population,
        }


@lru_cache(maxsize=1)
def _known_timezones() -> frozenset[str]:
    return frozenset(available_timezones())


class OfflinePlaceIndex:
    """Search the SQLite index produced by ``build_places_index``."""

    def __init__(self, database: str | Path | None):
        self._database = Path(database) if database else None

    def search(self, query: str, *, limit: int, max_abs_latitude: float) -> list[PlaceMatch]:
        if not 1 <= limit <= MAX_RESULTS:
            raise ValueError(f"limit must be from 1 to {MAX_RESULTS}")
        folded = name_key(query)
        if len(folded) < MIN_QUERY_LENGTH:
            raise ValueError("query is too short")
        lower, upper = name_prefix_bounds(folded)
        connection = self._connect()
        try:
            rows = connection.execute(
                _SEARCH_SQL,
                (
                    folded,
                    folded,
                    lower,
                    upper,
                    -max_abs_latitude,
                    max_abs_latitude,
                    limit * _CANDIDATE_FACTOR,
                ),
            ).fetchall()
        except sqlite3.Error as exc:
            raise PlacesUnavailableError("unreadable") from exc
        finally:
            connection.close()

        timezones = _known_timezones()
        matches: list[PlaceMatch] = []
        for row in rows:
            timezone = row[8]
            if timezone not in timezones:
                continue
            matches.append(
                PlaceMatch(
                    geoname_id=row[0],
                    name=row[1],
                    country_code=row[2],
                    country_name=row[3],
                    admin1_code=row[4],
                    admin1_name=row[5],
                    latitude=row[6],
                    longitude=row[7],
                    timezone=timezone,
                    population=row[9],
                    matched_name=row[10],
                    matched_kind=row[11],
                    match="exact" if row[12] == 0 else "prefix",
                )
            )
            if len(matches) == limit:
                break
        return matches

    def _connect(self) -> sqlite3.Connection:
        if self._database is None or not self._database.is_file():
            raise PlacesUnavailableError("missing")
        uri = f"{self._database.resolve().as_uri()}?mode=ro"
        try:
            connection = sqlite3.connect(uri, uri=True)
        except sqlite3.Error as exc:
            raise PlacesUnavailableError("missing") from exc
        try:
            connection.execute("PRAGMA query_only = ON")
            schema = connection.execute(
                "SELECT value FROM build_info WHERE key = 'schema_version'"
            ).fetchone()
        except sqlite3.Error as exc:
            connection.close()
            raise PlacesUnavailableError("invalid") from exc
        if schema is None or schema[0] != SCHEMA_VERSION:
            connection.close()
            raise PlacesUnavailableError("invalid")
        return connection

"""Build a compact, read-only SQLite place index from a GeoNames cities extract.

The index is built offline from GeoNames dump files (CC BY 4.0). Nothing in
this module contacts a geocoding service. Generated databases are build
artifacts and are not part of the source tree.

Logical content is deterministic for identical inputs: rows are inserted in
geoname-id order, metadata excludes the clock, and source checksums are
SHA-256 of the input bytes. SQLite file bytes can still differ across library
versions, so compare ``iterdump()`` rather than the file hash.
"""

from __future__ import annotations

import hashlib
import math
import os
import sqlite3
import unicodedata
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from zoneinfo import available_timezones

BUILDER_VERSION = "1"
SCHEMA_VERSION = "1"
GEONAMES_ATTRIBUTION = "GeoNames"
GEONAMES_LICENSE = "CC BY 4.0"
GEONAMES_LICENSE_URL = "https://creativecommons.org/licenses/by/4.0/"
GEONAMES_DUMP_URL = "https://download.geonames.org/export/dump/"

# Documented column layout of the GeoNames geoname table / cities1000 extract.
GEONAME_COLUMN_COUNT = 19
_COL_ID = 0
_COL_NAME = 1
_COL_ASCII = 2
_COL_ALTERNATES = 3
_COL_LATITUDE = 4
_COL_LONGITUDE = 5
_COL_FEATURE_CLASS = 6
_COL_FEATURE_CODE = 7
_COL_COUNTRY = 8
_COL_ADMIN1 = 10
_COL_POPULATION = 14
_COL_TIMEZONE = 17
_COL_MODIFIED = 18

class PlacesIndexBuildError(ValueError):
    """The inputs cannot produce an index."""


@dataclass(frozen=True)
class BuildResult:
    output_path: Path
    builder_version: str
    schema_version: str
    dataset_date: str
    source_cities: str
    source_admin1: str
    source_countries: str
    sha256_cities: str
    sha256_admin1: str
    sha256_countries: str
    rows_read: int
    rows_inserted: int
    rows_rejected_malformed: int
    rows_rejected_coordinates: int
    rows_rejected_timezone: int
    rows_rejected_duplicate: int
    names_inserted: int
    unresolved_admin1: int
    unresolved_country: int

    def build_info(self) -> dict[str, str]:
        """Metadata stored in the database, in stable key order."""
        raw = {
            "attribution": GEONAMES_ATTRIBUTION,
            "builder_version": self.builder_version,
            "dataset_date": self.dataset_date,
            "license": GEONAMES_LICENSE,
            "license_url": GEONAMES_LICENSE_URL,
            "names_inserted": self.names_inserted,
            "rows_inserted": self.rows_inserted,
            "rows_read": self.rows_read,
            "rows_rejected_coordinates": self.rows_rejected_coordinates,
            "rows_rejected_duplicate": self.rows_rejected_duplicate,
            "rows_rejected_malformed": self.rows_rejected_malformed,
            "rows_rejected_timezone": self.rows_rejected_timezone,
            "schema_version": self.schema_version,
            "sha256_admin1": self.sha256_admin1,
            "sha256_cities": self.sha256_cities,
            "sha256_countries": self.sha256_countries,
            "source_admin1": self.source_admin1,
            "source_cities": self.source_cities,
            "source_countries": self.source_countries,
            "source_url": GEONAMES_DUMP_URL,
            "unresolved_admin1": self.unresolved_admin1,
            "unresolved_country": self.unresolved_country,
        }
        return {key: str(raw[key]) for key in sorted(raw)}


@dataclass(frozen=True)
class _ParsedRow:
    """A structurally readable cities row.

    ``reason`` is ``coordinates`` or ``timezone`` when the row is readable but
    must not be indexed. ``modification_date`` is set whenever the row was
    readable enough to date the extract.
    """

    place: _Place | None
    reason: str | None
    modification_date: str | None


@dataclass(frozen=True)
class _Place:
    geoname_id: int
    name: str
    ascii_name: str
    alternate_names: tuple[str, ...]
    latitude: float
    longitude: float
    feature_class: str
    feature_code: str
    country_code: str
    admin1_code: str
    population: int
    timezone: str
    modification_date: str


def name_key(value: str) -> str:
    """Fold a place name for exact and prefix matching.

    Case is folded and accents are removed, so ``Hyderābād`` and ``hyderabad``
    share a key. The result is ASCII for GeoNames latin names.
    """
    decomposed = unicodedata.normalize("NFKD", value.strip().casefold())
    without_marks = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return " ".join(without_marks.split())


def name_prefix_bounds(prefix: str) -> tuple[str, str]:
    """Return ``[lower, upper)`` bounds for an indexed prefix search on ``name_key``.

    ``name_key >= lower AND name_key < upper`` uses ``idx_place_names_name_key``.
    ``LIKE`` is not used: SQLite's default ``LIKE`` is case-insensitive and does
    not reliably use this index.
    """
    folded = name_key(prefix)
    if not folded:
        raise ValueError("prefix is empty")
    return folded, folded + "\uffff"


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _known_timezones() -> frozenset[str]:
    # Same IANA set the Kundli request schema accepts.
    return frozenset(available_timezones())


def _load_countries(path: Path) -> dict[str, str]:
    countries: dict[str, str] = {}
    for line in _text_lines(path):
        if not line or line.startswith("#"):
            continue
        columns = line.split("\t")
        if len(columns) < 5 or len(columns[0]) != 2:
            continue
        countries[columns[0]] = columns[4]
    return countries


def _load_admin1(path: Path) -> dict[str, str]:
    """Map ``CC.admin1`` codes to the UTF-8 division name."""
    divisions: dict[str, str] = {}
    for line in _text_lines(path):
        if not line or line.startswith("#"):
            continue
        columns = line.split("\t")
        if len(columns) < 2 or not columns[0]:
            continue
        divisions[columns[0]] = columns[1]
    return divisions


def _text_lines(path: Path) -> Iterator[str]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        for line in handle:
            yield line.rstrip("\r\n")


def _parse_date(value: str) -> str | None:
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        return None
    if parsed.isoformat() != value:
        return None
    return value


def _parse_place(columns: list[str], timezones: frozenset[str]) -> _ParsedRow:
    """Return a readable row, or a malformed row when the line cannot be dated."""
    malformed = _ParsedRow(place=None, reason="malformed", modification_date=None)
    if len(columns) != GEONAME_COLUMN_COUNT:
        return malformed
    geoname_raw = columns[_COL_ID].strip()
    if not geoname_raw.isdigit():
        return malformed
    geoname_id = int(geoname_raw)
    name = columns[_COL_NAME].strip()
    ascii_name = columns[_COL_ASCII].strip()
    if geoname_id <= 0 or not name or not ascii_name or not name_key(name):
        return malformed
    try:
        latitude = float(columns[_COL_LATITUDE])
        longitude = float(columns[_COL_LONGITUDE])
    except ValueError:
        return malformed
    if not math.isfinite(latitude) or not math.isfinite(longitude):
        return malformed
    population_raw = columns[_COL_POPULATION].strip()
    if not population_raw.isdigit():
        return malformed
    modified = _parse_date(columns[_COL_MODIFIED].strip())
    if modified is None:
        return malformed
    if not (-90.0 <= latitude <= 90.0 and -180.0 <= longitude <= 180.0):
        return _ParsedRow(place=None, reason="coordinates", modification_date=modified)
    timezone = columns[_COL_TIMEZONE].strip()
    if timezone not in timezones:
        return _ParsedRow(place=None, reason="timezone", modification_date=modified)
    alternates = tuple(
        part.strip() for part in columns[_COL_ALTERNATES].split(",") if part.strip()
    )
    place = _Place(
        geoname_id=geoname_id,
        name=name,
        ascii_name=ascii_name,
        alternate_names=alternates,
        latitude=latitude,
        longitude=longitude,
        feature_class=columns[_COL_FEATURE_CLASS].strip(),
        feature_code=columns[_COL_FEATURE_CODE].strip(),
        country_code=columns[_COL_COUNTRY].strip(),
        admin1_code=columns[_COL_ADMIN1].strip(),
        population=int(population_raw),
        timezone=timezone,
        modification_date=modified,
    )
    return _ParsedRow(place=place, reason=None, modification_date=modified)


def _name_rows(place: _Place) -> list[tuple[int, str, str, str]]:
    rows: list[tuple[int, str, str, str]] = []
    seen: set[tuple[str, str]] = set()

    def add(label: str, kind: str) -> None:
        key = name_key(label)
        if not key or (key, kind) in seen:
            return
        seen.add((key, kind))
        rows.append((place.geoname_id, label, key, kind))

    add(place.name, "primary")
    add(place.ascii_name, "ascii")
    for alternate in place.alternate_names:
        add(alternate, "alternate")
    return rows


_SCHEMA = """
CREATE TABLE build_info (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
) WITHOUT ROWID;

CREATE TABLE places (
    geoname_id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    ascii_name TEXT NOT NULL,
    country_code TEXT NOT NULL,
    country_name TEXT NOT NULL,
    admin1_code TEXT NOT NULL,
    admin1_name TEXT NOT NULL,
    latitude REAL NOT NULL CHECK (latitude BETWEEN -90 AND 90),
    longitude REAL NOT NULL CHECK (longitude BETWEEN -180 AND 180),
    timezone TEXT NOT NULL,
    population INTEGER NOT NULL CHECK (population >= 0),
    feature_class TEXT NOT NULL,
    feature_code TEXT NOT NULL,
    modification_date TEXT NOT NULL
) WITHOUT ROWID;

CREATE TABLE place_names (
    geoname_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    name_key TEXT NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('primary', 'ascii', 'alternate')),
    PRIMARY KEY (geoname_id, name_key, kind),
    FOREIGN KEY (geoname_id) REFERENCES places (geoname_id)
) WITHOUT ROWID;

CREATE INDEX idx_place_names_name_key ON place_names (name_key);
"""


def build_places_index(
    cities_path: Path,
    admin1_path: Path,
    countries_path: Path,
    output_path: Path,
    *,
    dataset_date: str | None = None,
    source_cities: str | None = None,
    source_admin1: str | None = None,
    source_countries: str | None = None,
) -> BuildResult:
    """Create ``output_path`` from a GeoNames cities extract and reference files.

    ``dataset_date`` is the publisher's extract date (``YYYY-MM-DD``). When it
    is omitted, the latest modification date in the cities file is stored
    instead, which is reproducible from the file but is not the extract date.
    """
    if dataset_date is not None and _parse_date(dataset_date) is None:
        raise PlacesIndexBuildError("dataset_date must be YYYY-MM-DD")

    cities_path = Path(cities_path)
    admin1_path = Path(admin1_path)
    countries_path = Path(countries_path)
    output_path = Path(output_path)

    countries = _load_countries(countries_path)
    admin1 = _load_admin1(admin1_path)
    timezones = _known_timezones()

    accepted: list[_Place] = []
    seen_ids: set[int] = set()
    rows_read = 0
    rejected = {"malformed": 0, "coordinates": 0, "timezone": 0, "duplicate": 0}
    dated: list[str] = []

    for line in _text_lines(cities_path):
        if not line:
            continue
        rows_read += 1
        parsed = _parse_place(line.split("\t"), timezones)
        if parsed.modification_date is not None:
            dated.append(parsed.modification_date)
        if parsed.reason is not None or parsed.place is None:
            rejected[parsed.reason or "malformed"] += 1
            continue
        if parsed.place.geoname_id in seen_ids:
            rejected["duplicate"] += 1
            continue
        seen_ids.add(parsed.place.geoname_id)
        accepted.append(parsed.place)

    if dataset_date is None:
        if not dated:
            raise PlacesIndexBuildError(
                "dataset_date is required when the cities file has no valid modification dates"
            )
        dataset_date = max(dated)

    accepted.sort(key=lambda place: place.geoname_id)

    unresolved_admin1 = 0
    unresolved_country = 0
    place_rows: list[tuple[object, ...]] = []
    name_rows: list[tuple[int, str, str, str]] = []
    for place in accepted:
        country_name = countries.get(place.country_code)
        if country_name is None:
            unresolved_country += 1
            country_name = place.country_code
        admin_key = f"{place.country_code}.{place.admin1_code}" if place.admin1_code else ""
        admin_name = admin1.get(admin_key) if admin_key else None
        if admin_name is None:
            unresolved_admin1 += 1
            admin_name = place.admin1_code
        place_rows.append(
            (
                place.geoname_id,
                place.name,
                place.ascii_name,
                place.country_code,
                country_name,
                place.admin1_code,
                admin_name,
                place.latitude,
                place.longitude,
                place.timezone,
                place.population,
                place.feature_class,
                place.feature_code,
                place.modification_date,
            )
        )
        name_rows.extend(_name_rows(place))

    result = BuildResult(
        output_path=output_path,
        builder_version=BUILDER_VERSION,
        schema_version=SCHEMA_VERSION,
        dataset_date=dataset_date,
        source_cities=source_cities or cities_path.name,
        source_admin1=source_admin1 or admin1_path.name,
        source_countries=source_countries or countries_path.name,
        sha256_cities=_sha256_file(cities_path),
        sha256_admin1=_sha256_file(admin1_path),
        sha256_countries=_sha256_file(countries_path),
        rows_read=rows_read,
        rows_inserted=len(place_rows),
        rows_rejected_malformed=rejected["malformed"],
        rows_rejected_coordinates=rejected["coordinates"],
        rows_rejected_timezone=rejected["timezone"],
        rows_rejected_duplicate=rejected["duplicate"],
        names_inserted=len(name_rows),
        unresolved_admin1=unresolved_admin1,
        unresolved_country=unresolved_country,
    )
    _write_database(output_path, result, place_rows, name_rows)
    return result


def _write_database(
    output_path: Path,
    result: BuildResult,
    place_rows: list[tuple[object, ...]],
    name_rows: list[tuple[int, str, str, str]],
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temporary = output_path.with_name(output_path.name + ".tmp")
    if temporary.exists():
        temporary.unlink()
    connection = sqlite3.connect(temporary)
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.executescript(_SCHEMA)
        connection.executemany(
            "INSERT INTO build_info (key, value) VALUES (?, ?)",
            list(result.build_info().items()),
        )
        connection.executemany(
            """
            INSERT INTO places (
                geoname_id, name, ascii_name, country_code, country_name,
                admin1_code, admin1_name, latitude, longitude, timezone,
                population, feature_class, feature_code, modification_date
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            place_rows,
        )
        connection.executemany(
            """
            INSERT INTO place_names (geoname_id, name, name_key, kind)
            VALUES (?, ?, ?, ?)
            """,
            name_rows,
        )
        connection.commit()
    except Exception:
        connection.close()
        temporary.unlink(missing_ok=True)
        raise
    connection.close()
    os.replace(temporary, output_path)


def read_build_info(database: Path) -> dict[str, str]:
    """Read ``build_info`` from an index opened read-only."""
    uri = f"{Path(database).resolve().as_uri()}?mode=ro"
    connection = sqlite3.connect(uri, uri=True)
    try:
        rows = connection.execute(
            "SELECT key, value FROM build_info ORDER BY key"
        ).fetchall()
    finally:
        connection.close()
    return dict(rows)

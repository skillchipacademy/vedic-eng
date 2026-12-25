"""Tests for the GeoNames place-index builder.

The committed cities fixture is assembled from live GeoNames records.
Rows created inside these tests with ids starting at 900000000 are synthetic
and are not GeoNames records.
"""

from __future__ import annotations

import hashlib
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

from app.services.places_index import (
    BUILDER_VERSION,
    GEONAMES_LICENSE,
    PlacesIndexBuildError,
    build_places_index,
    name_key,
    name_prefix_bounds,
    read_build_info,
)

FIXTURE = Path(__file__).parent / "fixtures" / "geonames"
CITIES = FIXTURE / "cities1000_sample.txt"
ADMIN1 = FIXTURE / "admin1CodesASCII_sample.txt"
COUNTRIES = FIXTURE / "countryInfo_sample.txt"
SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "build_places_index.py"

# Expected values taken from the GeoNames records captured in the fixture.
MYSURU = 1262321
BENGALURU = 1277333
MUMBAI = 1275339
CHENNAI = 1264527
HYDERABAD_IN = 1269843
HYDERABAD_PK = 1176734


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _build(tmp_path: Path, cities: Path = CITIES, *, dataset_date: str | None = None):
    return build_places_index(
        cities,
        ADMIN1,
        COUNTRIES,
        tmp_path / "places.sqlite",
        dataset_date=dataset_date,
        source_cities="cities1000",
        source_admin1="admin1CodesASCII",
        source_countries="countryInfo",
    )


def _geoname_row(
    geoname_id: int,
    *,
    name: str = "Synthetic Place",
    latitude: str = "10.0",
    longitude: str = "20.0",
    country: str = "IN",
    admin1: str = "19",
    timezone: str = "Asia/Kolkata",
    modified: str = "2020-01-01",
) -> str:
    columns = [
        str(geoname_id),
        name,
        name,
        "",
        latitude,
        longitude,
        "P",
        "PPL",
        country,
        "",
        admin1,
        "",
        "",
        "",
        "1000",
        "",
        "",
        timezone,
        modified,
    ]
    assert len(columns) == 19
    return "\t".join(columns)


def test_name_key_folds_case_and_accents():
    assert name_key("  Hyderābād ") == "hyderabad"
    assert name_key("Bangalore City") == "bangalore city"
    lower, upper = name_prefix_bounds("Mys")
    assert lower == "mys"
    assert lower < "mysuru" < upper


def test_sample_fixture_indexes_the_six_geonames_places(tmp_path: Path):
    result = _build(tmp_path)

    assert result.rows_read == 6
    assert result.rows_inserted == 6
    assert result.rows_rejected_malformed == 0
    assert result.rows_rejected_coordinates == 0
    assert result.rows_rejected_timezone == 0
    assert result.rows_rejected_duplicate == 0
    assert result.unresolved_admin1 == 0
    assert result.unresolved_country == 0
    assert result.dataset_date == "2025-08-05"
    assert result.builder_version == BUILDER_VERSION
    assert result.names_inserted > 6

    connection = sqlite3.connect(result.output_path)
    place = connection.execute(
        """
        SELECT name, ascii_name, country_name, admin1_name, latitude, longitude,
               timezone, population, geoname_id
        FROM places WHERE geoname_id = ?
        """,
        (MYSURU,),
    ).fetchone()
    assert place[:4] == ("Mysuru", "Mysuru", "India", "Karnataka")
    assert place[4] == pytest.approx(12.29791)
    assert place[5] == pytest.approx(76.63925)
    assert place[6:] == ("Asia/Kolkata", 920550, MYSURU)

    regions = dict(
        connection.execute(
            "SELECT geoname_id, country_code || ' ' || admin1_name || ' ' || timezone FROM places"
        ).fetchall()
    )
    assert regions[BENGALURU] == "IN Karnataka Asia/Kolkata"
    assert regions[MUMBAI] == "IN Maharashtra Asia/Kolkata"
    assert regions[CHENNAI] == "IN Tamil Nadu Asia/Kolkata"
    assert regions[HYDERABAD_IN] == "IN Telangana Asia/Kolkata"
    assert regions[HYDERABAD_PK] == "PK Sindh Asia/Karachi"
    connection.close()


def test_exact_prefix_and_alternate_name_lookups_use_the_index(tmp_path: Path):
    result = _build(tmp_path)
    connection = sqlite3.connect(result.output_path)

    bombay = connection.execute(
        """
        SELECT geoname_id, kind FROM place_names
        WHERE name_key = ? AND kind = 'alternate'
        """,
        ("bombay",),
    ).fetchall()
    assert (MUMBAI, "alternate") in bombay

    for historic, geoname_id in (("madras", CHENNAI), ("bangalore", BENGALURU), ("mysore", MYSURU)):
        found = connection.execute(
            "SELECT geoname_id FROM place_names WHERE name_key = ? AND kind = 'alternate'",
            (historic,),
        ).fetchall()
        assert (geoname_id,) in found

    hyderabads = connection.execute(
        """
        SELECT p.geoname_id, p.country_code
        FROM place_names n
        JOIN places p ON p.geoname_id = n.geoname_id
        WHERE n.name_key = 'hyderabad' AND n.kind = 'primary'
        ORDER BY p.geoname_id
        """
    ).fetchall()
    assert hyderabads == [(HYDERABAD_PK, "PK"), (HYDERABAD_IN, "IN")]

    lower, upper = name_prefix_bounds("mys")
    prefix_hits = connection.execute(
        """
        SELECT DISTINCT geoname_id FROM place_names
        WHERE name_key >= ? AND name_key < ?
        """,
        (lower, upper),
    ).fetchall()
    assert (MYSURU,) in prefix_hits
    assert (MUMBAI,) not in prefix_hits

    for sql, params in (
        ("SELECT geoname_id FROM place_names WHERE name_key = ?", ("bombay",)),
        (
            "SELECT geoname_id FROM place_names WHERE name_key >= ? AND name_key < ?",
            (lower, upper),
        ),
    ):
        plan = " ".join(
            str(column)
            for row in connection.execute(f"EXPLAIN QUERY PLAN {sql}", params).fetchall()
            for column in row
        )
        assert "idx_place_names_name_key" in plan

    connection.close()


def test_build_info_records_checksums_versions_and_attribution(tmp_path: Path):
    result = _build(tmp_path, dataset_date="2026-10-23")
    info = read_build_info(result.output_path)

    assert info == result.build_info()
    assert info["builder_version"] == "1"
    assert info["schema_version"] == "1"
    assert info["license"] == GEONAMES_LICENSE
    assert info["attribution"] == "GeoNames"
    assert info["dataset_date"] == "2026-10-23"
    assert info["source_cities"] == "cities1000"
    assert info["source_admin1"] == "admin1CodesASCII"
    assert info["source_countries"] == "countryInfo"
    assert info["sha256_cities"] == _sha256(CITIES)
    assert info["sha256_admin1"] == _sha256(ADMIN1)
    assert info["sha256_countries"] == _sha256(COUNTRIES)
    assert info["rows_inserted"] == "6"
    assert list(info) == sorted(info)


def test_repeated_builds_have_the_same_logical_content(tmp_path: Path):
    first = _build(tmp_path)
    second_path = tmp_path / "again.sqlite"
    second = build_places_index(
        CITIES,
        ADMIN1,
        COUNTRIES,
        second_path,
        source_cities="cities1000",
        source_admin1="admin1CodesASCII",
        source_countries="countryInfo",
    )
    with sqlite3.connect(first.output_path) as left, sqlite3.connect(second.output_path) as right:
        assert list(left.iterdump()) == list(right.iterdump())


def test_rejects_invalid_coordinates_timezones_and_duplicates(tmp_path: Path):
    sample = CITIES.read_text(encoding="utf-8").splitlines()
    mixed = tmp_path / "mixed.txt"
    mixed.write_text(
        "\n".join(
            [
                *sample,
                _geoname_row(900000001, latitude="95.0"),
                _geoname_row(900000002, longitude="-181"),
                _geoname_row(900000003, timezone="Not/A_Timezone"),
                "not-a-geonames-row",
                sample[0],
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    result = _build(mixed.parent, cities=mixed, dataset_date="2026-10-23")

    assert result.rows_inserted == 6
    assert result.rows_rejected_coordinates == 2
    assert result.rows_rejected_timezone == 1
    assert result.rows_rejected_malformed == 1
    assert result.rows_rejected_duplicate == 1
    connection = sqlite3.connect(result.output_path)
    stored = {row[0] for row in connection.execute("SELECT geoname_id FROM places")}
    connection.close()
    assert stored.isdisjoint({900000001, 900000002, 900000003})
    assert MYSURU in stored


def test_dated_rejection_can_supply_the_dataset_date(tmp_path: Path):
    cities = tmp_path / "only-bad.txt"
    cities.write_text(
        _geoname_row(900000010, latitude="100", modified="2019-06-01") + "\n",
        encoding="utf-8",
    )
    result = build_places_index(cities, ADMIN1, COUNTRIES, tmp_path / "empty.sqlite")
    assert result.rows_inserted == 0
    assert result.rows_rejected_coordinates == 1
    assert result.dataset_date == "2019-06-01"


def test_unresolved_country_and_admin_division_are_counted(tmp_path: Path):
    cities = tmp_path / "unknown-division.txt"
    synthetic = _geoname_row(900000020, country="ZZ", admin1="99", timezone="UTC")
    cities.write_text(
        CITIES.read_text(encoding="utf-8").rstrip("\n") + "\n" + synthetic + "\n",
        encoding="utf-8",
    )
    result = _build(tmp_path, cities=cities, dataset_date="2026-10-23")
    assert result.rows_inserted == 7
    assert result.unresolved_country == 1
    assert result.unresolved_admin1 == 1
    connection = sqlite3.connect(result.output_path)
    row = connection.execute(
        "SELECT country_name, admin1_name FROM places WHERE geoname_id = 900000020"
    ).fetchone()
    connection.close()
    assert row == ("ZZ", "99")


def test_missing_dataset_date_on_an_undatable_file_is_rejected(tmp_path: Path):
    cities = tmp_path / "broken.txt"
    cities.write_text("nope\n", encoding="utf-8")
    with pytest.raises(PlacesIndexBuildError, match="dataset_date"):
        build_places_index(cities, ADMIN1, COUNTRIES, tmp_path / "out.sqlite")
    with pytest.raises(PlacesIndexBuildError, match="YYYY-MM-DD"):
        _build(tmp_path, dataset_date="23-10-2026")


def test_index_opens_read_only(tmp_path: Path):
    result = _build(tmp_path)
    uri = f"{result.output_path.resolve().as_uri()}?mode=ro"
    connection = sqlite3.connect(uri, uri=True)
    try:
        with pytest.raises(sqlite3.OperationalError):
            connection.execute("INSERT INTO build_info (key, value) VALUES ('x', 'y')")
    finally:
        connection.close()


def test_cli_builds_the_sample_index(tmp_path: Path):
    output = tmp_path / "cli.sqlite"
    completed = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--cities",
            str(CITIES),
            "--admin1",
            str(ADMIN1),
            "--countries",
            str(COUNTRIES),
            "--output",
            str(output),
            "--dataset-date",
            "2026-10-23",
            "--source-cities",
            "cities1000",
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0, completed.stderr
    assert "rows_inserted=6" in completed.stdout
    assert "builder_version=1" in completed.stdout
    assert read_build_info(output)["source_cities"] == "cities1000"
    assert read_build_info(output)["dataset_date"] == "2026-10-23"

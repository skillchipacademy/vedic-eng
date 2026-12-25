"""Search API tests. They use the committed GeoNames sample index only."""

from __future__ import annotations

import shutil
import socket
import sqlite3
from pathlib import Path
from zoneinfo import available_timezones

import pytest

from app import create_app
from app.api.v1.schemas import MAX_ABS_LATITUDE
from app.config import Settings
from app.services.places_index import build_places_index

FIXTURE = Path(__file__).parent / "fixtures" / "geonames"
MYSURU = 1262321
BENGALURU = 1277333
MUMBAI = 1275339
CHENNAI = 1264527
HYDERABAD_IN = 1269843
HYDERABAD_PK = 1176734


@pytest.fixture(scope="module")
def places_db(tmp_path_factory):
    path = tmp_path_factory.mktemp("places") / "places.sqlite"
    build_places_index(
        FIXTURE / "cities1000_sample.txt",
        FIXTURE / "admin1CodesASCII_sample.txt",
        FIXTURE / "countryInfo_sample.txt",
        path,
        dataset_date="2026-10-23",
        source_cities="cities1000",
    )
    return path


def _client(database: Path | str | None):
    env = {"APP_ENV": "testing", "APP_NAME": "Vedic Astro Test"}
    if database is not None:
        env["PLACES_DB_PATH"] = str(database)
    return create_app(Settings.from_env(env)).test_client()


@pytest.fixture
def places_client(places_db):
    return _client(places_db)


def _results(client, query: str, **params: object):
    response = client.get("/api/v1/places/search", query_string={"q": query, **params})
    assert response.status_code == 200, response.get_data(as_text=True)
    return response.get_json()


def test_mysuru_search_is_case_insensitive(places_client):
    body = _results(places_client, "MYSURU")

    assert body["query"] == "MYSURU"
    assert body["results"][0]["geoname_id"] == MYSURU
    assert body["results"][0]["name"] == "Mysuru"
    assert body["results"][0]["match"] == "exact"
    assert body["results"][0]["country_name"] == "India"
    assert body["results"][0]["admin1_name"] == "Karnataka"
    assert body["results"][0]["timezone"] == "Asia/Kolkata"
    assert body["results"][0]["latitude"] == pytest.approx(12.29791)
    assert body["results"][0]["longitude"] == pytest.approx(76.63925)
    assert body["attribution"]["license"] == "CC BY 4.0"


def test_bangalore_finds_bengaluru_and_prefix_mys_finds_mysuru(places_client):
    bangalore = _results(places_client, "bangalore")
    assert bangalore["results"][0]["geoname_id"] == BENGALURU
    assert bangalore["results"][0]["name"] == "Bengaluru"
    assert bangalore["results"][0]["matched_name"] == "Bangalore"
    assert bangalore["results"][0]["matched_kind"] == "alternate"
    assert bangalore["results"][0]["match"] == "exact"
    assert bangalore["results"][0]["admin1_name"] == "Karnataka"

    prefix = _results(places_client, "mys")
    assert prefix["results"][0]["geoname_id"] == MYSURU
    assert prefix["results"][0]["match"] == "prefix"


def test_bombay_matches_mumbai(places_client):
    body = _results(places_client, "Bombay")
    match = body["results"][0]
    assert match["geoname_id"] == MUMBAI
    assert match["name"] == "Mumbai"
    assert match["matched_name"] == "Bombay"
    assert match["country_code"] == "IN"
    assert match["admin1_name"] == "Maharashtra"
    assert match["timezone"] == "Asia/Kolkata"


def test_hyderabad_returns_india_and_pakistan_by_population(places_client):
    body = _results(places_client, "Hyderābād")
    ids = [item["geoname_id"] for item in body["results"]]
    assert ids == [HYDERABAD_IN, HYDERABAD_PK]
    assert body["results"][0]["population"] > body["results"][1]["population"]
    assert {item["country_code"] for item in body["results"]} == {"IN", "PK"}
    assert all(item["match"] == "exact" for item in body["results"])
    assert body["results"][0]["admin1_name"] == "Telangana"
    assert body["results"][1]["admin1_name"] == "Sindh"


def test_exact_match_outranks_a_larger_prefix_match(places_client):
    """``haidarabad`` is Pakistan's name and only a prefix of an Indian alternate."""
    body = _results(places_client, "haidarabad")
    assert [item["geoname_id"] for item in body["results"]] == [HYDERABAD_PK, HYDERABAD_IN]
    assert body["results"][0]["match"] == "exact"
    assert body["results"][0]["matched_name"] == "Haidarabad"
    assert body["results"][1]["match"] == "prefix"
    assert body["results"][0]["population"] < body["results"][1]["population"]


def test_limit_keeps_the_highest_ranked_place(places_client):
    body = _results(places_client, "hyderabad", limit=1)
    assert body["limit"] == 1
    assert [item["geoname_id"] for item in body["results"]] == [HYDERABAD_IN]


def test_results_use_kundli_compatible_timezones_and_coordinates(places_client):
    timezones = available_timezones()
    for query in ("mysuru", "mumbai", "chennai", "hyderabad", "bangalore"):
        for item in _results(places_client, query)["results"]:
            assert item["timezone"] in timezones
            assert abs(item["latitude"]) <= MAX_ABS_LATITUDE
            assert abs(item["longitude"]) <= 180


def test_incompatible_coordinates_and_timezones_are_omitted(tmp_path, places_db):
    copy = tmp_path / "places.sqlite"
    shutil.copy(places_db, copy)
    connection = sqlite3.connect(copy)
    connection.execute("UPDATE places SET latitude = 90 WHERE geoname_id = ?", (MYSURU,))
    connection.execute(
        "UPDATE places SET timezone = 'Not/AZone' WHERE geoname_id = ?",
        (CHENNAI,),
    )
    connection.commit()
    connection.close()

    client = _client(copy)
    assert _results(client, "mysuru")["results"] == []
    assert _results(client, "chennai")["results"] == []
    assert [item["geoname_id"] for item in _results(client, "hyderabad")["results"]] == [
        HYDERABAD_IN,
        HYDERABAD_PK,
    ]


@pytest.mark.parametrize(
    ("params", "field"),
    [
        ({}, "q"),
        ({"q": "a"}, "q"),
        ({"q": "  x "}, "q"),
        ({"q": "\u0301\u0301"}, "q"),
        ({"q": "z" * 101}, "q"),
        ({"q": "mysore", "limit": "0"}, "limit"),
        ({"q": "mysore", "limit": "9"}, "limit"),
        ({"q": "mysore", "limit": "-1"}, "limit"),
        ({"q": "mysore", "limit": "two"}, "limit"),
    ],
)
def test_query_validation(places_client, params, field):
    response = places_client.get("/api/v1/places/search", query_string=params)
    assert response.status_code == 422
    error = response.get_json()["error"]
    assert error["code"] == "validation_error"
    assert field in [item["field"] for item in error["details"]]
    submitted = str(params.get("q", ""))
    if len(submitted) > 2:
        assert submitted not in response.get_data(as_text=True)


def test_validation_happens_before_the_database_is_opened(client):
    response = client.get("/api/v1/places/search", query_string={"q": "a"})
    assert response.status_code == 422


def test_missing_database_is_503_not_an_empty_list(tmp_path):
    missing = tmp_path / "does-not-exist.sqlite"
    response = _client(missing).get("/api/v1/places/search", query_string={"q": "mysore"})
    assert response.status_code == 503
    error = response.get_json()["error"]
    assert error["code"] == "places_unavailable"
    assert "results" not in response.get_json()
    assert "mysore" not in response.get_data(as_text=True)


def test_unconfigured_database_is_503(client):
    response = client.get("/api/v1/places/search", query_string={"q": "mysore"})
    assert response.status_code == 503
    assert response.get_json()["error"]["code"] == "places_unavailable"


@pytest.mark.parametrize("setup", ["text", "empty-sqlite"])
def test_invalid_database_is_503(tmp_path, setup):
    path = tmp_path / "places.sqlite"
    if setup == "text":
        path.write_text("this is not a database", encoding="utf-8")
    else:
        sqlite3.connect(path).close()
    response = _client(path).get("/api/v1/places/search", query_string={"q": "mysore"})
    assert response.status_code == 503
    assert response.get_json()["error"]["code"] == "places_unavailable"
    assert "results" not in response.get_json()


def test_search_does_not_log_the_query_or_open_a_network_connection(
    places_client, caplog, monkeypatch
):
    def refuse_network(*_args, **_kwargs):
        raise AssertionError("place search tried to use the network")

    monkeypatch.setattr(socket.socket, "connect", refuse_network)
    monkeypatch.setattr(socket, "create_connection", refuse_network)
    caplog.set_level("DEBUG")
    response = places_client.get("/api/v1/places/search", query_string={"q": "Bombay"})
    assert response.status_code == 200
    assert "Bombay" not in caplog.text
    assert "bombay" not in caplog.text


def test_read_only_search_leaves_no_journal(tmp_path, places_db):
    copy = tmp_path / "places.sqlite"
    shutil.copy(places_db, copy)
    copy.chmod(0o444)
    response = _client(copy).get("/api/v1/places/search", query_string={"q": "mysuru"})
    assert response.status_code == 200
    assert response.get_json()["results"][0]["geoname_id"] == MYSURU
    assert not copy.with_name("places.sqlite-journal").exists()
    assert not copy.with_name("places.sqlite-wal").exists()

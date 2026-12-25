import logging

import pytest

URL = "/api/v1/kundli/generate"
VALID = {
    "name": "Test Person",
    "birth_date": "1990-05-10",
    "birth_time": "10:30",
    "latitude": 19.076,
    "longitude": 72.8777,
    "timezone": "Asia/Kolkata",
    "place_name": "Mumbai",
}


def post(client, **overrides):
    payload = {**VALID, **overrides}
    payload = {k: v for k, v in payload.items() if v is not ...}
    return client.post(URL, json=payload)


def test_generate_returns_complete_structure(client):
    response = post(client)
    assert response.status_code == 200
    body = response.get_json()

    assert body["utc_datetime"] == "1990-05-10T05:00:00Z"
    assert body["birth_details"]["utc_offset"] == "+05:30"
    assert body["birth_details"]["timezone"] == "Asia/Kolkata"
    assert body["calculation"]["ayanamsa"] == "lahiri"
    assert body["calculation"]["node_type"] == "mean"
    assert body["calculation"]["house_system"] == "whole_sign"
    assert body["calculation"]["ephemeris"] == "moshier"
    assert 23.5 < body["calculation"]["ayanamsa_value"] < 24.0
    assert {p["id"] for p in body["planets"]} == {
        "sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn", "rahu", "ketu",
    }
    assert body["disclaimer"]
    assert response.headers["Cache-Control"] == "no-store"


def test_response_shape_unchanged_by_later_phases(client):
    """Existing consumers rely on exactly these top-level keys (Phase 2 contract)."""
    body = post(client).get_json()
    assert set(body) == {
        "birth_details", "utc_datetime", "julian_day_ut", "calculation", "lagna",
        "moon_sign", "birth_nakshatra", "planets", "houses", "disclaimer",
    }
    assert body["calculation"]["engine_version"] == "2.0.0"


def test_houses_consistent_with_lagna_and_planets(client):
    body = post(client).get_json()
    houses = body["houses"]
    assert [h["number"] for h in houses] == list(range(1, 13))
    assert houses[0]["sign"]["number"] == body["lagna"]["sign"]["number"]
    for i, house in enumerate(houses):
        assert house["sign"]["number"] == (body["lagna"]["sign"]["number"] - 1 + i) % 12 + 1
    placed = {pid: h["number"] for h in houses for pid in h["planets"]}
    for planet in body["planets"]:
        assert placed[planet["id"]] == planet["house"]
    assert body["moon_sign"] == next(p for p in body["planets"] if p["id"] == "moon")["sign"]


def test_retrograde_not_applicable_to_luminaries(client):
    planets = {p["id"]: p for p in post(client).get_json()["planets"]}
    assert planets["sun"]["is_retrograde"] is None
    assert planets["moon"]["is_retrograde"] is None
    assert planets["rahu"]["is_retrograde"] is True  # mean node always moves backwards
    assert isinstance(planets["mars"]["is_retrograde"], bool)


def test_true_node_setting(client):
    body = post(client, settings={"node_type": "true"}).get_json()
    assert body["calculation"]["node_type"] == "true"
    rahu = next(p for p in body["planets"] if p["id"] == "rahu")
    ketu = next(p for p in body["planets"] if p["id"] == "ketu")
    assert (rahu["longitude"] + 180) % 360 == pytest.approx(ketu["longitude"], abs=1e-5)


def test_seconds_in_birth_time_accepted(client):
    assert post(client, birth_time="10:30:45").status_code == 200


@pytest.mark.parametrize(
    ("overrides", "field"),
    [
        ({"birth_date": "2023-02-30"}, "birth_date"),
        ({"birth_date": "1700-01-01"}, "birth_date"),
        ({"birth_time": "25:00"}, "birth_time"),
        ({"birth_time": "10:30+05:30"}, "birth_time"),
        ({"latitude": 95}, "latitude"),
        ({"longitude": -181}, "longitude"),
        ({"timezone": "Mars/Olympus_Mons"}, "timezone"),
        ({"timezone": "IST"}, "timezone"),
        ({"name": "   "}, "name"),
        ({"name": ...}, "name"),
        ({"settings": {"ayanamsa": "raman"}}, "settings.ayanamsa"),
        ({"settings": {"node_type": "osculating"}}, "settings.node_type"),
        ({"unexpected": 1}, "unexpected"),
    ],
)
def test_validation_errors(client, overrides, field):
    response = post(client, **overrides)
    assert response.status_code == 422
    error = response.get_json()["error"]
    assert error["code"] == "validation_error"
    assert field in [d["field"] for d in error["details"]]


def test_validation_errors_do_not_echo_personal_data(client):
    response = post(client, name="Secret Name", latitude=95)
    assert "Secret Name" not in response.get_data(as_text=True)


def test_non_json_rejected(client):
    response = client.post(URL, data="name=x", content_type="application/x-www-form-urlencoded")
    assert response.status_code == 415
    assert response.get_json()["error"]["code"] == "unsupported_media_type"


def test_malformed_json_rejected(client):
    response = client.post(URL, data="{not json", content_type="application/json")
    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "invalid_json"


def test_nonexistent_local_time(client):
    response = post(
        client, birth_date="2021-03-14", birth_time="02:30", timezone="America/New_York"
    )
    assert response.status_code == 422
    assert response.get_json()["error"]["code"] == "nonexistent_local_time"


def test_ambiguous_local_time_offers_choices(client):
    response = post(
        client, birth_date="2021-11-07", birth_time="01:30", timezone="America/New_York"
    )
    assert response.status_code == 422
    error = response.get_json()["error"]
    assert error["code"] == "ambiguous_local_time"
    assert {(d["option"], d["utc_offset"]) for d in error["details"]} == {
        ("earlier", "-04:00"),
        ("later", "-05:00"),
    }


@pytest.mark.parametrize(
    ("choice", "utc"), [("earlier", "2021-11-07T05:30:00Z"), ("later", "2021-11-07T06:30:00Z")]
)
def test_ambiguous_local_time_resolved(client, choice, utc):
    response = post(
        client,
        birth_date="2021-11-07",
        birth_time="01:30",
        timezone="America/New_York",
        ambiguous_time_resolution=choice,
    )
    assert response.status_code == 200
    body = response.get_json()
    assert body["utc_datetime"] == utc
    assert body["birth_details"]["was_ambiguous"] is True


def test_birth_details_not_logged(client, caplog):
    with caplog.at_level(logging.DEBUG):
        post(client, name="Very Private Name", place_name="Hidden Village")
    assert "Very Private Name" not in caplog.text
    assert "Hidden Village" not in caplog.text


def test_get_not_allowed(client):
    assert client.get(URL).status_code == 405

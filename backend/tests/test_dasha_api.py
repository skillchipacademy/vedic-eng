import logging
from datetime import datetime

import pytest

URL = "/api/v1/dasha/vimshottari"
INDIA_1947 = {
    "birth_date": "1947-08-15",
    "birth_time": "00:00",
    "latitude": 28.6139,
    "longitude": 77.2090,
    "timezone": "Asia/Kolkata",
}
EVALUATION = "2026-10-20T12:00:00+05:30"


def post(client, dasha=None, **overrides):
    payload = {**INDIA_1947, **overrides}
    if dasha is not None:
        payload["dasha"] = dasha
    payload = {k: v for k, v in payload.items() if v is not ...}
    return client.post(URL, json=payload)


@pytest.fixture
def body(client):
    response = post(client, {"evaluation_datetime": EVALUATION})
    assert response.status_code == 200
    return response.get_json()


def test_response_structure_and_metadata(body):
    calc = body["calculation"]
    assert body["system"] == "vimshottari"
    assert calc["year_convention"] == "julian_365_25"
    assert calc["year_length_days"] == 365.25
    assert calc["total_years"] == 120
    assert [s["lord"] for s in calc["sequence"]] == [
        "ketu", "venus", "sun", "moon", "mars", "rahu", "jupiter", "saturn", "mercury",
    ]
    assert calc["ayanamsa"] == "lahiri"
    assert calc["time_unit"] == "microsecond"
    assert "half to even" in calc["rounding"]
    assert body["disclaimer"]
    assert "not scientifically established" in body["disclaimer"]


def test_india_1947_balance_and_sequence(body):
    assert body["moon"]["nakshatra"]["name"] == "Pushya"
    assert body["moon"]["pada"] == 1
    assert body["balance"]["lord"] == "saturn"
    assert body["balance"]["traditional"] == {"years": 18, "months": 0, "days": 26}
    assert body["balance"]["end_local"].startswith("1965-09-10")
    lords = [md["lord"] for md in body["mahadashas"]]
    assert lords == [
        "saturn", "mercury", "ketu", "venus", "sun", "moon", "mars", "rahu", "jupiter", "saturn",
    ]
    assert body["mahadashas"][0]["is_birth_mahadasha"] is True
    assert body["mahadashas"][0]["starts_before_birth"] is True
    assert not any(md["is_birth_mahadasha"] for md in body["mahadashas"][1:])
    assert body["coverage"]["years_after_birth"] >= 120


def test_no_gaps_or_overlaps_in_serialized_timeline(body):
    mds = body["mahadashas"]
    for a, b in zip(mds, mds[1:], strict=False):
        assert a["end_utc"] == b["start_utc"]
    for md in mds:
        ads = md["antardashas"]
        assert len(ads) == 9
        assert ads[0]["start_utc"] == md["start_utc"]
        assert ads[-1]["end_utc"] == md["end_utc"]
        for a, b in zip(ads, ads[1:], strict=False):
            assert a["end_utc"] == b["start_utc"]
        assert all(ad["pratyantardashas"] is None for ad in ads)


def test_active_period_for_explicit_evaluation_datetime(body):
    ev = body["evaluation"]
    assert ev["status"] == "active"
    assert ev["datetime_utc"] == "2026-10-20T06:30:00Z"
    assert ev["datetime_local"] == "2026-10-20T12:00:00+05:30"
    assert ev["mahadasha"]["lord"] == "mars"
    assert ev["antardasha"]["lord"] == "rahu"
    assert ev["pratyantardasha"]["lord"] == "venus"
    assert ev["antardasha"]["path"] == [6, 1]
    assert ev["pratyantardasha"]["path"][:2] == [6, 1]
    for level in ("mahadasha", "antardasha", "pratyantardasha"):
        assert ev[level]["start_utc"] <= ev["datetime_utc"] < ev[level]["end_utc"]


def test_without_evaluation_datetime_no_active_period_is_reported(client):
    """The server clock is never used implicitly."""
    body = post(client).get_json()
    assert body["evaluation"] is None


@pytest.mark.parametrize(
    ("evaluation", "status"),
    [("1900-01-01T00:00:00Z", "before_birth"), ("2250-01-01T00:00:00Z", "after_timeline")],
)
def test_evaluation_outside_the_timeline(client, evaluation, status):
    ev = post(client, {"evaluation_datetime": evaluation}).get_json()["evaluation"]
    assert ev["status"] == status
    assert ev["mahadasha"] is None and ev["antardasha"] is None


def test_pratyantardasha_on_demand(client):
    body = post(client, {"pratyantardasha_for": [{"mahadasha": 6, "antardasha": 1}]}).get_json()
    ad = body["mahadashas"][6]["antardashas"][1]
    pds = ad["pratyantardashas"]
    assert [pd["lord"] for pd in pds][:2] == ["rahu", "jupiter"]
    assert pds[0]["start_utc"] == ad["start_utc"] and pds[-1]["end_utc"] == ad["end_utc"]
    for a, b in zip(pds, pds[1:], strict=False):
        assert a["end_utc"] == b["start_utc"]
    others = [
        a for i, md in enumerate(body["mahadashas"]) for j, a in enumerate(md["antardashas"])
        if (i, j) != (6, 1)
    ]
    assert all(a["pratyantardashas"] is None for a in others)


def test_mahadasha_only_response_is_small(client):
    small = post(client, {"include_antardashas": False})
    full = post(client)
    assert all(md["antardashas"] is None for md in small.get_json()["mahadashas"])
    assert len(small.data) * 5 < len(full.data)


def test_savana_convention_changes_dates_not_lords(client, body):
    savana = post(client, {"year_convention": "savana_360"}).get_json()
    assert savana["calculation"]["year_length_days"] == 360
    assert [m["lord"] for m in savana["mahadashas"]] == [m["lord"] for m in body["mahadashas"]]
    assert savana["mahadashas"][1]["start_utc"] < body["mahadashas"][1]["start_utc"]
    assert savana["balance"]["years"] == body["balance"]["years"]


def test_identical_requests_give_identical_responses(client):
    dasha = {"evaluation_datetime": EVALUATION, "pratyantardasha_for": [{"mahadasha": 2,
                                                                         "antardasha": 3}]}
    assert post(client, dasha).data == post(client, dasha).data


def test_utc_timeline_is_independent_of_the_display_time_zone(client):
    """The same instant entered in two zones gives the same UTC timeline."""
    kolkata = post(client).get_json()
    utc = post(client, birth_date="1947-08-14", birth_time="18:30", timezone="UTC").get_json()
    assert [m["start_utc"] for m in kolkata["mahadashas"]] == [
        m["start_utc"] for m in utc["mahadashas"]
    ]
    assert kolkata["mahadashas"][1]["start_local"].endswith("+05:30")
    assert utc["mahadashas"][1]["start_local"].endswith("+00:00")


def test_historical_india_war_time_offset_is_preserved(client):
    body = post(client, birth_date="1943-06-01", birth_time="10:00").get_json()
    assert body["birth_details"]["utc_offset"] == "+06:30"
    assert body["birth_details"]["utc_datetime"] == "1943-06-01T03:30:00Z"
    starts = [ad["start_local"] for md in body["mahadashas"] for ad in md["antardashas"]]
    during_war = [s for s in starts if "1943-01-01" <= s[:10] <= "1945-09-30"]
    after_war = [s for s in starts if s[:4] >= "1946"]
    assert during_war and all(s.endswith("+06:30") for s in during_war)
    assert after_war and all(s.endswith("+05:30") for s in after_war)


def test_display_offsets_follow_daylight_saving_in_the_birth_zone(client):
    body = post(
        client, birth_date="1995-07-04", birth_time="12:00", latitude=40.7128,
        longitude=-74.006, timezone="America/New_York",
    ).get_json()
    assert body["birth_details"]["utc_offset"] == "-04:00"
    checked = set()
    for md in body["mahadashas"]:
        for ad in md["antardashas"]:
            start = datetime.fromisoformat(ad["start_local"])
            if 1990 <= start.year <= 2200 and start.month in (1, 7):
                expected = "-05:00" if start.month == 1 else "-04:00"
                assert ad["start_local"].endswith(expected)
                checked.add(start.month)
    assert checked == {1, 7}


def test_ambiguous_birth_time_uses_existing_error_convention(client):
    response = post(
        client, birth_date="2021-11-07", birth_time="01:30", timezone="America/New_York",
        latitude=40.7, longitude=-74.0,
    )
    assert response.status_code == 422
    assert response.get_json()["error"]["code"] == "ambiguous_local_time"


@pytest.mark.parametrize("choice", ["earlier", "later"])
def test_ambiguous_birth_time_resolution(client, choice):
    response = post(
        client, birth_date="2021-11-07", birth_time="01:30", timezone="America/New_York",
        latitude=40.7, longitude=-74.0, ambiguous_time_resolution=choice,
    )
    assert response.status_code == 200
    expected = {"earlier": "2021-11-07T05:30:00Z", "later": "2021-11-07T06:30:00Z"}[choice]
    assert response.get_json()["birth_details"]["utc_datetime"] == expected


@pytest.mark.parametrize(
    ("dasha", "field"),
    [
        ({"year_convention": "lunar_354"}, "dasha.year_convention"),
        ({"evaluation_datetime": "2026-10-20T12:00:00"}, "dasha.evaluation_datetime"),
        ({"evaluation_datetime": "1600-01-01T00:00:00Z"}, "dasha.evaluation_datetime"),
        ({"evaluation_datetime": "not a date"}, "dasha.evaluation_datetime"),
        ({"pratyantardasha_for": [{"mahadasha": 10, "antardasha": 0}]},
         "dasha.pratyantardasha_for.0.mahadasha"),
        ({"pratyantardasha_for": [{"mahadasha": 0, "antardasha": 9}]},
         "dasha.pratyantardasha_for.0.antardasha"),
        ({"pratyantardasha_for": [{"mahadasha": 0, "antardasha": 0}] * 13},
         "dasha.pratyantardasha_for"),
        ({"include_antardashas": False, "pratyantardasha_for": [{"mahadasha": 0,
                                                                 "antardasha": 0}]}, "dasha"),
        ({"unexpected": True}, "dasha.unexpected"),
    ],
)
def test_validation_errors(client, dasha, field):
    response = post(client, dasha)
    assert response.status_code == 422
    error = response.get_json()["error"]
    assert error["code"] == "validation_error"
    assert field in [d["field"] for d in error["details"]]


def test_birth_validation_shared_with_kundli(client):
    response = post(client, timezone="IST")
    assert response.status_code == 422
    assert "timezone" in [d["field"] for d in response.get_json()["error"]["details"]]


def test_name_is_not_accepted_or_echoed(client):
    response = post(client, name="Private Person")
    assert response.status_code == 422
    assert "Private Person" not in response.get_data(as_text=True)


def test_birth_details_not_logged(client, caplog):
    with caplog.at_level(logging.DEBUG):
        post(client, {"evaluation_datetime": EVALUATION}, birth_date="1983-04-17",
             birth_time="13:47:21", latitude=12.9716)
    assert "1983-04-17" not in caplog.text
    assert "13:47" not in caplog.text
    assert "12.9716" not in caplog.text


def test_response_not_cached(client):
    assert post(client).headers["Cache-Control"] == "no-store"

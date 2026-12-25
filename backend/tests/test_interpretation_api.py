"""API tests for POST /api/v1/interpretation/kundli (Phase 4A, Stage 1)."""

from __future__ import annotations

import pytest

from app import create_app
from app.config import Settings
from tests.test_interpretation_chart_facts import _single_sign_chart

URL = "/api/v1/interpretation/kundli"

PLANETS = [
    {"id": "sun", "sign": 4, "house": 3},
    {"id": "moon", "sign": 4, "house": 3},
    {"id": "mars", "sign": 1, "house": 12},
    {"id": "mercury", "sign": 3, "house": 2},
    {"id": "jupiter", "sign": 9, "house": 8},
    {"id": "venus", "sign": 2, "house": 1},
    {"id": "saturn", "sign": 10, "house": 9},
    {"id": "rahu", "sign": 6, "house": 5},
    {"id": "ketu", "sign": 12, "house": 11},
]
VALID_CHART = {"lagna_sign": 2, "moon_sign": 4, "birth_nakshatra": 8, "planets": PLANETS}


def post(client, chart=None, **overrides):
    payload = {"chart": chart if chart is not None else VALID_CHART, **overrides}
    return client.post(URL, json=payload)


def test_default_sections_returns_lagna_and_houses(client):
    response = post(client)
    assert response.status_code == 200
    body = response.get_json()
    assert {s["id"] for s in body["sections"]} == {"lagna", "houses"}
    assert body["engine_version"]
    assert body["ruleset_version"]
    assert body["notice"]
    assert body["disclaimer"]
    assert response.headers["Cache-Control"] == "no-store"


def test_response_omits_unverified_rules_counter_matches_items(client):
    body = post(client).get_json()
    lagna_items = next(s for s in body["sections"] if s["id"] == "lagna")["items"]
    house_items = next(s for s in body["sections"] if s["id"] == "houses")["items"]
    # Development/testing mode: every Stage 1 rule is unverified, so all are included.
    assert len(lagna_items) == 1
    assert len(house_items) == 12
    assert body["omitted"]["unverified_rules"] == 0


def test_items_distinguish_calculated_fact_from_traditional_interpretation(client):
    body = post(client).get_json()
    lagna_item = next(s for s in body["sections"] if s["id"] == "lagna")["items"][0]
    assert lagna_item["fact"]["kind"] == "calculated"
    assert lagna_item["interpretation"]["kind"] == "traditional_jyotish"
    assert lagna_item["rule_id"] == "LAGNA.TAURUS"
    assert lagna_item["rule_version"] == 3
    assert lagna_item["status"] == "unverified"
    assert lagna_item["sources"][0]["verification_status"] == "unverified"


def test_structured_citation_fields_are_present_in_the_response(client):
    """Stage 2A, requirement 3: the public response shape includes the
    structured locator fields, even though they are null for Stage 1's
    still-unverified rules."""
    body = post(client).get_json()
    source = next(s for s in body["sections"] if s["id"] == "lagna")["items"][0]["sources"][0]
    for field in ("locator", "chapter", "stanza", "page", "scan_url", "passage_type", "relation"):
        assert field in source


def test_internal_review_metadata_is_never_exposed_by_the_public_api(client):
    """Stage 2A editorial decision: full excerpts and reviewer identity
    stay internal; the public API only gets concise, traceable
    references."""
    body = post(client).get_json()
    for section in body["sections"]:
        for item in section["items"]:
            for source in item["sources"]:
                assert "excerpt" not in source
                assert "reviewer" not in source
                assert "reviewed_on" not in source


def test_house_occupant_fact_text_uses_human_readable_graha_names(client):
    """Stage 2A, requirement 10: no raw ids like 'sun'/'moon' in fact text.

    In `VALID_CHART`, Sun and Moon are both placed in house 3, which (from
    a Taurus Lagna) falls in Cancer.
    """
    body = post(client, sections=["houses"]).get_json()
    (section,) = body["sections"]
    house_3 = next(i for i in section["items"] if i["rule_id"] == "HOUSE.H03")
    expected = "House 3 falls in Cancer, occupied by Sun (Surya), Moon (Chandra)."
    assert house_3["fact"]["text"] == expected


def test_unexpected_verification_override_fields_are_rejected(client):
    """Stage 2A, requirement 11 (verification bypass attempts): a client
    cannot smuggle in a field to force verified output; the request
    schema only ever accepts chart facts, sections and locale."""
    response = post(client, force_verified=True)
    assert response.status_code == 422


@pytest.mark.parametrize("sign", range(1, 13))
def test_every_lagna_sign_is_reachable(client, sign):
    # Keep planets internally consistent with the new lagna by using the
    # single-sign construction from the chart-facts tests.
    chart = _single_sign_chart(lagna_sign=sign, moon_sign=4, birth_nakshatra=8)
    body = post(client, chart=chart, sections=["lagna"]).get_json()
    item = body["sections"][0]["items"][0]
    assert item["rule_id"].startswith("LAGNA.")


def test_all_twelve_houses_appear_when_requested(client):
    body = post(client, sections=["houses"]).get_json()
    (section,) = body["sections"]
    assert [item["rule_id"] for item in section["items"]] == [
        f"HOUSE.H{n:02d}" for n in range(1, 13)
    ]


def _app_with_env(app_env: str, **extra_env):
    settings = Settings.from_env(
        {"APP_ENV": app_env, "SECRET_KEY": "x" * 40, "APP_NAME": "Vedic Astro", **extra_env}
    )
    return create_app(settings)


def test_production_mode_filters_unverified_rules():
    prod_client = _app_with_env("production").test_client()
    response = post(prod_client)
    assert response.status_code == 200
    body = response.get_json()
    assert all(len(s["items"]) == 0 for s in body["sections"])
    assert body["omitted"]["unverified_rules"] == 13
    assert "verified" in body["disclaimer"]
    assert "unverified" not in body["disclaimer"]


def test_development_mode_disclaimer_mentions_unverified_statuses(client):
    body = post(client).get_json()
    assert "unverified" in body["disclaimer"]


@pytest.mark.parametrize("missing_app_env", [True, False])
def test_missing_or_empty_app_env_fails_closed(missing_app_env):
    """Stage 2A, requirement 1: defense-in-depth below `Settings.from_env`
    (which already defaults/validates `APP_ENV`) -- if the Flask config
    layer itself is missing or empty for any reason, unverified content
    must still never be served."""
    app = _app_with_env("testing")
    if missing_app_env:
        del app.config["APP_ENV"]
    else:
        app.config["APP_ENV"] = ""
    response = post(app.test_client())
    body = response.get_json()
    assert all(len(s["items"]) == 0 for s in body["sections"])
    assert body["omitted"]["unverified_rules"] == 13


@pytest.mark.parametrize("bogus_value", ["staging", "PRODUCTION ", "Devel", 123, None, [], {}])
def test_unrecognised_or_non_string_app_env_fails_closed(bogus_value):
    app = _app_with_env("testing")
    app.config["APP_ENV"] = bogus_value
    response = post(app.test_client())
    body = response.get_json()
    assert all(len(s["items"]) == 0 for s in body["sections"])
    assert body["omitted"]["unverified_rules"] == 13


@pytest.mark.parametrize("value", ["development", "Development", " TESTING "])
def test_development_and_testing_app_env_allow_unverified_rules_case_and_space_insensitive(value):
    app = _app_with_env("testing")
    app.config["APP_ENV"] = value
    response = post(app.test_client())
    body = response.get_json()
    assert len(body["sections"][0]["items"]) == 1
    assert body["omitted"]["unverified_rules"] == 0


def test_malformed_chart_missing_field_is_422(client):
    chart = {k: v for k, v in VALID_CHART.items() if k != "moon_sign"}
    response = post(client, chart=chart)
    assert response.status_code == 422
    assert response.get_json()["error"]["code"] == "validation_error"


def test_inconsistent_house_is_rejected(client):
    planets = [dict(p) for p in PLANETS]
    planets[0]["house"] = 1  # sun's house no longer matches its sign and the lagna
    chart = {**VALID_CHART, "planets": planets}
    response = post(client, chart=chart)
    assert response.status_code == 422


def test_duplicate_graha_is_rejected(client):
    planets = [*PLANETS[:-1], PLANETS[0]]
    chart = {**VALID_CHART, "planets": planets}
    response = post(client, chart=chart)
    assert response.status_code == 422


def test_rahu_ketu_not_opposite_is_rejected(client):
    planets = [dict(p) for p in PLANETS]
    planets[-1] = {"id": "ketu", "sign": 7, "house": 6}
    chart = {**VALID_CHART, "planets": planets}
    response = post(client, chart=chart)
    assert response.status_code == 422


def test_nakshatra_not_overlapping_moon_sign_is_rejected(client):
    chart = {**VALID_CHART, "birth_nakshatra": 1}
    response = post(client, chart=chart)
    assert response.status_code == 422


def test_out_of_range_sign_is_422(client):
    chart = {**VALID_CHART, "lagna_sign": 13}
    response = post(client, chart=chart)
    assert response.status_code == 422


def test_unsupported_section_is_422(client):
    response = post(client, sections=["moon"])
    assert response.status_code == 422


def test_duplicate_section_is_422(client):
    response = post(client, sections=["lagna", "lagna"])
    assert response.status_code == 422


def test_birth_details_are_rejected_not_silently_ignored(client):
    """The endpoint must never accept birth date/time/location (requirement 9)."""
    response = post(
        client,
        chart={**VALID_CHART, "birth_date": "1990-01-01", "birth_time": "10:30"},
    )
    assert response.status_code == 422


def test_non_json_body_is_415(client):
    response = client.post(URL, data="not json")
    assert response.status_code == 415


def test_security_headers_present(client):
    response = post(client)
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Cache-Control"] == "no-store"


# --- Phase 2C: moon_sign / nakshatra sections -------------------------------


def test_moon_sign_and_nakshatra_sections_are_reachable(client):
    """Phase 2C, requirement 14: the two new categories can be requested and
    are returned (in development/testing) like the Stage 1 categories."""
    body = post(client, sections=["moon_sign", "nakshatra"]).get_json()
    assert {s["id"] for s in body["sections"]} == {"moon_sign", "nakshatra"}
    moon_items = next(s for s in body["sections"] if s["id"] == "moon_sign")["items"]
    nak_items = next(s for s in body["sections"] if s["id"] == "nakshatra")["items"]
    assert len(moon_items) == 1
    assert len(nak_items) == 1
    assert moon_items[0]["rule_id"] == "MOON_SIGN.CANCER"  # VALID_CHART moon_sign == 4
    assert nak_items[0]["rule_id"] == "NAKSHATRA.N08"  # VALID_CHART birth_nakshatra == 8


def test_all_four_sections_can_be_requested_together(client):
    body = post(client, sections=["lagna", "houses", "moon_sign", "nakshatra"]).get_json()
    assert {s["id"] for s in body["sections"]} == {"lagna", "houses", "moon_sign", "nakshatra"}


def test_requesting_more_than_four_sections_is_422(client):
    response = post(client, sections=["lagna", "houses", "moon_sign", "nakshatra", "lagna"])
    # Also fails on the duplicate-section check, but either way must be 422.
    assert response.status_code == 422


def test_default_sections_are_unchanged_by_the_new_categories(client):
    """Phase 2C, requirement 15: omitting `sections` must still return only
    the original two sections, not all four now-supported ones."""
    body = post(client).get_json()
    assert {s["id"] for s in body["sections"]} == {"lagna", "houses"}


def test_moon_sign_and_nakshatra_are_omitted_in_production(client):
    """Phase 2C, requirement 14: new categories stay unavailable in
    production until verification/completeness requirements are met."""
    prod_client = _app_with_env("production").test_client()
    response = post(prod_client, sections=["moon_sign", "nakshatra"])
    body = response.get_json()
    assert all(len(s["items"]) == 0 for s in body["sections"])
    assert body["omitted"]["unverified_rules"] == 2


def test_editorial_notes_are_never_exposed_by_the_public_api(client):
    """Phase 2C, requirement 8: `editorial_notes` records deliberate public
    omissions internally and must never be serialized in the response."""
    body = post(client, sections=["moon_sign", "nakshatra"]).get_json()
    for section in body["sections"]:
        for item in section["items"]:
            assert "editorial_notes" not in item
            assert "editorial_notes" not in item["interpretation"]


@pytest.mark.parametrize("sign", range(1, 13))
def test_every_moon_sign_is_reachable(client, sign):
    chart = _single_sign_chart(
        lagna_sign=1, moon_sign=sign, birth_nakshatra=_overlapping_nakshatra(sign)
    )
    body = post(client, chart=chart, sections=["moon_sign"]).get_json()
    item = body["sections"][0]["items"][0]
    assert item["rule_id"].startswith("MOON_SIGN.")


@pytest.mark.parametrize("nakshatra", range(1, 28))
def test_every_nakshatra_is_reachable(client, nakshatra):
    sign = _overlapping_sign(nakshatra)
    chart = _single_sign_chart(lagna_sign=1, moon_sign=sign, birth_nakshatra=nakshatra)
    body = post(client, chart=chart, sections=["nakshatra"]).get_json()
    item = body["sections"][0]["items"][0]
    assert item["rule_id"] == f"NAKSHATRA.N{nakshatra:02d}"


def _overlapping_nakshatra(sign: int) -> int:
    from app.astrology.interpretations.chart_facts import _nakshatra_overlaps_sign

    return next(n for n in range(1, 28) if _nakshatra_overlaps_sign(n, sign))


def _overlapping_sign(nakshatra: int) -> int:
    from app.astrology.interpretations.chart_facts import _nakshatra_overlaps_sign

    return next(s for s in range(1, 13) if _nakshatra_overlaps_sign(nakshatra, s))

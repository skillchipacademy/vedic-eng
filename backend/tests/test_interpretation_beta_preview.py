"""Phase 7: authenticated beta preview of unverified interpretations.

Production must stay verified-only unless *both* the preview setting is
enabled *and* the local Nginx vouches for the request with the shared
proxy secret and an authenticated username. Browser-supplied headers on
their own, or from any peer other than loopback, must never be trusted.
"""

from __future__ import annotations

from datetime import date

import pytest

from app import create_app
from app.astrology.interpretations.catalogue import Catalogue, get_catalogue
from app.astrology.interpretations.models import Verification
from app.auth.beta_preview import BETA_USER_HEADER, PREVIEW_PROXY_SECRET_HEADER
from app.config import Settings
from tests.test_interpretation_api import URL, VALID_CHART
from tests.test_interpretation_engine import _verified_copy_of

SECRET_KEY = "k" * 48
PROXY_SECRET = "beta-proxy-secret-" + "s" * 32
ALL_SECTIONS = ["lagna", "houses", "moon_sign", "nakshatra"]
TOTAL_ITEMS = 15  # 1 lagna + 12 houses + 1 moon sign + 1 nakshatra
TRUSTED_HEADERS = {PREVIEW_PROXY_SECRET_HEADER: PROXY_SECRET, BETA_USER_HEADER: "tester01"}


def _client(app_env="production", **extra_env):
    env = {"APP_ENV": app_env, "SECRET_KEY": SECRET_KEY, **extra_env}
    return create_app(Settings.from_env(env)).test_client()


def _preview_client(**extra_env):
    return _client(
        INTERPRETATION_PREVIEW="unverified-beta",
        INTERPRETATION_PREVIEW_PROXY_SECRET=PROXY_SECRET,
        **extra_env,
    )


def _post(client, headers=None, remote_addr="127.0.0.1"):
    return client.post(
        URL,
        json={"chart": VALID_CHART, "sections": ALL_SECTIONS},
        headers=headers or {},
        environ_base={"REMOTE_ADDR": remote_addr},
    )


def _item_count(body):
    return sum(len(section["items"]) for section in body["sections"])


def _assert_verified_only(body):
    """Today no rule is verified, so verified-only means no items at all."""
    assert _item_count(body) == 0
    assert body["omitted"]["unverified_rules"] == TOTAL_ITEMS
    assert "Beta preview" not in body["disclaimer"]
    assert "unverified" not in body["disclaimer"]


# --- Fail-closed configuration ------------------------------------------------


def test_missing_preview_setting_is_verified_only_even_with_trusted_headers():
    client = _client(INTERPRETATION_PREVIEW_PROXY_SECRET=PROXY_SECRET)
    _assert_verified_only(_post(client, TRUSTED_HEADERS).get_json())


@pytest.mark.parametrize("value", ["", "Unverified-Beta", "unverified", "true", "development"])
def test_invalid_preview_setting_is_verified_only_even_with_trusted_headers(value):
    client = _client(INTERPRETATION_PREVIEW=value, INTERPRETATION_PREVIEW_PROXY_SECRET=PROXY_SECRET)
    _assert_verified_only(_post(client, TRUSTED_HEADERS).get_json())


def test_preview_without_proxy_secret_configured_is_verified_only():
    client = _client(INTERPRETATION_PREVIEW="unverified-beta")
    _assert_verified_only(_post(client, TRUSTED_HEADERS).get_json())


def test_preview_with_secret_equal_to_secret_key_is_verified_only():
    client = _client(
        INTERPRETATION_PREVIEW="unverified-beta",
        INTERPRETATION_PREVIEW_PROXY_SECRET=SECRET_KEY,
    )
    headers = {PREVIEW_PROXY_SECRET_HEADER: SECRET_KEY, BETA_USER_HEADER: "tester01"}
    _assert_verified_only(_post(client, headers).get_json())


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("INTERPRETATION_PREVIEW", "unverified"),
        ("INTERPRETATION_PREVIEW", None),
        ("INTERPRETATION_PREVIEW_PROXY_SECRET", "too-short"),
        ("INTERPRETATION_PREVIEW_PROXY_SECRET", None),
        ("APP_ENV", "staging"),
        ("APP_ENV", None),
    ],
)
def test_runtime_config_changes_fail_closed(key, value):
    """Defense in depth below `Settings.from_env`: the request-time check
    re-validates the Flask config rather than trusting it was normalised."""
    client = _preview_client()
    client.application.config[key] = value
    _assert_verified_only(_post(client, TRUSTED_HEADERS).get_json())


# --- Untrusted requests -----------------------------------------------------


def test_production_request_without_authentication_is_verified_only():
    _assert_verified_only(_post(_preview_client()).get_json())


@pytest.mark.parametrize(
    "headers",
    [
        {BETA_USER_HEADER: "tester01"},
        {PREVIEW_PROXY_SECRET_HEADER: PROXY_SECRET},
        {PREVIEW_PROXY_SECRET_HEADER: "wrong-" + PROXY_SECRET, BETA_USER_HEADER: "tester01"},
        {PREVIEW_PROXY_SECRET_HEADER: PROXY_SECRET[:-1], BETA_USER_HEADER: "tester01"},
        {PREVIEW_PROXY_SECRET_HEADER: SECRET_KEY, BETA_USER_HEADER: "tester01"},
        {PREVIEW_PROXY_SECRET_HEADER: "", BETA_USER_HEADER: "tester01"},
        {PREVIEW_PROXY_SECRET_HEADER: PROXY_SECRET, BETA_USER_HEADER: ""},
        {PREVIEW_PROXY_SECRET_HEADER: PROXY_SECRET, BETA_USER_HEADER: "a b"},
        {PREVIEW_PROXY_SECRET_HEADER: PROXY_SECRET, BETA_USER_HEADER: "x" * 65},
        {"X-Remote-User": "tester01", "Authorization": "Basic dGVzdGVyMDE6cGFzcw=="},
        {"X-Vedicastro-Beta": "1", "X-Forwarded-User": "tester01"},
    ],
)
def test_forged_or_incomplete_authentication_headers_are_verified_only(headers):
    _assert_verified_only(_post(_preview_client(), headers).get_json())


@pytest.mark.parametrize(
    "remote_addr", ["203.0.113.7", "10.0.0.5", "192.168.1.2", "::ffff:1.2.3.4"]
)
def test_trusted_headers_from_a_non_loopback_peer_are_verified_only(remote_addr):
    response = _post(_preview_client(), TRUSTED_HEADERS, remote_addr=remote_addr)
    _assert_verified_only(response.get_json())


def test_forwarded_for_header_cannot_impersonate_loopback():
    headers = {**TRUSTED_HEADERS, "X-Forwarded-For": "127.0.0.1", "X-Real-IP": "127.0.0.1"}
    response = _post(_preview_client(), headers, remote_addr="203.0.113.7")
    _assert_verified_only(response.get_json())


# --- Authorized beta preview ------------------------------------------------


def test_authorized_beta_preview_returns_unverified_rules_with_beta_disclaimer():
    client = _preview_client()
    body = _post(client, TRUSTED_HEADERS).get_json()

    assert _item_count(body) == TOTAL_ITEMS
    assert body["omitted"]["unverified_rules"] == 0
    statuses = {item["status"] for section in body["sections"] for item in section["items"]}
    assert statuses == {"unverified"}
    assert body["disclaimer"].startswith("Beta preview")
    assert "development view" not in body["disclaimer"]

    health = client.get("/api/v1/health").get_json()
    assert health["environment"] == "production"


def test_authorized_beta_preview_keeps_the_response_shape():
    preview = _post(_preview_client(), TRUSTED_HEADERS).get_json()
    production = _post(_client()).get_json()

    assert preview.keys() == production.keys()
    assert preview["omitted"].keys() == production["omitted"].keys()


def test_proxy_secret_and_username_are_never_echoed():
    response = _post(_preview_client(), TRUSTED_HEADERS)
    raw = response.get_data(as_text=True)

    assert PROXY_SECRET not in raw
    assert "tester01" not in raw
    assert PROXY_SECRET not in str(dict(response.headers))


def test_ipv6_loopback_peer_is_trusted():
    body = _post(_preview_client(), TRUSTED_HEADERS, remote_addr="::1").get_json()
    assert _item_count(body) == TOTAL_ITEMS


def test_trusted_headers_do_not_enable_preview_in_development_view_semantics():
    """Development and testing keep their existing all-status view; the beta
    headers neither add to nor replace it."""
    dev = _post(_client("development"), TRUSTED_HEADERS).get_json()
    plain = _post(_client("development")).get_json()

    assert dev == plain
    assert _item_count(dev) == TOTAL_ITEMS
    assert "development view" in dev["disclaimer"]


# --- Rule filtering ---------------------------------------------------------


def _with_status(rule, status):
    citation = rule.sources[0].model_copy(
        update={
            "verification": Verification(
                status=status, reviewer="J. Doe", reviewed_on=date(2026, 1, 1)
            )
        }
    )
    return rule.model_copy(update={"sources": [citation]})


@pytest.fixture
def mixed_status_catalogue(monkeypatch):
    """Houses 1-4 are disputed, rejected, in review and verified; houses
    5-12 keep their real `unverified` status. The real catalogue object is
    not modified."""
    real = get_catalogue()
    replaced = {
        "HOUSE.H01": _with_status(real.rule("HOUSE.H01"), "disputed"),
        "HOUSE.H02": _with_status(real.rule("HOUSE.H02"), "rejected"),
        "HOUSE.H03": real.rule("HOUSE.H03").model_copy(
            update={
                "sources": [
                    real.rule("HOUSE.H03")
                    .sources[0]
                    .model_copy(update={"verification": Verification(status="in_review")})
                ]
            }
        ),
        "HOUSE.H04": _verified_copy_of(real.rule("HOUSE.H04")),
    }
    rules_by_id = {**real.rules_by_id, **replaced}
    patched = Catalogue(
        ruleset_version=real.ruleset_version,
        sources=real.sources,
        rules_by_id=rules_by_id,
        rules_by_category={
            **real.rules_by_category,
            "house": [rules_by_id[r.id] for r in real.rules_by_category["house"]],
        },
        category_complete=real.category_complete,
    )
    monkeypatch.setattr("app.api.v1.interpretation.get_catalogue", lambda: patched)
    return patched


def _house_statuses(body):
    houses = next(s for s in body["sections"] if s["id"] == "houses")
    return {item["rule_id"]: item["status"] for item in houses["items"]}


def test_beta_preview_excludes_disputed_rejected_and_in_review_rules(mixed_status_catalogue):
    body = _post(_preview_client(), TRUSTED_HEADERS).get_json()
    statuses = _house_statuses(body)

    assert "HOUSE.H01" not in statuses
    assert "HOUSE.H02" not in statuses
    assert "HOUSE.H03" not in statuses
    assert statuses["HOUSE.H04"] == "verified"
    assert {statuses[f"HOUSE.H{n:02d}"] for n in range(5, 13)} == {"unverified"}
    assert body["omitted"]["unverified_rules"] == 3


def test_production_without_preview_serves_only_verified_rules(mixed_status_catalogue):
    body = _post(_preview_client()).get_json()

    assert _house_statuses(body) == {"HOUSE.H04": "verified"}
    assert body["omitted"]["unverified_rules"] == TOTAL_ITEMS - 1


def test_development_view_is_unchanged_and_still_shows_every_status(mixed_status_catalogue):
    body = _post(_client("development")).get_json()
    statuses = _house_statuses(body)

    assert statuses["HOUSE.H01"] == "disputed"
    assert statuses["HOUSE.H02"] == "rejected"
    assert statuses["HOUSE.H03"] == "in_review"
    assert statuses["HOUSE.H04"] == "verified"
    assert body["omitted"]["unverified_rules"] == 0


def test_real_catalogue_statuses_are_untouched_by_the_preview(mixed_status_catalogue):
    real = get_catalogue()
    _post(_preview_client(), TRUSTED_HEADERS)

    assert {rule.effective_status.value for rule in real.rules_by_id.values()} == {"unverified"}
    assert len(real.rules_by_id) == 63

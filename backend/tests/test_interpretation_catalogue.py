"""Schema, completeness and version-lock tests for the Phase 4A rule catalogue."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.astrology.interpretations.catalogue import (
    CatalogueError,
    build_catalogue,
    rule_content_hash,
)
from app.astrology.interpretations.models import Rule, Source, VerificationStatus
from app.astrology.interpretations.verification_log import (
    VerificationLogEntry,
    citation_evidence_hash,
    index_latest_by_key,
)

DATA_DIR = Path(__file__).resolve().parents[1] / "app" / "astrology" / "interpretations" / "data"

BASE_RULE = {
    "id": "LAGNA.ARIES",
    "version": 1,
    "category": "lagna",
    "conditions": {"sign": 1},
    "classification": "traditional_jyotish",
    "content": {"en": {"title": "t", "text": "t", "themes": []}},
}


def _citation(**overrides) -> dict:
    citation = {
        "source_id": "GENERAL_TRADITION",
        "relation": "unsourced_pending_review",
        "verification": {"status": "unverified"},
    }
    citation.update(overrides)
    return citation


def _rule(**overrides) -> dict:
    rule = {**BASE_RULE, "sources": [_citation()]}
    rule.update(overrides)
    return rule


@pytest.fixture(scope="module")
def catalogue():
    return build_catalogue()


def test_catalogue_has_exactly_the_expected_categories(catalogue):
    assert len(catalogue.rules_by_category["lagna"]) == 12
    assert len(catalogue.rules_by_category["house"]) == 12
    assert len(catalogue.rules_by_category["moon_sign"]) == 12
    assert len(catalogue.rules_by_category["nakshatra"]) == 27
    assert len(catalogue.rules_by_id) == 63


def test_lagna_rules_cover_every_sign_exactly_once(catalogue):
    signs = sorted(r.conditions["sign"] for r in catalogue.rules_by_category["lagna"])
    assert signs == list(range(1, 13))


def test_house_rules_cover_every_house_exactly_once(catalogue):
    houses = sorted(r.conditions["house"] for r in catalogue.rules_by_category["house"])
    assert houses == list(range(1, 13))


def test_moon_sign_rules_cover_every_sign_exactly_once(catalogue):
    signs = sorted(r.conditions["sign"] for r in catalogue.rules_by_category["moon_sign"])
    assert signs == list(range(1, 13))


def test_nakshatra_rules_cover_every_nakshatra_exactly_once(catalogue):
    nakshatras = sorted(
        r.conditions["nakshatra"] for r in catalogue.rules_by_category["nakshatra"]
    )
    assert nakshatras == list(range(1, 28))


def test_rule_ids_follow_the_stable_naming_scheme(catalogue):
    for sign_rule in catalogue.rules_by_category["lagna"]:
        assert sign_rule.id.startswith("LAGNA.")
    for house_rule in catalogue.rules_by_category["house"]:
        assert house_rule.id.startswith("HOUSE.H")
    for moon_rule in catalogue.rules_by_category["moon_sign"]:
        assert moon_rule.id.startswith("MOON_SIGN.")
    for nak_rule in catalogue.rules_by_category["nakshatra"]:
        assert nak_rule.id.startswith("NAKSHATRA.N")


def test_every_rule_cites_a_known_source(catalogue):
    for rule in catalogue.rules_by_id.values():
        assert rule.sources, f"{rule.id} has no source citation"
        for citation in rule.sources:
            assert citation.source_id in catalogue.sources


def test_every_rule_is_classified_traditional_jyotish(catalogue):
    for rule in catalogue.rules_by_id.values():
        assert rule.classification == "traditional_jyotish"


def test_every_rule_has_english_content_with_title_text_and_themes(catalogue):
    for rule in catalogue.rules_by_id.values():
        text = rule.content["en"]
        assert text.title
        assert text.text
        assert isinstance(text.themes, list)


def test_source_registry_contains_the_reviewed_1885_edition(catalogue):
    source = catalogue.sources["BRIHAT_JATAKA_IYER_1885"]
    assert source.year == 1885
    assert source.translator == "N. Chidambaram Iyer"
    assert "archive.org" in source.url


def test_general_tradition_source_is_not_mistaken_for_a_classical_text(catalogue):
    source = catalogue.sources["GENERAL_TRADITION"]
    assert source.kind == "meta_unsourced"


def test_no_stage1_rule_is_verified_pending_human_review(catalogue):
    """Stage 0 found no citable Brihat Jataka verse for Lagna-sign character
    descriptions or a general house-signification list (see sources.json);
    every Stage 1 rule must stay 'unverified' until a human reviewer finds
    and confirms a locator. This guards against silently marking a rule
    'verified' without that review."""
    for rule in catalogue.rules_by_id.values():
        assert rule.effective_status == VerificationStatus.UNVERIFIED


def test_verified_status_requires_locator_reviewer_and_date():
    with pytest.raises(ValidationError):
        Rule.model_validate(
            _rule(
                sources=[
                    _citation(
                        source_id="BRIHAT_JATAKA_IYER_1885",
                        relation="direct_verse",
                        verification={"status": "verified"},
                    )
                ]
            )
        )


def test_verified_status_requires_full_structured_evidence_not_just_a_locator():
    """Stage 2A, requirement 3/5: 'verified' needs chapter, scan_url,
    passage_type and excerpt too, not merely a locator and a reviewer."""
    with pytest.raises(ValidationError, match="chapter.*scan_url|scan_url.*chapter"):
        Rule.model_validate(
            _rule(
                sources=[
                    _citation(
                        source_id="BRIHAT_JATAKA_IYER_1885",
                        relation="direct_verse",
                        locator="Ch. XVII, stanza 1",
                        verification={
                            "status": "verified",
                            "reviewer": "J. Doe",
                            "reviewed_on": "2026-01-01",
                        },
                    )
                ]
            )
        )


def test_verified_status_with_full_evidence_is_accepted():
    rule = Rule.model_validate(
        _rule(
            sources=[
                _citation(
                    source_id="BRIHAT_JATAKA_IYER_1885",
                    relation="direct_verse",
                    locator="Ch. XVII, stanza 1",
                    chapter="XVII",
                    stanza="1",
                    page="161",
                    scan_url="https://archive.org/details/b2488442x",
                    passage_type="verse",
                    excerpt="A person born with the Moon in sign Aries will...",
                    verification={
                        "status": "verified",
                        "reviewer": "J. Doe",
                        "reviewed_on": "2026-01-01",
                    },
                )
            ]
        )
    )
    assert rule.effective_status == VerificationStatus.VERIFIED


@pytest.mark.parametrize("status", ["disputed", "rejected"])
def test_disputed_and_rejected_also_require_reviewer_and_date(status):
    with pytest.raises(ValidationError):
        Rule.model_validate(_rule(sources=[_citation(verification={"status": status})]))


@pytest.mark.parametrize("status", ["disputed", "rejected"])
def test_disputed_and_rejected_are_accepted_with_reviewer_and_date(status):
    rule = Rule.model_validate(
        _rule(
            sources=[
                _citation(
                    verification={
                        "status": status,
                        "reviewer": "J. Doe",
                        "reviewed_on": "2026-01-01",
                        "note": "Could not confirm the stanza in the page scan.",
                    }
                )
            ]
        )
    )
    assert rule.effective_status == VerificationStatus(status)


def test_effective_status_is_disputed_if_any_citation_is_disputed_even_if_others_are_verified():
    """Stage 2A, requirement 6: every citation is checked, not just the first."""
    verified_citation = _citation(
        source_id="BRIHAT_JATAKA_IYER_1885",
        relation="direct_verse",
        locator="Ch. XVII, stanza 1",
        chapter="XVII",
        scan_url="https://archive.org/details/b2488442x",
        passage_type="verse",
        excerpt="...",
        verification={"status": "verified", "reviewer": "A", "reviewed_on": "2026-01-01"},
    )
    disputed_citation = _citation(
        source_id="GENERAL_TRADITION",
        verification={"status": "disputed", "reviewer": "B", "reviewed_on": "2026-01-02"},
    )
    rule = Rule.model_validate(_rule(sources=[verified_citation, disputed_citation]))
    assert rule.effective_status == VerificationStatus.DISPUTED


def test_effective_status_is_rejected_even_over_a_disputed_citation():
    rejected = _citation(
        verification={"status": "rejected", "reviewer": "A", "reviewed_on": "2026-01-01"}
    )
    disputed = _citation(
        source_id="GENERAL_TRADITION",
        verification={"status": "disputed", "reviewer": "B", "reviewed_on": "2026-01-02"},
    )
    rule = Rule.model_validate(_rule(sources=[rejected, disputed]))
    assert rule.effective_status == VerificationStatus.REJECTED


def test_effective_status_is_in_review_when_no_citation_is_verified_disputed_or_rejected():
    rule = Rule.model_validate(
        _rule(
            sources=[
                _citation(
                    verification={
                        "status": "in_review",
                        "reviewer": "A",
                        "reviewed_on": "2026-01-01",
                    }
                )
            ]
        )
    )
    assert rule.effective_status == VerificationStatus.IN_REVIEW


@pytest.mark.parametrize(
    ("category", "conditions"),
    [
        ("graha_sign", {"graha": "mars", "sign": 1}),
        ("graha_house", {"graha": "mars", "house": 1}),
    ],
)
def test_multi_condition_categories_are_accepted(category, conditions):
    rule = Rule.model_validate(
        _rule(id="GRAHA_SIGN.MARS_ARIES", category=category, conditions=conditions)
    )
    assert rule.conditions == conditions


def test_rule_id_prefix_may_contain_an_underscore():
    """Stage 2A, requirement 2: new category prefixes like `GRAHA_SIGN`
    and `GRAHA_HOUSE` need an underscore; this must not regress the
    existing `LAGNA.*`/`HOUSE.*` id scheme."""
    rule = Rule.model_validate(_rule(id="GRAHA_SIGN.MARS_ARIES"))
    assert rule.id == "GRAHA_SIGN.MARS_ARIES"


def test_graha_sign_rejects_an_unknown_graha_id():
    with pytest.raises(ValidationError, match="graha"):
        Rule.model_validate(
            _rule(
                id="GRAHA_SIGN.PLUTO_ARIES",
                category="graha_sign",
                conditions={"graha": "pluto", "sign": 1},
            )
        )


def test_graha_sign_rejects_a_missing_condition_key():
    with pytest.raises(ValidationError, match="condition keys"):
        Rule.model_validate(
            _rule(
                id="GRAHA_SIGN.MARS_ARIES",
                category="graha_sign",
                conditions={"graha": "mars"},
            )
        )


def test_graha_house_rejects_an_out_of_range_house():
    with pytest.raises(ValidationError, match="house"):
        Rule.model_validate(
            _rule(
                id="GRAHA_HOUSE.MARS_H13",
                category="graha_house",
                conditions={"graha": "mars", "house": 13},
            )
        )


def test_single_condition_categories_still_reject_an_extra_key():
    """Backward compatibility: `lagna`/`house` still take exactly one key."""
    with pytest.raises(ValidationError, match="condition keys"):
        Rule.model_validate(_rule(conditions={"sign": 1, "house": 1}))


def test_duplicate_rule_id_is_rejected(monkeypatch):
    import app.astrology.interpretations.catalogue as catalogue_module

    original_load_rules = catalogue_module._load_rules

    def fake_load_rules():
        rules = original_load_rules()
        return [rules[0], *rules]

    monkeypatch.setattr(catalogue_module, "_load_rules", fake_load_rules)
    with pytest.raises(CatalogueError, match="Duplicate rule id"):
        catalogue_module.build_catalogue()


def test_unknown_source_id_is_rejected(monkeypatch):
    import app.astrology.interpretations.catalogue as catalogue_module

    monkeypatch.setattr(catalogue_module, "_load_sources", dict)
    with pytest.raises(CatalogueError, match="unknown source id"):
        catalogue_module.build_catalogue()


def test_full_categories_are_marked_complete(catalogue):
    assert catalogue.category_complete["lagna"] is True
    assert catalogue.category_complete["house"] is True
    assert catalogue.category_complete["moon_sign"] is True
    assert catalogue.category_complete["nakshatra"] is True


def test_incomplete_category_is_flagged_not_rejected(monkeypatch):
    """Stage 2A, requirement 9: an incomplete category must not crash the
    catalogue (so Stage 2B can add rules one at a time); it must instead
    be hidden from production (see test_interpretation_engine.py)."""
    import app.astrology.interpretations.catalogue as catalogue_module

    original_load_rules = catalogue_module._load_rules

    def fake_load_rules():
        return original_load_rules()[:-1]

    monkeypatch.setattr(catalogue_module, "_load_rules", fake_load_rules)
    built = catalogue_module.build_catalogue()
    incomplete = [cat for cat, complete in built.category_complete.items() if not complete]
    assert len(incomplete) == 1


def test_category_with_no_declared_domain_is_always_incomplete():
    """`graha_sign`/`graha_house` have no Stage 1 data and no declared
    domain yet, so even a single rule in that category cannot be
    'complete' until Stage 2B declares its domain."""
    import app.astrology.interpretations.catalogue as catalogue_module

    assert "graha_sign" not in catalogue_module._CATEGORY_DOMAINS


def test_duplicate_condition_combination_within_a_category_is_rejected(monkeypatch):
    import app.astrology.interpretations.catalogue as catalogue_module

    original_load_rules = catalogue_module._load_rules

    def fake_load_rules():
        rules = original_load_rules()
        duplicate = rules[0].model_copy(update={"id": "LAGNA.DUPLICATE_SIGN"})
        return [*rules, duplicate]

    monkeypatch.setattr(catalogue_module, "_load_rules", fake_load_rules)
    with pytest.raises(CatalogueError, match="more than one rule for conditions"):
        catalogue_module.build_catalogue()


def test_predictive_language_is_rejected():
    with pytest.raises(ValidationError):
        Rule.model_validate(
            {
                "id": "LAGNA.ARIES",
                "version": 1,
                "category": "lagna",
                "conditions": {"sign": 1},
                "classification": "traditional_jyotish",
                "content": {
                    "en": {"title": "t", "text": "The native will die young.", "themes": []}
                },
                "sources": [
                    {
                        "source_id": "GENERAL_TRADITION",
                        "locator": None,
                        "relation": "unsourced_pending_review",
                        "verification": {"status": "unverified"},
                    }
                ],
            }
        )


def _verified_rule(**overrides) -> Rule:
    return Rule.model_validate(
        _rule(
            sources=[
                _citation(
                    source_id="BRIHAT_JATAKA_IYER_1885",
                    relation="direct_verse",
                    locator="Ch. XVII, stanza 1",
                    chapter="XVII",
                    stanza="1",
                    scan_url="https://archive.org/details/b2488442x",
                    passage_type="verse",
                    excerpt="A person born with the Moon in sign Aries will...",
                    verification={
                        "status": "verified",
                        "reviewer": "J. Doe",
                        "reviewed_on": "2026-01-01",
                    },
                )
            ],
            **overrides,
        )
    )


def _log_entry_for(rule: Rule, citation, *, recorded_at=None) -> VerificationLogEntry:
    return VerificationLogEntry(
        rule_id=rule.id,
        rule_version=rule.version,
        source_id=citation.source_id,
        status=citation.verification.status,
        reviewer=citation.verification.reviewer,
        reviewed_on=citation.verification.reviewed_on,
        evidence_hash=citation_evidence_hash(rule, citation),
        recorded_at=recorded_at or datetime(2026, 1, 1, tzinfo=UTC),
    )


def test_verified_citation_without_a_matching_log_entry_is_rejected():
    import app.astrology.interpretations.catalogue as catalogue_module

    rule = _verified_rule()
    with pytest.raises(CatalogueError, match="no matching verification-log entry"):
        catalogue_module._check_verification_log(rule, rule.sources[0], {})


def test_verified_citation_with_a_matching_log_entry_is_accepted():
    import app.astrology.interpretations.catalogue as catalogue_module

    rule = _verified_rule()
    entry = _log_entry_for(rule, rule.sources[0])
    log_by_key = index_latest_by_key([entry])
    catalogue_module._check_verification_log(rule, rule.sources[0], log_by_key)  # no raise


def test_bumping_the_rule_version_invalidates_a_stale_log_entry():
    """Stage 2A, requirement 8: editing a rule's text (which bumps its
    `version` by existing convention) must invalidate its previous
    verification until it is reviewed again at the new version."""
    import app.astrology.interpretations.catalogue as catalogue_module

    rule = _verified_rule()
    stale_entry = _log_entry_for(rule, rule.sources[0])
    edited_rule = _verified_rule(version=2)
    log_by_key = index_latest_by_key([stale_entry])
    with pytest.raises(CatalogueError, match="no matching verification-log entry"):
        catalogue_module._check_verification_log(edited_rule, edited_rule.sources[0], log_by_key)


def test_changing_the_excerpt_without_a_new_log_entry_invalidates_verification():
    """Stage 2A, requirement 8: changing supporting source evidence (not
    just the rule's own text) must also invalidate a stale verification."""
    import app.astrology.interpretations.catalogue as catalogue_module

    rule = _verified_rule()
    entry = _log_entry_for(rule, rule.sources[0])
    log_by_key = index_latest_by_key([entry])

    edited_citation = rule.sources[0].model_copy(update={"excerpt": "A different excerpt."})
    edited_rule = rule.model_copy(update={"sources": [edited_citation]})
    with pytest.raises(CatalogueError, match="evidence_hash"):
        catalogue_module._check_verification_log(edited_rule, edited_citation, log_by_key)


def test_mismatched_reviewer_in_the_log_invalidates_verification():
    import app.astrology.interpretations.catalogue as catalogue_module

    rule = _verified_rule()
    wrong_reviewer_entry = _log_entry_for(rule, rule.sources[0]).model_copy(
        update={"reviewer": "Someone Else"}
    )
    log_by_key = index_latest_by_key([wrong_reviewer_entry])
    with pytest.raises(CatalogueError, match="reviewer"):
        catalogue_module._check_verification_log(rule, rule.sources[0], log_by_key)


def test_index_latest_by_key_prefers_the_most_recently_recorded_entry():
    rule = _verified_rule()
    older = _log_entry_for(rule, rule.sources[0], recorded_at=datetime(2025, 1, 1, tzinfo=UTC))
    newer = older.model_copy(
        update={"recorded_at": datetime(2026, 1, 1, tzinfo=UTC), "note": "latest"}
    )
    latest = index_latest_by_key([older, newer])
    key = (rule.id, rule.version, rule.sources[0].source_id)
    assert latest[key].note == "latest"


def test_unverified_citation_requires_no_log_entry():
    import app.astrology.interpretations.catalogue as catalogue_module

    rule = Rule.model_validate(_rule())  # default citation status is 'unverified'
    catalogue_module._check_verification_log(rule, rule.sources[0], {})  # no raise


def test_a_verified_rule_cannot_enter_the_real_catalogue_without_a_committed_log_entry(
    monkeypatch,
):
    """End-to-end: even a fully-evidenced, reviewer-signed 'verified' rule
    is rejected by `build_catalogue()` itself if nobody has committed a
    matching entry to `data/verification_log.json` (requirement 5: 'Do
    not automatically mark any existing rule verified')."""
    import app.astrology.interpretations.catalogue as catalogue_module

    verified_rule = _verified_rule(id="LAGNA.PISCES")  # replaces an existing, real sign rule
    original_load_rules = catalogue_module._load_rules

    def fake_load_rules():
        rules = [r for r in original_load_rules() if r.id != "LAGNA.PISCES"]
        return [*rules, verified_rule]

    monkeypatch.setattr(catalogue_module, "_load_rules", fake_load_rules)
    with pytest.raises(CatalogueError, match="no matching verification-log entry"):
        catalogue_module.build_catalogue()


def test_catalogue_is_servable_in_production_requires_verified_status_and_complete_category(
    catalogue,
):
    unverified_rule = catalogue.rule("LAGNA.ARIES")
    assert catalogue.is_servable_in_production(unverified_rule) is False


def test_source_registry_schema_is_valid():
    raw = json.loads((DATA_DIR / "sources.json").read_text())
    for item in raw:
        Source.model_validate(item)


def test_rule_content_hash_is_stable_for_identical_input():
    catalogue = build_catalogue()
    rule = catalogue.rule("LAGNA.ARIES")
    assert rule_content_hash(rule) == rule_content_hash(rule)


def test_rule_content_hash_changes_when_text_changes():
    catalogue = build_catalogue()
    rule = catalogue.rule("LAGNA.ARIES")
    mutated = rule.model_copy(
        update={"content": {"en": rule.content["en"].model_copy(update={"text": "different"})}}
    )
    assert rule_content_hash(rule) != rule_content_hash(mutated)


def test_rules_match_the_committed_version_lock():
    """Changing a rule's text without bumping its `version` must fail here.

    To intentionally change text: bump that rule's `version` in its JSON
    file, then regenerate `data/rules.lock.json` from the new catalogue.
    """
    catalogue = build_catalogue()
    lock = json.loads((DATA_DIR / "rules.lock.json").read_text())
    current = {rid: rule_content_hash(r) for rid, r in catalogue.rules_by_id.items()}
    assert current == lock

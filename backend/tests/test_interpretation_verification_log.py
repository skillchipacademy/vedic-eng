"""Unit tests for the append-only verification-history module itself."""

from __future__ import annotations

from datetime import UTC, date, datetime

import pytest
from pydantic import ValidationError

from app.astrology.interpretations.catalogue import build_catalogue
from app.astrology.interpretations.models import Rule, Verification
from app.astrology.interpretations.verification_log import (
    VerificationLogEntry,
    citation_evidence_hash,
    index_latest_by_key,
    load_verification_log,
)

_RULE = Rule.model_validate(
    {
        "id": "LAGNA.ARIES",
        "version": 1,
        "category": "lagna",
        "conditions": {"sign": 1},
        "classification": "traditional_jyotish",
        "content": {"en": {"title": "t", "text": "t", "themes": []}},
        "sources": [
            {
                "source_id": "BRIHAT_JATAKA_IYER_1885",
                "relation": "direct_verse",
                "locator": "Ch. XVII, stanza 1",
                "chapter": "XVII",
                "scan_url": "https://archive.org/details/b2488442x",
                "passage_type": "verse",
                "excerpt": "...",
                "verification": {
                    "status": "verified",
                    "reviewer": "J. Doe",
                    "reviewed_on": "2026-01-01",
                },
            }
        ],
    }
)


def test_the_committed_log_file_loads_and_is_currently_empty():
    """Stage 2A requirement 5: no existing rule has been marked verified,
    so the committed log has nothing to say yet."""
    assert load_verification_log() == []


def test_citation_evidence_hash_is_deterministic():
    citation = _RULE.sources[0]
    assert citation_evidence_hash(_RULE, citation) == citation_evidence_hash(_RULE, citation)


def test_citation_evidence_hash_changes_when_the_excerpt_changes():
    citation = _RULE.sources[0]
    edited = citation.model_copy(update={"excerpt": "a different excerpt"})
    assert citation_evidence_hash(_RULE, citation) != citation_evidence_hash(_RULE, edited)


def test_citation_evidence_hash_changes_when_the_rule_version_changes():
    citation = _RULE.sources[0]
    bumped_rule = _RULE.model_copy(update={"version": 2})
    assert citation_evidence_hash(_RULE, citation) != citation_evidence_hash(bumped_rule, citation)


def test_citation_evidence_hash_is_unaffected_by_review_metadata():
    """The hash covers *evidence*, not the review decision itself: two
    citations that differ only in verification status/reviewer/date (but
    agree on every evidentiary field) must hash identically, since it is
    the same evidence being reviewed."""
    citation = _RULE.sources[0]
    same_evidence_different_review = citation.model_copy(
        update={
            "verification": Verification(
                status="disputed", reviewer="Someone Else", reviewed_on=date(2027, 1, 1)
            )
        }
    )
    assert citation_evidence_hash(_RULE, citation) == citation_evidence_hash(
        _RULE, same_evidence_different_review
    )


def test_log_entry_rejects_unknown_fields():
    with pytest.raises(ValidationError):
        VerificationLogEntry.model_validate(
            {
                "rule_id": "LAGNA.ARIES",
                "rule_version": 1,
                "source_id": "BRIHAT_JATAKA_IYER_1885",
                "status": "verified",
                "reviewer": "J. Doe",
                "reviewed_on": "2026-01-01",
                "evidence_hash": "abc",
                "recorded_at": "2026-01-01T00:00:00Z",
                "unexpected_field": "should be rejected",
            }
        )


def test_index_latest_by_key_is_empty_for_an_empty_log():
    assert index_latest_by_key([]) == {}


def test_index_latest_by_key_distinguishes_by_full_key_not_just_rule_id():
    entry_v1 = VerificationLogEntry(
        rule_id="LAGNA.ARIES",
        rule_version=1,
        source_id="BRIHAT_JATAKA_IYER_1885",
        status="verified",
        reviewer="J. Doe",
        reviewed_on=date(2026, 1, 1),
        evidence_hash="hash-v1",
        recorded_at=datetime(2026, 1, 1, tzinfo=UTC),
    )
    entry_v2 = entry_v1.model_copy(
        update={
            "rule_version": 2,
            "evidence_hash": "hash-v2",
            "recorded_at": datetime(2026, 2, 1, tzinfo=UTC),
        }
    )
    latest = index_latest_by_key([entry_v1, entry_v2])
    assert len(latest) == 2
    assert latest[("LAGNA.ARIES", 1, "BRIHAT_JATAKA_IYER_1885")].evidence_hash == "hash-v1"
    assert latest[("LAGNA.ARIES", 2, "BRIHAT_JATAKA_IYER_1885")].evidence_hash == "hash-v2"


def test_real_catalogue_builds_cleanly_against_the_currently_empty_log():
    """End-to-end sanity check: with every Stage 1 rule still
    'unverified', the real catalogue must build without needing any log
    entries at all."""
    catalogue = build_catalogue()
    assert len(catalogue.rules_by_id) == 63

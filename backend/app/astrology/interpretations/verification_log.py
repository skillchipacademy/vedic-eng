"""Append-only verification history for interpretation rule citations.

Every citation whose `verification.status` is not `unverified` (i.e.
`in_review`, `verified`, `disputed` or `rejected`) must have a matching
entry here recording who reviewed it, when, and a hash of exactly which
rule version and source evidence they reviewed.

`catalogue.build_catalogue()` enforces this at load time (Phase 4A Stage
2A, requirements 5, 6, 7, 8): a citation's status is trusted only if this
log contains a matching, current entry. Editing a rule's text (which, by
existing convention, bumps its `version`) or any of a citation's
evidentiary fields changes `evidence_hash` and breaks that match, which
invalidates the previous verification until a reviewer records a new log
entry for the new content. This module performs pure I/O and hashing: no
Flask, no network, and nothing from the ephemeris, Kundli or Dasha
packages (see `tests/test_interpretation_isolation.py`).
"""

from __future__ import annotations

import hashlib
import json
from datetime import date, datetime
from importlib import resources

from pydantic import BaseModel, ConfigDict

from app.astrology.interpretations.models import Rule, SourceCitation, VerificationStatus

_DATA_PACKAGE = "app.astrology.interpretations.data"
_LOG_FILE = "verification_log.json"


class VerificationLogEntry(BaseModel):
    """One recorded review decision for a single rule-version/citation pair."""

    model_config = ConfigDict(extra="forbid")

    rule_id: str
    rule_version: int
    source_id: str
    status: VerificationStatus
    reviewer: str
    reviewed_on: date
    evidence_hash: str
    recorded_at: datetime
    note: str | None = None


def citation_evidence_hash(rule: Rule, citation: SourceCitation) -> str:
    """Hash of everything a reviewer actually reviewed for this citation.

    Binding the hash to `rule.version` is enough to invalidate stale
    verification on a text edit, since the existing `rule_content_hash`
    convention (see `catalogue.py`) already requires a version bump for
    any change to a rule's own title/text/themes; this hash does not need
    to duplicate that content. It does need to cover every evidentiary
    field of the citation itself, so that correcting a chapter, stanza,
    page, scan URL, passage type or excerpt -- without bumping the rule's
    `version` -- also invalidates the previous review.
    """
    payload = {
        "rule_id": rule.id,
        "rule_version": rule.version,
        "source_id": citation.source_id,
        "relation": citation.relation,
        "locator": citation.locator,
        "chapter": citation.chapter,
        "stanza": citation.stanza,
        "page": citation.page,
        "scan_url": citation.scan_url,
        "passage_type": citation.passage_type,
        "excerpt": citation.excerpt,
    }
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def load_verification_log() -> list[VerificationLogEntry]:
    """Load and validate `data/verification_log.json`. Not cached."""
    raw = resources.files(_DATA_PACKAGE).joinpath(_LOG_FILE).read_text(encoding="utf-8")
    return [VerificationLogEntry.model_validate(item) for item in json.loads(raw)]


def index_latest_by_key(
    entries: list[VerificationLogEntry],
) -> dict[tuple[str, int, str], VerificationLogEntry]:
    """Most recent entry per (rule_id, rule_version, source_id), by `recorded_at`.

    The log is append-only: a (rule, source) pair may accumulate several
    entries over time (e.g. `in_review` then later `verified`), and the
    latest one is authoritative.
    """
    latest: dict[tuple[str, int, str], VerificationLogEntry] = {}
    for entry in entries:
        key = (entry.rule_id, entry.rule_version, entry.source_id)
        current = latest.get(key)
        if current is None or entry.recorded_at > current.recorded_at:
            latest[key] = entry
    return latest

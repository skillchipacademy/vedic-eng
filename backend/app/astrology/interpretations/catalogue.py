"""Loads, validates and caches the interpretation rule catalogue.

Rule and source data live in `data/*.json` next to this module. Loading is
pure I/O plus Pydantic validation: no astronomical calculation happens
here, and nothing in this package imports the ephemeris, Kundli or Dasha
engines (enforced by `tests/test_interpretation_isolation.py`).

Stage 2A adds two safety nets beyond per-rule schema validation:

- **Category completeness** (requirement 9): a category is only marked
  `complete` when its loaded rules cover every value in that category's
  declared domain (e.g. all 12 signs for `lagna`). An incomplete category
  is not an error -- the catalogue still loads -- but the engine must
  never serve it in production, since a user could otherwise notice a
  chart with silent gaps. Categories with no declared domain yet (future
  Stage 2B content) are always incomplete.
- **Verification-log cross-check** (requirements 5, 7, 8): a citation
  claiming any status other than `unverified` must have a matching,
  current entry in the append-only verification log. This is what makes
  "verified" auditable and what makes editing a rule's text or a
  citation's evidence invalidate a stale verification, rather than
  silently keeping it.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from functools import lru_cache
from importlib import resources

from app.astrology.interpretations.models import Rule, Source, SourceCitation, VerificationStatus
from app.astrology.interpretations.verification_log import (
    VerificationLogEntry,
    citation_evidence_hash,
    index_latest_by_key,
    load_verification_log,
)

# Bumped whenever the rule *set* changes shape (a rule added or removed,
# or the catalogue's own validation/loading behavior changes) -- not
# merely a text edit, which instead bumps that rule's own `version`.
RULESET_VERSION = "4a.3"

_DATA_PACKAGE = "app.astrology.interpretations.data"
_RULE_FILES = ("lagna.json", "houses.json", "moon_sign.json", "nakshatra.json")

# Full expected domain for each category's condition-value combination,
# expressed as a set of tuples ordered by sorted condition-key name.
# Declared only for categories with content; categories added in a
# later phase (`graha_sign`, `graha_house`, ...) will get a domain here
# once their content exists, and are treated as incomplete -- hidden from
# production -- until then.
_CATEGORY_DOMAINS: dict[str, frozenset[tuple[int | str, ...]]] = {
    "lagna": frozenset((sign,) for sign in range(1, 13)),
    "house": frozenset((house,) for house in range(1, 13)),
    "moon_sign": frozenset((sign,) for sign in range(1, 13)),
    "nakshatra": frozenset((nakshatra,) for nakshatra in range(1, 28)),
}


class CatalogueError(ValueError):
    """Raised when the rule, source or verification-log data is malformed,
    internally inconsistent, or claims a review status it cannot support."""


@dataclass(frozen=True)
class Catalogue:
    ruleset_version: str
    sources: dict[str, Source]
    rules_by_id: dict[str, Rule]
    rules_by_category: dict[str, list[Rule]]
    # Whether each category's loaded rules cover its full declared domain
    # (Stage 2A, requirement 9). Only categories with at least one loaded
    # rule have an entry here.
    category_complete: dict[str, bool]

    def rule(self, rule_id: str) -> Rule:
        return self.rules_by_id[rule_id]

    def is_servable_in_production(self, rule: Rule) -> bool:
        """A rule may appear in production only if its own citations are
        all `verified` *and* its category has no gaps (requirement 9)."""
        return (
            self.category_complete.get(rule.category, False)
            and rule.effective_status == VerificationStatus.VERIFIED
        )


def rule_content_hash(rule: Rule) -> str:
    """Stable hash of a rule's identity and text, used by the version lock.

    Deliberately excludes `sources` and `caveats`: correcting a citation or
    a caveat does not require bumping the rule's `version`. Changing `id`,
    `version` or any locale's `title`/`text`/`themes` does.
    """
    payload = {
        "id": rule.id,
        "version": rule.version,
        "content": {
            locale: {"title": t.title, "text": t.text, "themes": t.themes}
            for locale, t in sorted(rule.content.items())
        },
    }
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _read_json(filename: str) -> object:
    raw = resources.files(_DATA_PACKAGE).joinpath(filename).read_text(encoding="utf-8")
    return json.loads(raw)


def _load_sources() -> dict[str, Source]:
    by_id: dict[str, Source] = {}
    for item in _read_json("sources.json"):
        source = Source.model_validate(item)
        if source.id in by_id:
            raise CatalogueError(f"Duplicate source id: {source.id}")
        by_id[source.id] = source
    return by_id


def _load_rules() -> list[Rule]:
    rules: list[Rule] = []
    for filename in _RULE_FILES:
        rules.extend(Rule.model_validate(item) for item in _read_json(filename))
    return rules


def _check_verification_log(
    rule: Rule,
    citation: SourceCitation,
    log_by_key: dict[tuple[str, int, str], VerificationLogEntry],
) -> None:
    """Raise unless `citation`'s claimed status is backed by a current,
    matching verification-log entry (requirements 5, 7, 8)."""
    status = citation.verification.status
    if status == VerificationStatus.UNVERIFIED:
        return  # No review claimed, so none is required.

    key = (rule.id, rule.version, citation.source_id)
    entry = log_by_key.get(key)
    if entry is None:
        raise CatalogueError(
            f"Rule {rule.id} v{rule.version} cites {citation.source_id!r} with status "
            f"{status.value!r} but has no matching verification-log entry for this exact "
            "rule version; add one to data/verification_log.json or revert the citation "
            "to 'unverified'."
        )

    mismatches: list[str] = []
    if entry.status != status:
        mismatches.append(f"status (log entry recorded {entry.status.value!r})")
    if entry.reviewer != citation.verification.reviewer:
        mismatches.append("reviewer")
    if entry.reviewed_on != citation.verification.reviewed_on:
        mismatches.append("reviewed_on")
    if entry.evidence_hash != citation_evidence_hash(rule, citation):
        mismatches.append("evidence_hash (source text, locator or excerpt changed since review)")
    if mismatches:
        raise CatalogueError(
            f"Rule {rule.id} v{rule.version} citation {citation.source_id!r}: the "
            f"verification-log entry does not match the rule's current content or "
            f"metadata ({', '.join(mismatches)}). The previous review is invalidated "
            "until a new log entry is recorded for this version."
        )


def build_catalogue() -> Catalogue:
    """Load and fully validate the catalogue. Not cached; use `get_catalogue()`."""
    sources = _load_sources()
    rules = _load_rules()
    log_by_key = index_latest_by_key(load_verification_log())

    rules_by_id: dict[str, Rule] = {}
    for rule in rules:
        if rule.id in rules_by_id:
            raise CatalogueError(f"Duplicate rule id: {rule.id}")
        rules_by_id[rule.id] = rule
        for citation in rule.sources:
            if citation.source_id not in sources:
                raise CatalogueError(
                    f"Rule {rule.id} cites unknown source id {citation.source_id!r}"
                )
            _check_verification_log(rule, citation, log_by_key)

    rules_by_category: dict[str, list[Rule]] = {}
    for rule in rules:
        rules_by_category.setdefault(rule.category, []).append(rule)

    category_complete: dict[str, bool] = {}
    for category, bucket in rules_by_category.items():
        seen: set[tuple[int | str, ...]] = set()
        for rule in bucket:
            combo = tuple(rule.conditions[k] for k in sorted(rule.conditions))
            if combo in seen:
                condition_repr = dict(zip(sorted(rule.conditions), combo, strict=True))
                raise CatalogueError(
                    f"Category {category!r} has more than one rule for conditions "
                    f"{condition_repr}"
                )
            seen.add(combo)
        bucket.sort(key=lambda r: tuple(r.conditions[k] for k in sorted(r.conditions)))
        domain = _CATEGORY_DOMAINS.get(category)
        category_complete[category] = domain is not None and seen == domain

    return Catalogue(
        ruleset_version=RULESET_VERSION,
        sources=sources,
        rules_by_id=rules_by_id,
        rules_by_category=rules_by_category,
        category_complete=category_complete,
    )


@lru_cache(maxsize=1)
def get_catalogue() -> Catalogue:
    """Cached singleton. Tests that need a fresh load should call `build_catalogue()`."""
    return build_catalogue()

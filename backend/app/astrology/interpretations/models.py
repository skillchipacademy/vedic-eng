"""Pydantic models for the Phase 4A interpretation rule catalogue.

Every rule carries a stable id, an integer version, a `traditional_jyotish`
classification (never a scientific claim) and at least one source
citation. A citation's `verification` records whether a human reviewer has
confirmed its evidence (chapter/stanza/page/scan/excerpt) against the
named edition; citations without that confirmation are `unverified` and,
outside development, are not served by the API (see
`app.api.v1.interpretation`).

`Rule.effective_status` (Stage 2A, requirement 6) considers *every*
citation on a rule, not just the first: a single `disputed` or `rejected`
citation blocks the whole rule from public exposure even if another
citation on the same rule is `verified`. A rule's claimed status is
further cross-checked against an append-only review log at catalogue
build time (see `verification_log.py`); this module only validates the
shape of a single rule/citation in isolation.
"""

from __future__ import annotations

from datetime import date
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.astrology.interpretations.chart_facts import GRAHA_IDS


class VerificationStatus(StrEnum):
    UNVERIFIED = "unverified"
    IN_REVIEW = "in_review"
    VERIFIED = "verified"
    DISPUTED = "disputed"
    REJECTED = "rejected"


class SourceKind(StrEnum):
    CLASSICAL_TEXT = "classical_text"
    # Records that no classical-text locator has been identified yet;
    # never itself cited as a scientific or classical authority.
    META_UNSOURCED = "meta_unsourced"


class Source(BaseModel):
    """One entry in the source registry (`data/sources.json`)."""

    model_config = ConfigDict(extra="forbid")

    id: str
    kind: SourceKind
    title: str
    author: str | None = None
    translator: str | None = None
    publisher: str | None = None
    year: int | None = None
    url: str | None = None
    licence: str
    note: str | None = None

    def citation(self) -> str:
        """A short human-readable reference, used in API responses."""
        parts = [self.title]
        if self.translator:
            parts.append(f"tr. {self.translator}")
        if self.year:
            parts.append(str(self.year))
        return ", ".join(parts)


# Statuses that record a completed human review decision -- as opposed to
# `unverified` (no review attempted) or `in_review` (review in progress,
# outcome not yet decided) -- must carry who decided it and when.
_TERMINAL_REVIEW_STATUSES = frozenset(
    {VerificationStatus.VERIFIED, VerificationStatus.DISPUTED, VerificationStatus.REJECTED}
)


class Verification(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: VerificationStatus
    reviewer: str | None = None
    reviewed_on: date | None = None
    note: str | None = None

    @model_validator(mode="after")
    def _terminal_status_requires_review_metadata(self) -> Verification:
        if self.status in _TERMINAL_REVIEW_STATUSES and not (self.reviewer and self.reviewed_on):
            raise ValueError(
                f"Status {self.status.value!r} requires both 'reviewer' and 'reviewed_on' "
                "(a recorded human review decision)"
            )
        return self


class SourceCitation(BaseModel):
    """One citation of a rule against a source in the registry.

    `locator`, `chapter`, `stanza`, `page`, `scan_url`, `passage_type` and
    `excerpt` are the structured evidence fields (Stage 2A, requirement
    3). All are optional pending Stage 2B source capture; a `verified`
    citation requires all of them to be present (see the validator
    below), and `excerpt` is never serialized by the public API (it is
    the full original-language/English passage, kept for internal
    verification use only; see `app.api.v1.interpretation._item`).
    """

    model_config = ConfigDict(extra="forbid")

    source_id: str
    relation: Literal[
        "direct_verse",
        "paraphrase",
        "cross_reference",
        "general_tradition",
        "unsourced_pending_review",
    ]
    verification: Verification

    locator: str | None = None
    chapter: str | None = None
    stanza: str | None = None
    page: str | None = None
    scan_url: str | None = None
    passage_type: Literal["verse", "translators_note", "commentary", "editorial_summary"] | None = (
        None
    )
    excerpt: str | None = None

    @model_validator(mode="after")
    def _verified_requires_full_structured_evidence(self) -> SourceCitation:
        if self.verification.status != VerificationStatus.VERIFIED:
            return self
        missing = [
            name
            for name, value in (
                ("locator", self.locator),
                ("chapter", self.chapter),
                ("scan_url", self.scan_url),
                ("passage_type", self.passage_type),
                ("excerpt", self.excerpt),
            )
            if not value
        ]
        if missing:
            raise ValueError(
                f"A 'verified' citation of {self.source_id!r} requires {missing} to be set"
            )
        return self


class RuleText(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1)
    text: str = Field(min_length=1)
    themes: list[str] = Field(default_factory=list)


# Wording a deterministic traditional-reading engine must never produce:
# forecasts of death, illness, marriage timing or guaranteed outcomes.
# This is a coarse, intentionally small safety net; rule authors are still
# responsible for traditional, non-predictive phrasing.
_BANNED_PHRASES = (
    "will die",
    "death of",
    "will divorce",
    "diagnosed with",
    "guarantee",
    "certainly will",
    "exact date",
)

# Condition keys required for each category (Stage 2A, requirement 2).
# `lagna` and `house` are the categories with Stage 1 data; `moon_sign`,
# `nakshatra`, `graha_sign` and `graha_house` are schema-level
# forward-compatibility for Stage 2B content and currently have no rules.
_CATEGORY_CONDITION_KEYS: dict[str, frozenset[str]] = {
    "lagna": frozenset({"sign"}),
    "house": frozenset({"house"}),
    "moon_sign": frozenset({"sign"}),
    "nakshatra": frozenset({"nakshatra"}),
    "graha_sign": frozenset({"graha", "sign"}),
    "graha_house": frozenset({"graha", "house"}),
}


def _validate_condition_value(key: str, value: object) -> None:
    if key == "graha":
        if not (isinstance(value, str) and value in GRAHA_IDS):
            raise ValueError(f"condition {key!r} must be one of {GRAHA_IDS}, got {value!r}")
    elif key == "nakshatra":
        if not (isinstance(value, int) and 1 <= value <= 27):
            raise ValueError(f"condition {key!r} must be an integer 1-27, got {value!r}")
    elif key in ("sign", "house"):
        if not (isinstance(value, int) and 1 <= value <= 12):
            raise ValueError(f"condition {key!r} must be an integer 1-12, got {value!r}")
    else:
        raise ValueError(f"Unknown condition key {key!r}")


class Rule(BaseModel):
    """One interpretation rule: a traditional reading tied to a chart condition."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=r"^[A-Z0-9_]+\.[A-Z0-9_]+$")
    version: int = Field(ge=1)
    category: Literal["lagna", "house", "moon_sign", "nakshatra", "graha_sign", "graha_house"]
    conditions: dict[str, int | str]
    classification: Literal["traditional_jyotish"]
    content: dict[str, RuleText]
    sources: list[SourceCitation] = Field(min_length=1)
    caveats: list[str] = Field(default_factory=list)
    # Internal-only (Stage 2C, requirement 8): records what was deliberately
    # left out of the public `content` -- e.g. a sensitive or discriminatory
    # clause in the cited verse -- and why. Never serialized by the public
    # API (see `app.api.v1.interpretation._item`), unlike `caveats`, which is
    # public-facing methodological context.
    editorial_notes: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _requires_english_content(self) -> Rule:
        if "en" not in self.content:
            raise ValueError(f"Rule {self.id}: content must include an 'en' entry")
        return self

    @model_validator(mode="after")
    def _conditions_match_category(self) -> Rule:
        expected_keys = _CATEGORY_CONDITION_KEYS[self.category]
        if set(self.conditions) != expected_keys:
            raise ValueError(
                f"Rule {self.id}: category {self.category!r} requires condition keys "
                f"{sorted(expected_keys)}, got {sorted(self.conditions)}"
            )
        for key, value in self.conditions.items():
            try:
                _validate_condition_value(key, value)
            except ValueError as exc:
                raise ValueError(f"Rule {self.id}: {exc}") from exc
        return self

    @model_validator(mode="after")
    def _forbids_predictive_language(self) -> Rule:
        for locale_text in self.content.values():
            lowered = f"{locale_text.title} {locale_text.text}".lower()
            for phrase in _BANNED_PHRASES:
                if phrase in lowered:
                    raise ValueError(f"Rule {self.id}: disallowed phrase {phrase!r}")
        return self

    @property
    def citation_statuses(self) -> list[VerificationStatus]:
        """Status of every citation on this rule, in declaration order."""
        return [c.verification.status for c in self.sources]

    @property
    def effective_status(self) -> VerificationStatus:
        """Overall status considering *all* citations (Stage 2A, requirement 6).

        A `rejected` or `disputed` citation blocks the whole rule from
        public exposure even if another citation is `verified`: rejection
        or dispute wins over verification. The rule is only `verified`
        overall when every citation is independently `verified`.
        """
        statuses = self.citation_statuses
        if VerificationStatus.REJECTED in statuses:
            return VerificationStatus.REJECTED
        if VerificationStatus.DISPUTED in statuses:
            return VerificationStatus.DISPUTED
        if statuses and all(s == VerificationStatus.VERIFIED for s in statuses):
            return VerificationStatus.VERIFIED
        if VerificationStatus.IN_REVIEW in statuses:
            return VerificationStatus.IN_REVIEW
        return VerificationStatus.UNVERIFIED

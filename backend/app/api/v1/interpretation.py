"""Interpretation endpoint (Phase 4A, Stage 1: Lagna and House rules only).

Birth details never reach this endpoint: the client sends only the chart
facts (signs, houses, Nakshatra) it already received from
`/kundli/generate`. Nothing is recalculated and nothing is stored.

Unverified/in-review/disputed/rejected rules are included, with their
status marked, only when `APP_ENV` is explicitly `development` or
`testing` (Stage 2A, requirement 1). This is a fail-closed check: a
missing, empty, unrecognised, or `production` value never allows them.
Even then, a rule is only included outside that development view when it
is `verified` *and* its whole category is free of gaps (see
`Catalogue.is_servable_in_production`); `omitted.unverified_rules` counts
everything left out for either reason.

Phase 7 adds an authenticated beta preview for production
(`app.auth.beta_preview`): only when `INTERPRETATION_PREVIEW` is
`unverified-beta` *and* the request was vouched for by the local Nginx
with the shared proxy secret are `unverified` rules added to the
verified ones. `in_review`, `disputed` and `rejected` rules stay hidden,
`APP_ENV` stays `production`, and no rule's status changes.

A citation's `excerpt` (the full original-language/English passage kept
for internal verification; see `models.SourceCitation`) and its
`reviewer`/`reviewed_on` fields are internal review metadata and are
never included in this public response (Stage 2A editorial decision:
"Public users should see concise, traceable source references").
"""

from __future__ import annotations

from flask import current_app, jsonify, request

from app.api.v1 import api_v1
from app.api.v1.schemas import InterpretationRequestIn
from app.api.validation import parse_json_body
from app.astrology.interpretations.catalogue import Catalogue, get_catalogue
from app.astrology.interpretations.engine import (
    ENGINE_VERSION,
    InterpretationItem,
    interpret,
)
from app.auth.beta_preview import beta_preview_authorized

NOTICE = (
    "Traditional Jyotish interpretation. These readings describe "
    "traditional Jyotish beliefs associated with the chart positions "
    "below; they are not scientifically established and are not "
    "predictions of specific life events."
)

_PRODUCTION_DISCLAIMER = (
    "Each item separates a calculated fact (the chart position itself) from a traditional "
    "Jyotish interpretation of that position. Only interpretations that have been verified "
    "against their cited classical source by a qualified human reviewer, in a category with "
    "no gaps, are shown. 'Verified' means the cited source supports the interpretation; it is "
    "not a scientific claim and not a prediction of any life event."
)
_DEVELOPMENT_DISCLAIMER = (
    "Each item separates a calculated fact (the chart position itself) from a traditional "
    "Jyotish interpretation of that position. This development view also includes rules "
    "marked 'unverified', 'in_review', 'disputed' or 'rejected' so they can be reviewed before "
    "release; none of these statuses are a scientific claim, and only fully verified rules in "
    "a complete category are ever shown outside development or testing."
)
_BETA_PREVIEW_DISCLAIMER = (
    "Beta preview for invited testers. Each item separates a calculated fact (the chart "
    "position itself) from a traditional Jyotish interpretation of that position. Items "
    "marked 'unverified' are preliminary: they have not yet been checked against their cited "
    "classical source by a qualified human reviewer. Disputed and rejected interpretations "
    "are never shown. None of this is a scientific claim or a prediction of any life event."
)

# Stage 2A, requirement 1: a fail-closed allow-list, not a deny-list.
# Unverified content is served only when `APP_ENV` is exactly one of
# these values; anything else -- missing, empty, misspelled, or
# `production` -- fails closed to the production (verified-only) view.
_DEV_LIKE_ENVIRONMENTS = frozenset({"development", "testing"})


def _unverified_allowed(raw_app_env: object) -> bool:
    if not isinstance(raw_app_env, str):
        return False
    return raw_app_env.strip().lower() in _DEV_LIKE_ENVIRONMENTS


@api_v1.post("/interpretation/kundli")
def interpretation_kundli():
    body = parse_json_body(InterpretationRequestIn)
    catalogue = get_catalogue()
    include_unverified = _unverified_allowed(current_app.config.get("APP_ENV"))
    beta_preview = not include_unverified and beta_preview_authorized(current_app.config, request)

    result = interpret(
        body.chart, catalogue, body.sections, include_unverified, beta_preview=beta_preview
    )

    if include_unverified:
        disclaimer = _DEVELOPMENT_DISCLAIMER
    elif beta_preview:
        disclaimer = _BETA_PREVIEW_DISCLAIMER
    else:
        disclaimer = _PRODUCTION_DISCLAIMER

    return jsonify(
        {
            "engine_version": ENGINE_VERSION,
            "ruleset_version": catalogue.ruleset_version,
            "notice": NOTICE,
            "sections": [
                {
                    "id": section.id,
                    "title": section.title,
                    "items": [_item(item, catalogue) for item in section.items],
                }
                for section in result.sections
            ],
            "omitted": {"unverified_rules": result.omitted_unverified_rules},
            "disclaimer": disclaimer,
        }
    )


def _item(item: InterpretationItem, catalogue: Catalogue) -> dict:
    rule = item.rule
    text = rule.content["en"]
    return {
        "rule_id": rule.id,
        "rule_version": rule.version,
        "status": item.status.value,
        "fact": {"kind": "calculated", "text": item.fact_text},
        "interpretation": {
            "kind": rule.classification,
            "title": text.title,
            "text": text.text,
            "themes": text.themes,
        },
        "caveats": rule.caveats,
        "sources": [
            {
                "citation": catalogue.sources[c.source_id].citation(),
                "locator": c.locator,
                "chapter": c.chapter,
                "stanza": c.stanza,
                "page": c.page,
                "scan_url": c.scan_url,
                "passage_type": c.passage_type,
                "relation": c.relation,
                "verification_status": c.verification.status.value,
                "note": c.verification.note,
            }
            for c in rule.sources
        ],
    }

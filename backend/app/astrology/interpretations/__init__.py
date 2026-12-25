"""Traditional Jyotish interpretation rules with source verification status (Phase 4A).

This package turns an already-calculated chart (signs, houses, Nakshatra —
see `app.astrology.interpretations.chart_facts`) into traditional readings
drawn from a versioned rule catalogue (`catalogue.py`, `data/*.json`). It
performs no astronomical calculation and does not import the ephemeris,
Kundli or Dasha engines: see `tests/test_interpretation_isolation.py`.

Every rule is explicitly classified `traditional_jyotish` (never a
scientific claim) and carries one or more source citations, each with a
`verification` status: `unverified`, `in_review`, `verified`, `disputed`
or `rejected`. A rule's `effective_status` (`models.Rule`) considers every
citation, not just one, and a citation's claimed status is cross-checked
against an append-only review log at load time (`catalogue.py`,
`verification_log.py`): editing a rule's text or a citation's evidence
invalidates a stale `verified` status until it is reviewed again.

Content outside the development view is gated on two independent checks
(`app.api.v1.interpretation`): `APP_ENV` must be explicitly `development`
or `testing` (a fail-closed allow-list, not a deny-list), and each rule
must be `verified` in a category with no gaps
(`catalogue.Catalogue.is_servable_in_production`). The only exception in
production is the authenticated beta preview (`app.auth.beta_preview`),
which adds `unverified` rules but never `in_review`, `disputed` or
`rejected` ones.
"""

"""Deterministic Phase 4A interpretation engine.

`interpret()` is a pure function: the same chart facts, catalogue and
arguments always produce the same output, in the same order. It performs
no I/O, no randomness and no AI; it only looks up rules in an
already-loaded `Catalogue` and formats them alongside the matching
calculated fact.

Sign and Nakshatra names are small, fixed reference data, duplicated here
(rather than imported from `app.astrology.zodiac`) so this package has no
import-time dependency on the calculation packages at all; see
`tests/test_interpretation_isolation.py`. The same applies to the graha
display names below, which duplicate (by value) `PLANET_NAMES` in
`app.astrology.kundli.engine` rather than importing it.

A rule is only selected outside development when it is servable in
production (Stage 2A, requirement 9): every citation on it is `verified`
*and* its category has no gaps (`Catalogue.is_servable_in_production`).
The authenticated beta preview (Phase 7) additionally selects rules whose
effective status is `verified` or `unverified`; `in_review`, `disputed`
and `rejected` rules stay hidden there.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

from app.astrology.interpretations.catalogue import Catalogue
from app.astrology.interpretations.chart_facts import ChartFacts, sign_in_house
from app.astrology.interpretations.models import Rule, VerificationStatus

ENGINE_VERSION = "1.1.0"

Section = Literal["lagna", "houses", "moon_sign", "nakshatra"]

# All section ids the engine can produce (Stage 2C, requirement 14).
SUPPORTED_SECTIONS: tuple[Section, ...] = ("lagna", "houses", "moon_sign", "nakshatra")

# Sections returned when a caller omits `sections` entirely. Deliberately
# kept at the pre-Stage-2C pair (Stage 2C, requirement 15): expanding
# `SUPPORTED_SECTIONS` must not silently change the response shape for
# existing clients that never ask for `moon_sign`/`nakshatra` explicitly.
DEFAULT_SECTIONS: tuple[Section, ...] = ("lagna", "houses")

BETA_PREVIEW_STATUSES = frozenset({VerificationStatus.VERIFIED, VerificationStatus.UNVERIFIED})

# (English name, Sanskrit name), index 0 = Aries .. index 11 = Pisces.
# Matches `app.astrology.zodiac.SIGNS` by value; duplicated, not imported.
_SIGNS: tuple[tuple[str, str], ...] = (
    ("Aries", "Mesha"),
    ("Taurus", "Vrishabha"),
    ("Gemini", "Mithuna"),
    ("Cancer", "Karka"),
    ("Leo", "Simha"),
    ("Virgo", "Kanya"),
    ("Libra", "Tula"),
    ("Scorpio", "Vrishchika"),
    ("Sagittarius", "Dhanu"),
    ("Capricorn", "Makara"),
    ("Aquarius", "Kumbha"),
    ("Pisces", "Meena"),
)


def _sign_name(sign_number: int) -> str:
    return _SIGNS[sign_number - 1][0]


# 27 Nakshatras, index 0 = Ashwini .. index 26 = Revati. English names
# with the common alternate spelling used by the 1885 Iyer translation in
# parentheses where it differs materially (Stage 2C). Matches
# `app.astrology.nakshatra` by value where such a module exists;
# duplicated, not imported (see module docstring).
_NAKSHATRAS: tuple[tuple[str, str], ...] = (
    ("Ashwini", "Aswini"),
    ("Bharani", "Bharani"),
    ("Krittika", "Krittika"),
    ("Rohini", "Rohini"),
    ("Mrigashira", "Mrigasira"),
    ("Ardra", "Ardra"),
    ("Punarvasu", "Punarvasu"),
    ("Pushya", "Pushya"),
    ("Ashlesha", "Aslesha"),
    ("Magha", "Magha"),
    ("Purva Phalguni", "Purva Phalguni"),
    ("Uttara Phalguni", "Uttara Phalguni"),
    ("Hasta", "Hasta"),
    ("Chitra", "Chitra"),
    ("Swati", "Swati"),
    ("Vishakha", "Visakha"),
    ("Anuradha", "Anuradha"),
    ("Jyeshtha", "Jyeshtha"),
    ("Mula", "Mula"),
    ("Purva Ashadha", "Purva Ashadha"),
    ("Uttara Ashadha", "Uttara Ashadha"),
    ("Shravana", "Sravana"),
    ("Dhanishta", "Dhanishta"),
    ("Shatabhisha", "Satabhisha"),
    ("Purva Bhadrapada", "Purva Bhadrapada"),
    ("Uttara Bhadrapada", "Uttara Bhadrapada"),
    ("Revati", "Revati"),
)


def _nakshatra_name(nakshatra_number: int) -> str:
    return _NAKSHATRAS[nakshatra_number - 1][0]


# Stable, uppercase, underscore-safe id fragment for each Nakshatra
# (`NAKSHATRA.N01` .. `NAKSHATRA.N27`), independent of display spelling.
_NAKSHATRA_RULE_IDS: tuple[str, ...] = tuple(f"N{n:02d}" for n in range(1, 28))


# (English name, Sanskrit name) per graha id. Matches
# `app.astrology.kundli.engine.PLANET_NAMES` by value; duplicated, not
# imported (see module docstring).
_GRAHA_NAMES: dict[str, tuple[str, str]] = {
    "sun": ("Sun", "Surya"),
    "moon": ("Moon", "Chandra"),
    "mars": ("Mars", "Mangala"),
    "mercury": ("Mercury", "Budha"),
    "jupiter": ("Jupiter", "Guru"),
    "venus": ("Venus", "Shukra"),
    "saturn": ("Saturn", "Shani"),
    "rahu": ("Rahu", "Rahu"),
    "ketu": ("Ketu", "Ketu"),
}


def _graha_display_name(graha_id: str) -> str:
    """Human-readable name for a graha id (Stage 2A, requirement 10)."""
    english, sanskrit = _GRAHA_NAMES[graha_id]
    return english if english == sanskrit else f"{english} ({sanskrit})"


@dataclass(frozen=True)
class InterpretationItem:
    rule: Rule
    fact_text: str

    @property
    def status(self) -> VerificationStatus:
        return self.rule.effective_status


@dataclass(frozen=True)
class InterpretationSection:
    id: str
    title: str
    items: list[InterpretationItem]


@dataclass(frozen=True)
class InterpretationResult:
    sections: list[InterpretationSection]
    omitted_unverified_rules: int


def interpret(
    facts: ChartFacts,
    catalogue: Catalogue,
    sections: list[str],
    include_unverified: bool,
    *,
    beta_preview: bool = False,
) -> InterpretationResult:
    """Build the interpretation for one chart. Raises `ValueError` for an
    unsupported section id; callers map that to a 422 response.

    `include_unverified` is the development view (every status);
    `beta_preview` is the narrower authenticated beta view."""
    unknown = [s for s in sections if s not in SUPPORTED_SECTIONS]
    if unknown:
        raise ValueError(f"Unsupported section(s): {unknown}")

    select = _selector(catalogue, include_unverified, beta_preview)
    result_sections: list[InterpretationSection] = []
    omitted = 0

    for section_id in sections:
        handler = _SECTION_HANDLERS[section_id]
        section, skipped = handler(facts, catalogue, select)
        omitted += skipped
        result_sections.append(section)

    return InterpretationResult(sections=result_sections, omitted_unverified_rules=omitted)


Selector = Callable[[Rule], Rule | None]


def _selector(catalogue: Catalogue, include_unverified: bool, beta_preview: bool) -> Selector:
    def select(rule: Rule) -> Rule | None:
        if include_unverified:
            return rule
        if catalogue.is_servable_in_production(rule):
            return rule
        if beta_preview and rule.effective_status in BETA_PREVIEW_STATUSES:
            return rule
        return None

    return select


def _lagna_section(
    facts: ChartFacts, catalogue: Catalogue, select: Selector
) -> tuple[InterpretationSection, int]:
    sign_name = _sign_name(facts.lagna_sign)
    rule = catalogue.rule(f"LAGNA.{sign_name.upper()}")
    selected = select(rule)
    fact_text = f"Lagna (ascendant) is {sign_name} ({_SIGNS[facts.lagna_sign - 1][1]})."
    items = [InterpretationItem(rule=selected, fact_text=fact_text)] if selected else []
    return (
        InterpretationSection(id="lagna", title="Lagna (Ascendant)", items=items),
        0 if selected else 1,
    )


def _houses_section(
    facts: ChartFacts, catalogue: Catalogue, select: Selector
) -> tuple[InterpretationSection, int]:
    items: list[InterpretationItem] = []
    omitted = 0
    for house_number in range(1, 13):
        rule = catalogue.rule(f"HOUSE.H{house_number:02d}")
        selected = select(rule)
        if not selected:
            omitted += 1
            continue
        sign_number = sign_in_house(house_number, facts.lagna_sign)
        occupants = facts.occupants_of_house(house_number)
        occupant_names = [_graha_display_name(g) for g in occupants]
        occupant_text = (
            f"occupied by {', '.join(occupant_names)}"
            if occupant_names
            else "with no graha placed there"
        )
        fact_text = f"House {house_number} falls in {_sign_name(sign_number)}, {occupant_text}."
        items.append(InterpretationItem(rule=selected, fact_text=fact_text))
    return InterpretationSection(id="houses", title="The 12 Houses", items=items), omitted


def _moon_sign_section(
    facts: ChartFacts, catalogue: Catalogue, select: Selector
) -> tuple[InterpretationSection, int]:
    sign_name = _sign_name(facts.moon_sign)
    rule = catalogue.rule(f"MOON_SIGN.{sign_name.upper()}")
    selected = select(rule)
    fact_text = f"Moon (Chandra) is in {sign_name} ({_SIGNS[facts.moon_sign - 1][1]})."
    items = [InterpretationItem(rule=selected, fact_text=fact_text)] if selected else []
    return (
        InterpretationSection(id="moon_sign", title="Moon Sign (Rashi)", items=items),
        0 if selected else 1,
    )


def _nakshatra_section(
    facts: ChartFacts, catalogue: Catalogue, select: Selector
) -> tuple[InterpretationSection, int]:
    nakshatra_name = _nakshatra_name(facts.birth_nakshatra)
    rule_id = f"NAKSHATRA.{_NAKSHATRA_RULE_IDS[facts.birth_nakshatra - 1]}"
    rule = catalogue.rule(rule_id)
    selected = select(rule)
    fact_text = f"Birth Nakshatra is {nakshatra_name} (#{facts.birth_nakshatra})."
    items = [InterpretationItem(rule=selected, fact_text=fact_text)] if selected else []
    return (
        InterpretationSection(id="nakshatra", title="Birth Nakshatra", items=items),
        0 if selected else 1,
    )


_SECTION_HANDLERS = {
    "lagna": _lagna_section,
    "houses": _houses_section,
    "moon_sign": _moon_sign_section,
    "nakshatra": _nakshatra_section,
}

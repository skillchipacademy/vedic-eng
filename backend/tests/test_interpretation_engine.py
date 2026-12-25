"""Determinism and verified/unverified filtering for the interpretation engine."""

from __future__ import annotations

from datetime import date

import pytest

from app.astrology.interpretations.catalogue import build_catalogue
from app.astrology.interpretations.chart_facts import ChartFacts, house_of_sign
from app.astrology.interpretations.engine import interpret
from app.astrology.interpretations.models import Verification

PLANETS_BY_LAGNA_1 = [
    {"id": "sun", "sign": 4, "house": house_of_sign(4, 1)},
    {"id": "moon", "sign": 4, "house": house_of_sign(4, 1)},
    {"id": "mars", "sign": 1, "house": house_of_sign(1, 1)},
    {"id": "mercury", "sign": 3, "house": house_of_sign(3, 1)},
    {"id": "jupiter", "sign": 9, "house": house_of_sign(9, 1)},
    {"id": "venus", "sign": 2, "house": house_of_sign(2, 1)},
    {"id": "saturn", "sign": 10, "house": house_of_sign(10, 1)},
    {"id": "rahu", "sign": 6, "house": house_of_sign(6, 1)},
    {"id": "ketu", "sign": 12, "house": house_of_sign(12, 1)},
]


def _facts(lagna_sign: int) -> ChartFacts:
    planets = [
        {**p, "house": house_of_sign(p["sign"], lagna_sign)} for p in PLANETS_BY_LAGNA_1
    ]
    return ChartFacts.model_validate(
        {"lagna_sign": lagna_sign, "moon_sign": 4, "birth_nakshatra": 8, "planets": planets}
    )


@pytest.fixture(scope="module")
def catalogue():
    return build_catalogue()


@pytest.mark.parametrize("sign", range(1, 13))
def test_all_twelve_lagna_signs_select_the_matching_rule(catalogue, sign):
    facts = _facts(lagna_sign=sign)
    result = interpret(facts, catalogue, ["lagna"], include_unverified=True)
    (section,) = result.sections
    (item,) = section.items
    assert item.rule.conditions["sign"] == sign


def test_all_twelve_houses_are_present_and_in_order(catalogue):
    facts = _facts(lagna_sign=1)
    result = interpret(facts, catalogue, ["houses"], include_unverified=True)
    (section,) = result.sections
    assert [item.rule.conditions["house"] for item in section.items] == list(range(1, 13))


def test_interpret_is_deterministic(catalogue):
    facts = _facts(lagna_sign=5)
    first = interpret(facts, catalogue, ["lagna", "houses"], include_unverified=True)
    second = interpret(facts, catalogue, ["lagna", "houses"], include_unverified=True)
    first_ids = [item.rule.id for s in first.sections for item in s.items]
    second_ids = [item.rule.id for s in second.sections for item in s.items]
    assert first_ids == second_ids
    assert first.omitted_unverified_rules == second.omitted_unverified_rules


def test_production_mode_omits_unverified_rules(catalogue):
    facts = _facts(lagna_sign=5)
    result = interpret(facts, catalogue, ["lagna", "houses"], include_unverified=False)
    assert all(item.status.value == "verified" for s in result.sections for item in s.items)
    # Every Stage 1 rule is currently unverified (see test_interpretation_catalogue),
    # so in production mode every item is omitted and all 13 are counted.
    total_items = sum(len(s.items) for s in result.sections)
    assert total_items == 0
    assert result.omitted_unverified_rules == 13


def test_development_mode_includes_unverified_rules_with_a_status_marker(catalogue):
    facts = _facts(lagna_sign=5)
    result = interpret(facts, catalogue, ["lagna", "houses"], include_unverified=True)
    total_items = sum(len(s.items) for s in result.sections)
    assert total_items == 13
    assert result.omitted_unverified_rules == 0
    assert all(item.status.value == "unverified" for s in result.sections for item in s.items)


def test_fact_text_reports_lagna_sign_and_sanskrit_name(catalogue):
    facts = _facts(lagna_sign=1)
    result = interpret(facts, catalogue, ["lagna"], include_unverified=True)
    (item,) = result.sections[0].items
    assert item.fact_text == "Lagna (ascendant) is Aries (Mesha)."


def test_fact_text_reports_house_sign_and_occupants_with_human_readable_names(catalogue):
    """Stage 2A, requirement 10: raw graha ids like 'sun'/'moon' must not
    leak into user-facing text."""
    facts = _facts(lagna_sign=1)
    result = interpret(facts, catalogue, ["houses"], include_unverified=True)
    house_4 = next(i for i in result.sections[0].items if i.rule.conditions["house"] == 4)
    assert house_4.fact_text == "House 4 falls in Cancer, occupied by Sun (Surya), Moon (Chandra)."
    house_11 = next(i for i in result.sections[0].items if i.rule.conditions["house"] == 11)
    assert house_11.fact_text == "House 11 falls in Aquarius, with no graha placed there."


def test_fact_text_for_rahu_and_ketu_does_not_repeat_the_name(catalogue):
    """Rahu/Ketu have no distinct Sanskrit form in the display map, so the
    name should appear once, not as 'Rahu (Rahu)'."""
    facts = _facts(lagna_sign=1)
    result = interpret(facts, catalogue, ["houses"], include_unverified=True)
    house_6 = next(i for i in result.sections[0].items if i.rule.conditions["house"] == 6)
    assert house_6.fact_text == "House 6 falls in Virgo, occupied by Rahu."


def test_unsupported_section_raises_value_error(catalogue):
    facts = _facts(lagna_sign=1)
    with pytest.raises(ValueError, match="Unsupported section"):
        interpret(facts, catalogue, ["moon"], include_unverified=True)


def _any_overlapping_nakshatra(sign: int) -> int:
    """First Nakshatra number (1-27) whose arc overlaps `sign`'s 30-degree span."""
    from app.astrology.interpretations.chart_facts import _nakshatra_overlaps_sign

    return next(n for n in range(1, 28) if _nakshatra_overlaps_sign(n, sign))


def _any_overlapping_sign(nakshatra: int) -> int:
    """First sign number (1-12) whose 30-degree span overlaps `nakshatra`'s arc."""
    from app.astrology.interpretations.chart_facts import _nakshatra_overlaps_sign

    return next(s for s in range(1, 13) if _nakshatra_overlaps_sign(nakshatra, s))


def _facts_with_moon(moon_sign: int, birth_nakshatra: int) -> ChartFacts:
    planets = [
        {**p, "sign": moon_sign if p["id"] == "moon" else p["sign"]} for p in PLANETS_BY_LAGNA_1
    ]
    planets = [{**p, "house": house_of_sign(p["sign"], 1)} for p in planets]
    return ChartFacts.model_validate(
        {
            "lagna_sign": 1,
            "moon_sign": moon_sign,
            "birth_nakshatra": birth_nakshatra,
            "planets": planets,
        }
    )


@pytest.mark.parametrize("moon_sign", range(1, 13))
def test_all_twelve_moon_signs_select_the_matching_rule(catalogue, moon_sign):
    """Phase 2C, requirement 16: chart-fact matching for the new moon_sign section."""
    facts = _facts_with_moon(moon_sign, _any_overlapping_nakshatra(moon_sign))
    result = interpret(facts, catalogue, ["moon_sign"], include_unverified=True)
    (section,) = result.sections
    (item,) = section.items
    assert item.rule.conditions["sign"] == moon_sign
    assert item.rule.id.startswith("MOON_SIGN.")


@pytest.mark.parametrize("nakshatra", range(1, 28))
def test_all_twenty_seven_nakshatras_select_the_matching_rule(catalogue, nakshatra):
    """Phase 2C, requirement 16: chart-fact matching for the new nakshatra section."""
    moon_sign = _any_overlapping_sign(nakshatra)
    facts = _facts_with_moon(moon_sign, nakshatra)
    result = interpret(facts, catalogue, ["nakshatra"], include_unverified=True)
    (section,) = result.sections
    (item,) = section.items
    assert item.rule.conditions["nakshatra"] == nakshatra
    assert item.rule.id == f"NAKSHATRA.N{nakshatra:02d}"


def test_default_sections_constant_is_unchanged_by_the_expanded_supported_sections():
    """Phase 2C, requirement 15: backward compatibility. Expanding
    `SUPPORTED_SECTIONS` to 4 entries must not change `DEFAULT_SECTIONS`."""
    from app.astrology.interpretations.engine import DEFAULT_SECTIONS, SUPPORTED_SECTIONS

    assert DEFAULT_SECTIONS == ("lagna", "houses")
    assert set(SUPPORTED_SECTIONS) == {"lagna", "houses", "moon_sign", "nakshatra"}


def test_moon_sign_and_nakshatra_are_omitted_in_production_like_lagna_and_houses(catalogue):
    """Phase 2C, requirement 14: new categories stay unavailable in production
    until verification/completeness requirements are met, same as Stage 1."""
    facts = _facts(lagna_sign=5)
    result = interpret(facts, catalogue, ["moon_sign", "nakshatra"], include_unverified=False)
    assert all(len(s.items) == 0 for s in result.sections)
    assert result.omitted_unverified_rules == 2


def _verified_copy_of(rule):
    """A copy of `rule` with its first citation fully verified (Stage 2A
    structured evidence + reviewer/date)."""
    verified_citation = rule.sources[0].model_copy(
        update={
            "locator": "Ch. XVII, stanza 1",
            "chapter": "XVII",
            "scan_url": "https://archive.org/details/b2488442x",
            "passage_type": "verse",
            "excerpt": "...",
            "verification": Verification(
                status="verified", reviewer="J. Doe", reviewed_on=date(2026, 1, 1)
            ),
        }
    )
    return rule.model_copy(update={"sources": [verified_citation]})


def test_disputed_citation_blocks_production_exposure_even_if_category_is_complete(catalogue):
    """Stage 2A, requirement 6: a disputed citation must prevent public
    exposure even though lagna/house categories are otherwise complete."""
    from app.astrology.interpretations.catalogue import Catalogue

    facts = _facts(lagna_sign=1)
    aries_rule = catalogue.rule("LAGNA.ARIES")
    disputed_citation = aries_rule.sources[0].model_copy(
        update={
            "verification": Verification(
                status="disputed", reviewer="J. Doe", reviewed_on=date(2026, 1, 1)
            )
        }
    )
    disputed_rule = aries_rule.model_copy(update={"sources": [disputed_citation]})
    rules_by_id = {**catalogue.rules_by_id, "LAGNA.ARIES": disputed_rule}
    rules_by_category = {
        **catalogue.rules_by_category,
        "lagna": [disputed_rule],
    }
    patched = Catalogue(
        ruleset_version=catalogue.ruleset_version,
        sources=catalogue.sources,
        rules_by_id=rules_by_id,
        rules_by_category=rules_by_category,
        category_complete=catalogue.category_complete,
    )

    dev_result = interpret(facts, patched, ["lagna"], include_unverified=True)
    assert dev_result.sections[0].items[0].status.value == "disputed"

    prod_result = interpret(facts, patched, ["lagna"], include_unverified=False)
    assert prod_result.sections[0].items == []
    assert prod_result.omitted_unverified_rules == 1


def test_incomplete_category_is_hidden_from_production_even_if_the_matching_rule_is_verified(
    catalogue,
):
    """Stage 2A, requirement 9: a gap elsewhere in the category hides the
    whole category from production, even for a chart whose own matched
    rule happens to be verified -- so users never see a chart with silent
    gaps in some other sign/house."""
    from app.astrology.interpretations.catalogue import Catalogue

    facts = _facts(lagna_sign=1)
    aries_rule = catalogue.rule("LAGNA.ARIES")
    verified_rule = _verified_copy_of(aries_rule)
    patched = Catalogue(
        ruleset_version=catalogue.ruleset_version,
        sources=catalogue.sources,
        rules_by_id={**catalogue.rules_by_id, "LAGNA.ARIES": verified_rule},
        rules_by_category={**catalogue.rules_by_category, "lagna": [verified_rule]},
        category_complete={**catalogue.category_complete, "lagna": False},  # simulated gap
    )

    prod_result = interpret(facts, patched, ["lagna"], include_unverified=False)
    assert prod_result.sections[0].items == []
    assert prod_result.omitted_unverified_rules == 1

    dev_result = interpret(facts, patched, ["lagna"], include_unverified=True)
    assert dev_result.sections[0].items[0].status.value == "verified"


def test_a_fully_verified_and_complete_category_is_served_in_production(catalogue):
    from app.astrology.interpretations.catalogue import Catalogue

    facts = _facts(lagna_sign=1)
    aries_rule = catalogue.rule("LAGNA.ARIES")
    verified_rule = _verified_copy_of(aries_rule)
    patched = Catalogue(
        ruleset_version=catalogue.ruleset_version,
        sources=catalogue.sources,
        rules_by_id={**catalogue.rules_by_id, "LAGNA.ARIES": verified_rule},
        rules_by_category={**catalogue.rules_by_category, "lagna": [verified_rule]},
        category_complete={**catalogue.category_complete, "lagna": True},
    )

    prod_result = interpret(facts, patched, ["lagna"], include_unverified=False)
    assert len(prod_result.sections[0].items) == 1
    assert prod_result.sections[0].items[0].rule.id == "LAGNA.ARIES"
    assert prod_result.omitted_unverified_rules == 0

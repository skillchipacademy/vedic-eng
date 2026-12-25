"""Phase 2B source-capture file: page-image transcripts, not verified rules."""

from __future__ import annotations

import json
from pathlib import Path

from app.astrology.interpretations.catalogue import build_catalogue
from app.astrology.interpretations.models import VerificationStatus

CAPTURE = (
    Path(__file__).resolve().parents[1]
    / "app"
    / "astrology"
    / "interpretations"
    / "data"
    / "source_capture_iyer_1885.json"
)


def _capture() -> dict:
    return json.loads(CAPTURE.read_text(encoding="utf-8"))


def test_capture_file_does_not_mark_any_rule_verified():
    data = _capture()
    assert data["rules_marked_verified"] is False
    assert data["human_review_status"] == "pending"
    for passage in data["passages"]:
        assert passage["ready_for_human_review"] is True
        assert "verification_status" not in passage


def test_capture_covers_the_63_initial_release_positions():
    supports = [p["supports"] for p in _capture()["passages"]]
    assert sum(s.startswith("nakshatra ") for s in supports) == 27
    assert sum(s.startswith("moon sign ") for s in supports) == 12
    assert any(s.startswith("house significations, verse") for s in supports)
    assert any(s.startswith("house significations, translator") for s in supports)
    assert any("twelve Lagna signs" in s for s in supports)


def test_every_passage_cites_the_1885_page_image():
    for passage in _capture()["passages"]:
        assert passage["passage_type"] in {"verse", "translators_note"}
        assert passage["scan_page_url"].startswith(
            "https://archive.org/details/b2488442x/page/n"
        )
        assert passage["chapter"] in {"I", "XVI", "XVII", "XVIII"}
        assert passage["transcription"]


def test_satyacharya_extract_is_not_adopted_as_the_lagna_source():
    extract = next(p for p in _capture()["passages"] if p["id"].endswith("SATYACHARYA_EXTRACT"))
    assert extract["adopted_as_lagna_source"] is False
    assert extract["passage_type"] == "translators_note"


def test_loading_the_catalogue_still_leaves_every_rule_unverified():
    """The capture file must not be treated as rule content or as a review."""
    catalogue = build_catalogue()
    assert len(catalogue.rules_by_id) == 63
    assert all(
        rule.effective_status == VerificationStatus.UNVERIFIED
        for rule in catalogue.rules_by_id.values()
    )

"""P3c v3 §7–§8: display-layer text cleaning and clean annotation views."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from research_os.benchmark.tasks import REPO_ROOT

PACK = REPO_ROOT / "docs" / "evaluation" / "report-support-full" / "p3c" / "annotation_pack.json"

CLEAN_SHEET_HEADER = [
    "task_id",
    "claim_id",
    "claim_text",
    "evidence_text",
    "source_title",
    "label",
    "reason",
]

CLEAN_ITEM_KEYS = {
    "task_id",
    "claim_id",
    "claim_text",
    "claim_text_original",
    "claim_display_note",
    "evidence_text",
    "original_evidence_text",
    "evidence_display_note",
    "source_title",
}

EXPECTED_RULE_ORDER = [
    "ligature",
    "sigma_dup",
    "digit_pair_dup",
    "hyphen_join",
    "hyphen_compound",
    "whitespace",
]


def test_compound_sigma_and_digit_pair_sample() -> None:
    from research_os.reporting.display_clean import clean_display_text

    cleaned, rules = clean_display_text(r"(σ=15\sigma=15, 2525, 5050)")
    assert cleaned == "(σ=15, 25, 50)"
    assert rules  # compound input must apply at least one rule


def test_rule_order_is_the_six_frozen_ids() -> None:
    from research_os.reporting.display_clean import RULE_ORDER

    assert list(RULE_ORDER) == EXPECTED_RULE_ORDER


def test_hyphen_join_repairs_pdf_line_break() -> None:
    from research_os.reporting.display_clean import clean_display_text

    cases = {
        "Partic- ularly": "Particularly",
        "restora- tion": "restoration",
        "re- moval": "removal",
    }
    for source, expected in cases.items():
        cleaned, rules = clean_display_text(source)
        assert cleaned == expected, source
        assert "hyphen_join" in rules, (source, rules)


def test_hyphen_compound_keeps_the_hyphen() -> None:
    from research_os.reporting.display_clean import clean_display_text

    cases = {
        "Spatial- Frequency": "Spatial-Frequency",
        "Challenge- 60": "Challenge-60",
    }
    for source, expected in cases.items():
        cleaned, rules = clean_display_text(source)
        assert cleaned == expected, source
        assert "hyphen_compound" in rules, (source, rules)


def test_two_digit_repeat_and_unsplit_hyphenated_number_are_retained() -> None:
    from research_os.reporting.display_clean import clean_display_text

    cleaned, rules = clean_display_text("11-degradation")
    assert cleaned == "11-degradation"
    assert "digit_pair_dup" not in rules


def test_ligatures_are_expanded() -> None:
    from research_os.reporting.display_clean import clean_display_text

    assert clean_display_text("ﬁ")[0] == "fi"
    assert clean_display_text("ﬂ")[0] == "fl"


def test_clean_text_is_unchanged_and_idempotent() -> None:
    from research_os.reporting.display_clean import clean_display_text

    text = "The method improves SIDD by 0.44 dB."
    cleaned, rules = clean_display_text(text)
    assert cleaned == text
    assert rules == []

    again, rules_again = clean_display_text(cleaned)
    assert again == cleaned
    # Re-running a cleaned text must not produce any non-whitespace rule.
    assert all(rule == "whitespace" for rule in rules_again)


def test_decimals_are_not_split_by_digit_pair_rule() -> None:
    from research_os.reporting.display_clean import clean_display_text

    for value in ("0.30", "24.75", "8.94"):
        cleaned, _ = clean_display_text(f"PSNR {value} dB")
        assert value in cleaned


def test_annotation_views_clean_sheet_and_pack(tmp_path: Path) -> None:
    from scripts import build_annotation_views as views

    code = views.main(["--pack", str(PACK), "--out", str(tmp_path)])
    assert code == 0

    sheet = tmp_path / "annotation_sheet_clean.csv"
    raw = sheet.read_text(encoding="utf-8")
    assert r"\sigma" not in raw
    assert "2525" not in raw
    assert "5050" not in raw
    # One record per line: header + 35 data rows, no embedded field newlines.
    assert len(raw.splitlines()) == 36

    with sheet.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        assert reader.fieldnames == CLEAN_SHEET_HEADER
        rows = list(reader)
    assert len(rows) == 35
    for row in rows:
        assert row["label"] == ""
        assert row["reason"] == ""

    clean_pack = json.loads(
        (tmp_path / "annotation_pack_clean.json").read_text(encoding="utf-8")
    )
    source_pack = json.loads(PACK.read_text(encoding="utf-8"))
    assert clean_pack["schema"] == "p3c-annotation-blind-clean-v1"
    assert clean_pack["clean_rules"] == EXPECTED_RULE_ORDER
    assert [item["claim_id"] for item in clean_pack["items"]] == [
        item["claim_id"] for item in source_pack["items"]
    ]
    for item in clean_pack["items"]:
        assert set(item.keys()) == CLEAN_ITEM_KEYS, item
        assert isinstance(item["claim_display_note"], list)
        assert isinstance(item["evidence_display_note"], list)
        assert "source_excerpt" not in item

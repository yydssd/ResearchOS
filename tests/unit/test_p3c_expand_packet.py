"""Tests for the P2 report-level expansion packet (0 API, read-only DB)."""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import p3c_expand_build as pb  # noqa: E402
from conftest import require_artifacts  # noqa: E402


def _eligible_records() -> list[dict[str, object]]:
    require_artifacts(pb.DB_PATH)
    evidence = pb.jrs.load_evidence(pb.DB_PATH)
    return [r for r in pb.collect_records(evidence) if r["evidence_hit"]]


def test_normalize_strips_hedge_prefix_and_spacing() -> None:
    a = pb.normalize_text("The cited evidence indicates that  PSNR gains of 0.22 dB.")
    b = pb.normalize_text("psnr gains of 0.22 dB")
    assert a == b
    assert "cited evidence" not in a


def test_select_unique_keeps_one_per_norm_with_priority() -> None:
    records = _eligible_records()
    unique = pb._select_unique(records)
    norms = [r["norm"] for r in unique]
    assert len(norms) == len(set(norms))
    # llm wins over ledger/offline on a shared normalized claim.
    by_norm = {r["norm"]: r for r in unique}
    for record in records:
        winner = by_norm[record["norm"]]
        priority = {"llm": 0, "ledger": 1, "offline": 2}
        assert priority[str(winner["report_mode"])] <= priority[str(record["report_mode"])]


def test_build_claims_fields_complete_and_ids_unique() -> None:
    records = _eligible_records()
    claims, manifest = pb.build_claims(pb._select_unique(records))
    assert len(claims) == pb.inventory()["selected_n"]
    ids = [c["claim_id"] for c in claims]
    assert len(set(ids)) == len(ids)
    for claim in claims:
        for field in pb.REQUIRED_FIELDS:
            assert field in claim, f"missing {field} in {claim['claim_id']}"
        assert claim["evidence_text"].strip()
        assert claim["source_title"].strip()
        # excerpt keeps the cited evidence sentence (spacing-insensitive).
        assert " ".join(claim["evidence_text"].split()) in " ".join(
            claim["source_excerpt"].split()
        )
    # manifest mirrors claims one-to-one.
    assert {m["claim_id"] for m in manifest} == set(ids)


def test_no_label_leakage_in_packet() -> None:
    records = _eligible_records()
    claims, _ = pb.build_claims(pb._select_unique(records))
    scan = pb.anti_leak_scan(claims)
    assert scan["clean"] is True
    assert scan["forbidden_hits"] == []

    raw = json.dumps({"claims": claims}, ensure_ascii=False)
    for literal in pb.FORBIDDEN_LITERALS:
        assert f'"{literal}"' not in raw
    for claim in claims:
        for key in claim:
            assert key not in pb.FORBIDDEN_KEYS


def test_sheet_is_single_line_label_left_empty(tmp_path: Path) -> None:
    records = _eligible_records()
    claims, _ = pb.build_claims(pb._select_unique(records))
    pb.write_sheet(claims, tmp_path)
    rows = list(csv.reader((tmp_path / "annotation_sheet.csv").open(encoding="utf-8")))
    assert rows[0] == [
        "claim_id", "claim_text", "source_title", "evidence_text",
        "excerpt_preview", "label", "notes",
    ]
    assert len(rows) == len(claims) + 1
    for row in rows[1:]:
        assert row[5] == ""  # label
        assert row[6] == ""  # notes
        assert len(row[4]) <= pb.EXCERPT_PREVIEW_LIMIT
        for cell in row:
            assert "\n" not in cell and "\r" not in cell


def test_inventory_counts_are_reproducible() -> None:
    require_artifacts(pb.DB_PATH)
    inv = pb.inventory()
    assert inv["raw_records"] == 155
    assert inv["eligible_records"] == 155
    assert inv["selected_n"] == 83
    assert inv["selected_by_mode"] == {"ledger": 44, "llm": 35, "offline": 4}
    for dir_name, summary in inv["by_dir"].items():
        assert summary["evidence_hit"] == summary["claims"], dir_name
        assert summary["missing"] == []


def test_reused_old35_ids_are_distinct_and_label_free() -> None:
    records = _eligible_records()
    claims, manifest = pb.build_claims(pb._select_unique(records))
    reused = [m for m in manifest if m["reused_from_frozen35"]]
    assert len(reused) == 35
    for item in reused:
        assert item["claim_id"].startswith("x2:report:")
        assert not item["claim_id"].startswith("report:")
    legacy_ids = [c["claim_id"] for c in claims if c["claim_id"].startswith("report:")]
    assert legacy_ids == []


def test_contrast_subset_has_no_expected_label_field() -> None:
    require_artifacts(pb.DB_PATH)
    evidence = pb.jrs.load_evidence(pb.DB_PATH)
    records = [r for r in pb.collect_records(evidence) if r["evidence_hit"]]
    claims, _ = pb.build_claims(pb._select_unique(records))
    pairs = pb.contrast_subset(claims, evidence)
    assert len(pairs) == len(claims)
    for pair in pairs:
        for forbidden in ("expected", "label", "reason", "gold", "verdict"):
            assert forbidden not in pair
        assert pair["claimed_evidence_id"] != pair["wrong_evidence_id"]



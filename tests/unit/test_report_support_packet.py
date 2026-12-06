"""Tests for report-level judge packet and score aggregation."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
REPORT_DIR = REPO_ROOT / "reports" / "p8-closeout-p3"
DB_PATH = REPO_ROOT / "reports" / "bench-p8-round4" / "bench.db"

import sys

sys.path.insert(0, str(REPO_ROOT / "scripts"))
import judge_report_support as jrs  # noqa: E402
import score_report_support as srs  # noqa: E402

from conftest import require_artifacts  # noqa: E402


def test_parse_report_markdown_extracts_only_findings() -> None:
    text = """# Research Report

## Findings

1. Sentence one. _(evidence e_aaa; source Paper A)_
2. Sentence two. _(evidence e_bbb; source Paper B)_

## Coverage Gaps

- not a claim
"""
    findings = jrs.parse_report_markdown(text)
    assert [item["report_index"] for item in findings] == [1, 2]
    assert findings[0]["evidence_id"] == "e_aaa"
    assert findings[1]["claim_text"] == "Sentence two."


def test_centered_excerpt_keeps_evidence_when_spacing_differs() -> None:
    evidence = "PSNR dropping to 24.75 dB."
    chunk = "prefix  PSNR dropping to 24.75 dB. suffix"
    excerpt = jrs.centered_excerpt(evidence, chunk, limit=60)
    assert evidence in excerpt
    assert len(excerpt) <= 60


def test_build_claims_has_35_unique_report_ids() -> None:
    require_artifacts(REPORT_DIR, DB_PATH)
    claims = jrs.build_claims(REPORT_DIR, DB_PATH)
    assert len(claims) == 35
    ids = [claim["claim_id"] for claim in claims]
    assert len(set(ids)) == 35
    assert ids[0] == "report:aioir_001:01"
    assert all(claim["report_mode"] == "llm" for claim in claims)


def test_build_packet_is_blind_and_has_contrast(tmp_path: Path) -> None:
    require_artifacts(REPORT_DIR, DB_PATH)
    manifest = jrs.build_packet(REPORT_DIR, DB_PATH, tmp_path)
    assert manifest["claim_count"] == 35
    assert manifest["contrast_pair_count"] == 35
    a = (tmp_path / "judge_A.json").read_bytes()
    b = (tmp_path / "judge_B.json").read_bytes()
    assert a == b
    split = json.loads((tmp_path / "judge_split.json").read_text(encoding="utf-8"))
    assert len(split["double"]) == 35
    assert split["single"] == []
    pairs = json.loads((tmp_path / "contrast_pairs.json").read_text(encoding="utf-8"))["pairs"]
    assert len(pairs) == 35
    assert all(pair["expected"] == "unsupported" for pair in pairs)
    calibration = json.loads(
        (tmp_path / "calibration_subset.json").read_text(encoding="utf-8")
    )
    assert len(calibration["items"]) == 35


def test_summarize_reports_kappa_and_degenerate_note() -> None:
    claims = [
        {"claim_id": "report:t:01", "task_id": "t", "run_id": "r"},
        {"claim_id": "report:t:02", "task_id": "t", "run_id": "r"},
        {"claim_id": "report:t:03", "task_id": "t", "run_id": "r"},
    ]
    score = srs.summarize(
        Path("unused"),
        judge_a={"report:t:01": "supported", "report:t:02": "supported", "report:t:03": "supported"},
        judge_b={"report:t:01": "supported", "report:t:02": "supported", "report:t:03": "partial"},
        claims=claims,
        contrast_a={"report:t:01": "unsupported"},
        contrast_b={"report:t:02": "unsupported"},
    )
    assert score["agreement"] == pytest.approx(2 / 3)
    assert score["kappa"] == 0.0
    assert score["support_status"] == "SCREENING_ONLY"
    assert "prevalence-degenerate" in score["note"]


def test_summarize_rejects_id_mismatch() -> None:
    with pytest.raises(ValueError):
        srs.summarize(
            Path("unused"),
            judge_a={"report:t:01": "supported"},
            judge_b={"report:t:01": "supported"},
            claims=[
                {"claim_id": "report:t:01", "task_id": "t", "run_id": "r"},
                {"claim_id": "report:t:02", "task_id": "t", "run_id": "r"},
            ],
        )



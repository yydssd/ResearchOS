"""Unit tests for the 23-item support disagreement packet."""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from scripts.build_p1_support_disagreements import build, build_html  # noqa: E402
from scripts.render_p1_support_disagreements_md import render, render_blind, short_context  # noqa: E402


def _write(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


def _claim(cid: str, text: str) -> dict[str, str]:
    return {
        "claim_id": cid,
        "task_id": "aioir_001",
        "run_id": "baseline:aioir_001:r1",
        "claim_text": text,
        "evidence_text": text,
        "source_title": "Source",
        "section": "",
        "source_excerpt": text,
    }


def _packet(root: Path, name: str, labels_a: dict[str, str], labels_b: dict[str, str]) -> None:
    claims = [_claim(cid, f"claim {cid}") for cid in labels_a]
    _write(root / name / "judge_A.json", {"claims": claims})
    _write(
        root / name / "judge_A_v6_labels.json",
        {"labels": labels_a, "reasons": {k: "r1" for k in labels_a}, "calls": []},
    )
    _write(
        root / name / "judge_B_v2_labels.json",
        {"labels": labels_b, "reasons": {k: "r2" for k in labels_b}, "calls": []},
    )


def test_build_blinds_system_and_clears_labels(tmp_path: Path) -> None:
    _packet(
        tmp_path,
        "ros-packet",
        {"r1": "supported"},
        {"r1": "supported"},
    )
    _packet(
        tmp_path,
        "baseline_a",
        {"a1": "supported", "a2": "partial"},
        {"a1": "partial", "a2": "partial"},
    )
    _packet(
        tmp_path,
        "baseline_b",
        {"b1": "partial"},
        {"b1": "partial"},
    )
    public = build(tmp_path)
    assert public["count"] == 1
    assert public["items"][0]["blind_id"] == "CSD-001"
    assert public["items"][0]["label_1"] != public["items"][0]["label_2"]
    assert "system" not in public["items"][0]
    assert "claim_id" not in public["items"][0]

    mapping = json.loads((tmp_path / "support_disagreements_mapping.json").read_text(encoding="utf-8"))
    assert mapping["CSD-001"]["system"] == "Baseline A"

    rows = list(csv.DictReader((tmp_path / "support_disagreements.csv").open(encoding="utf-8-sig")))
    assert len(rows) == 1
    assert rows[0]["adjudicated_label"] == ""
    assert rows[0]["label_1"] != rows[0]["label_2"]

    blind = list(
        csv.DictReader((tmp_path / "support_disagreements_blind.csv").open(encoding="utf-8-sig"))
    )
    assert len(blind) == 1
    assert blind[0]["label"] == ""
    assert "label_1" not in blind[0]


def test_build_html_contains_choices_and_no_system(tmp_path: Path) -> None:
    _packet(
        tmp_path,
        "ros-packet",
        {"r1": "supported"},
        {"r1": "supported"},
    )
    _packet(
        tmp_path,
        "baseline_a",
        {"a1": "supported"},
        {"a1": "partial"},
    )
    _packet(
        tmp_path,
        "baseline_b",
        {"b1": "partial"},
        {"b1": "partial"},
    )
    public = build(tmp_path)
    html = build_html(public)
    assert "CSD-001" in html
    assert "supported" in html and "partial" in html and "unsupported" in html
    assert "Baseline A" not in html
    assert "Baseline B" not in html


def test_markdown_sheet_has_one_decision_per_item(tmp_path: Path) -> None:
    _packet(
        tmp_path,
        "ros-packet",
        {"r1": "supported"},
        {"r1": "supported"},
    )
    _packet(
        tmp_path,
        "baseline_a",
        {"a1": "supported"},
        {"a1": "partial"},
    )
    _packet(
        tmp_path,
        "baseline_b",
        {"b1": "partial"},
        {"b1": "partial"},
    )
    public = build(tmp_path)
    md = render(public)
    assert "### 01. `CSD-001`" in md
    assert md.count("**裁决**：☐ supported") == 1
    assert "Baseline A" not in md
    assert "Baseline B" not in md

    blind = render_blind(public)
    assert "### 01. `CSD-001`" in blind
    assert blind.count("**裁决**：☐ supported") == 1
    assert "判官甲" not in blind
    assert "Baseline A" not in blind


def test_short_context_drops_long_excerpts() -> None:
    assert short_context({"source_excerpt": "x" * 700, "evidence_text": "e"}) == ""
    assert short_context({"source_excerpt": "short context", "evidence_text": "e"}) == "short context"

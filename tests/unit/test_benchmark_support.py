"""Unit tests for the five-task report-level support screening score."""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from scripts.score_p1_support import (  # noqa: E402
    cohen_kappa,
    pabak,
    score_system,
    wilson_ci,
)


def _write(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


def _packet(tmp_path: Path) -> Path:
    claims = [
        {"claim_id": "c1", "task_id": "t1", "claim_text": "a", "evidence_text": "a"},
        {"claim_id": "c2", "task_id": "t1", "claim_text": "b", "evidence_text": "b"},
    ]
    _write(tmp_path / "judge_A.json", {"claims": claims})
    _write(
        tmp_path / "judge_A_v6_labels.json",
        {"labels": {"c1": "supported", "c2": "partial"}, "calls": []},
    )
    _write(
        tmp_path / "judge_B_v2_labels.json",
        {"labels": {"c1": "supported", "c2": "unsupported"}, "calls": []},
    )
    _write(
        tmp_path / "contrast_A_v6_labels.json",
        {"labels": {"c1": "unsupported", "c2": "unsupported"}, "calls": []},
    )
    _write(
        tmp_path / "contrast_B_v2_labels.json",
        {"labels": {"c1": "unsupported", "c2": "unsupported"}, "calls": []},
    )
    return tmp_path


def test_kappa_perfect_and_degenerate() -> None:
    assert cohen_kappa([("supported", "supported"), ("partial", "partial")]) == 1.0
    assert cohen_kappa([("supported", "partial"), ("partial", "supported")]) == -1.0
    assert pabak([("supported", "supported"), ("partial", "partial")]) == 1.0


def test_wilson_ci_bounds() -> None:
    assert wilson_ci(0.5, 10)["low"] < 0.5 < wilson_ci(0.5, 10)["high"]
    assert wilson_ci(0.0, 0) == {"low": 0.0, "high": 0.0}


def test_score_system_reads_labels_and_contrast(tmp_path: Path) -> None:
    packet = _packet(tmp_path)
    score = score_system(packet, "Test")
    assert score["n"] == 2
    assert score["strict"]["A_v6"] == 0.5
    assert score["strict"]["A_v2"] == 0.5
    assert score["agreement"]["agree"] == 1
    assert score["agreement"]["rate"] == 0.5
    assert score["contrast"]["A_v6_unsupported"] == 2
    assert score["contrast"]["A_v6_n"] == 2


def test_score_system_rejects_missing_labels(tmp_path: Path) -> None:
    packet = _packet(tmp_path)
    (packet / "judge_B_v2_labels.json").unlink()
    try:
        score_system(packet, "Test")
    except FileNotFoundError:
        return
    raise AssertionError("missing labels should fail")

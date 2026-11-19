"""Contract tests for the P3c expansion scorer (n=83, read-only)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import score_p3c_expand as scorer  # noqa: E402

PACKET_DIR = REPO_ROOT / "docs" / "evaluation" / "p3c_expand"


def _load() -> tuple[dict, dict]:
    score = scorer.score_expand(PACKET_DIR)
    slices = scorer.build_slices(score, PACKET_DIR)
    return score, slices


def test_preflight_passes_on_frozen_expand_artifacts() -> None:
    score, _ = _load()
    pre = score["preflight"]
    assert pre["pass"] is True
    assert pre["packet_n"] == 83
    assert pre["packet_ids_unique"] is True
    assert pre["packet_leak"]["clean"] is True
    assert pre["annotator_kind"] == "human"
    for side in ("human", "A", "B"):
        assert pre[side]["labels_missing"] == []
        assert pre[side]["ids_unknown"] == []
        assert pre[side]["ids_duplicate"] == []
        assert pre[side]["invalid_labels"] == {}
    assert pre["secret_scan"]["clean"] is True
    assert pre["profile_render"]["A"]["render_hash_match"] is True
    assert pre["profile_render"]["B"]["render_hash_match"] is True


def test_overall_distributions_and_metrics() -> None:
    score, _ = _load()
    assert score["n"] == 83
    assert score["human_distribution"] == {
        "supported": 79,
        "partial": 3,
        "unsupported": 1,
        "unclear": 0,
    }
    a, b = score["judges"]["A"], score["judges"]["B"]
    assert a["agreement"]["count"] == 78
    assert b["agreement"]["count"] == 79
    assert a["kappa"] == 0.4188
    assert b["kappa"] == 0.3211
    assert score["consensus_kappa"] == 0.3211
    assert score["gate"] == "SCREENING_ONLY"
    assert score["human_calibration"] is False
    # confusion row sums equal the human-side marginal; column sums match judge.
    for judge in (a, b):
        matrix = judge["confusion"]
        for human_label in scorer.LABELS:
            row_total = sum(matrix[human_label].values())
            assert row_total == score["human_distribution"][human_label]
        for judge_label in scorer.LABELS:
            col_total = sum(matrix[h][judge_label] for h in scorer.LABELS)
            assert col_total == judge["judge_distribution"][judge_label]


def test_slice_partition_covers_all_claims() -> None:
    _, slices = _load()
    assert slices["by_prefix"]["old35"]["n"] == 35
    assert slices["by_prefix"]["new48"]["n"] == 48
    modes = slices["by_report_mode"]
    assert modes["ledger"]["n"] == 44
    assert modes["offline"]["n"] == 4
    assert modes["llm"]["n"] == 35
    assert modes["ledger"]["n"] + modes["offline"]["n"] + modes["llm"]["n"] == 83


def test_human_non_supported_subset_four_claims() -> None:
    _, slices = _load()
    ns = slices["human_non_supported"]
    assert ns["n"] == 4
    assert ns["A_correct"] == 2
    assert ns["B_correct"] == 1
    partials = [m for m in ns["members"] if m["human"] == "partial"]
    assert len(partials) == 3
    assert sum(m["A_correct"] for m in partials) == 1
    assert sum(m["B_correct"] for m in partials) == 0

    predicted = slices["judge_predicted_non_supported"]
    assert predicted["A_partial"]["n"] == 4
    assert predicted["A_partial"]["correct"] == 1
    assert predicted["A_unsupported"]["n"] == 1
    assert predicted["A_unsupported"]["correct"] == 1
    assert predicted["B_non_supported"]["n"] == 2
    assert predicted["B_non_supported"]["correct"] == 1


def test_frozen_35_baseline_reproduced_under_old_human_labels() -> None:
    _, slices = _load()
    old = slices["old35_label_basis"]["frozen_judges_vs_old_human"]
    assert old["A"]["agreement"]["count"] == 35
    assert old["A"]["kappa"] == 1.0
    assert old["B"]["agreement"]["count"] == 34
    assert old["B"]["kappa"] == 0.6535

    new = slices["old35_label_basis"]["expand_judges_vs_new_human"]
    assert new["A"]["agreement"]["count"] == 33
    assert new["B"]["agreement"]["count"] == 33
    # B predicts supported on all 35 reused claims, so observed == chance.
    assert new["B"]["kappa"] == 0.0


def test_cost_totals_match_raw_usage() -> None:
    score, _ = _load()
    comb = score["cost"]["combined"]
    assert comb["calls"] == 14
    assert comb["retries"] == 0
    assert comb["errors"] == []
    assert comb["tokens"]["total_tokens"] == 89491
    assert comb["tokens"]["prompt_tokens"] == 55300
    assert comb["tokens"]["completion_tokens"] == 34191

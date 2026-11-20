"""Contract tests for the P3c expansion scorer (n=83, read-only)."""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import score_p3c_expand as scorer  # noqa: E402

PACKET_DIR = REPO_ROOT / "docs" / "evaluation" / "p3c_expand"
V2_LABELS = "labels_user.v2.json"
V1_LABELS = "labels_user.json"


def _load() -> tuple[dict, dict]:
    score = scorer.score_expand(PACKET_DIR)
    slices = scorer.build_slices(score, PACKET_DIR)
    return score, slices


def _score(
    policy: str = "min",
    split: str = "dev",
    labels: str = V1_LABELS,
) -> dict:
    return scorer.score_expand(
        PACKET_DIR,
        gate_policy=policy,
        split=split,
        human_labels_file=labels,
    )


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


# ---------------------------------------------------------------------------
# G1 gate policy (a_primary_b_diagnostic) + split-aware gate, v2 labels.
# ---------------------------------------------------------------------------


def test_v2_human_distribution_77_5_1() -> None:
    score = _score(policy="a_primary_b_diagnostic", labels=V2_LABELS)
    assert score["human_distribution"] == {
        "supported": 77,
        "partial": 5,
        "unsupported": 1,
        "unclear": 0,
    }
    assert score["rubric_version"] == "v2"
    assert score["human_labels_file"] == V2_LABELS


def test_g1_v2_metrics_consensus_is_kappa_a() -> None:
    score = _score(policy="a_primary_b_diagnostic", labels=V2_LABELS)
    a, b = score["judges"]["A"], score["judges"]["B"]
    assert a["agreement"]["count"] == 80
    assert a["agreement"]["ratio"] == round(80 / 83, 4)
    assert b["agreement"]["count"] == 77
    assert b["agreement"]["ratio"] == round(77 / 83, 4)
    assert a["kappa"] == 0.7111
    assert b["kappa"] == 0.2350
    # G1: consensus tracks A only; B is diagnostic.
    assert score["consensus_kappa"] == a["kappa"]
    assert score["consensus_basis"].startswith("kappa.A")
    assert a["role"] == "gate_primary"
    assert b["role"] == "diagnostic"


def test_g1_dev_does_not_upgrade_even_with_kappa_above_threshold() -> None:
    score = _score(policy="a_primary_b_diagnostic", split="dev", labels=V2_LABELS)
    assert score["gate"] == "SCREENING_ONLY"
    assert score["gate_reason"] == "dev_only"
    assert score["gate_reasons"] == ["dev_only"]
    assert score["human_calibration"] is False


def test_g1_heldout_promotes_when_kappa_and_wilson_pass() -> None:
    score = _score(policy="a_primary_b_diagnostic", split="heldout", labels=V2_LABELS)
    assert score["judges"]["A"]["kappa"] == 0.7111
    assert score["judges"]["A"]["wilson95"][0] >= scorer.GATE_MIN_WILSON_LOWER
    assert score["gate"] == "MEASURED_CANDIDATE"
    assert score["gate_reason"] is None
    assert score["gate_reasons"] == []
    assert score["human_calibration"] is True


def test_min_policy_consensus_is_min_and_has_no_diagnostic_block() -> None:
    score = _score(policy="min", split="dev", labels=V2_LABELS)
    assert score["consensus_kappa"] == min(0.7111, 0.2350)
    assert score["consensus_basis"] == "min(kappa.A,kappa.B)"
    assert "diagnostic" not in score["judges"]["B"]
    assert score["judges"]["A"]["role"] == "calibrated"
    assert score["judges"]["B"]["role"] == "calibrated"


def test_min_heldout_below_kappa_stays_screening_only() -> None:
    # v1 labels: consensus min(0.4188, 0.3211) = 0.3211 < 0.60 even on heldout.
    score = _score(policy="min", split="heldout", labels=V1_LABELS)
    assert score["gate"] == "SCREENING_ONLY"
    assert score["gate_reason"] == "kappa_below_threshold"
    assert "kappa_below_threshold" in score["gate_reasons"]


def test_g1_diagnostic_block_has_all_required_fields() -> None:
    score = _score(policy="a_primary_b_diagnostic", labels=V2_LABELS)
    diag = score["judges"]["B"]["diagnostic"]
    for key in (
        "partial_recall",
        "unsupported_recall",
        "false_positives",
        "unclear_count",
        "disagreements",
    ):
        assert key in diag
    assert diag["partial_recall"] == 0.0
    assert diag["partial_total"] == 5
    assert diag["partial_correct"] == 0
    assert diag["unsupported_recall"] == 1.0
    assert diag["unsupported_total"] == 1
    assert diag["unsupported_correct"] == 1
    assert diag["false_positive_count"] == 1
    assert diag["unclear_count"] == 1
    assert len(diag["disagreements"]) == 6
    # The single false positive: human supported, B judged unclear.
    fp = diag["false_positives"]
    assert len(fp) == 1
    assert fp[0]["human"] == "supported"
    assert fp[0]["judge"] == "unclear"


def test_gate_evaluator_unit_reasons() -> None:
    gate, reasons = scorer._evaluate_gate(
        "human", 83, 0.30, [0.90], "min", "heldout"
    )
    assert gate == "SCREENING_ONLY"
    assert "kappa_below_threshold" in reasons

    gate, reasons = scorer._evaluate_gate(
        "human", 83, 0.70, [0.40], "min", "heldout"
    )
    assert gate == "SCREENING_ONLY"
    assert "wilson_lower_below_threshold" in reasons

    gate, reasons = scorer._evaluate_gate(
        "human", 20, 0.70, [0.90], "min", "heldout"
    )
    assert gate == "SCREENING_ONLY"
    assert "n_below_threshold" in reasons

    gate, reasons = scorer._evaluate_gate(
        "model-annotated", 83, 0.70, [0.90], "min", "heldout"
    )
    assert gate == "SCREENING_ONLY"
    assert "annotator_not_human" in reasons

    gate, reasons = scorer._evaluate_gate(
        "human", 83, 0.70, [0.60], "min", "heldout"
    )
    assert gate == "MEASURED_CANDIDATE"
    assert reasons == []


def test_v1_min_dev_reproduces_original_score_json_with_zero_diff() -> None:
    original = json.loads(
        (PACKET_DIR / "score" / "annotation_score.json").read_text(encoding="utf-8")
    )
    recomputed = _score(policy="min", split="dev", labels=V1_LABELS)

    extra = {
        "human_labels_file",
        "rubric_version",
        "gate_policy",
        "split",
        "gate_reason",
        "gate_reasons",
    }

    def project(payload: dict) -> dict:
        out = {k: v for k, v in payload.items() if k not in extra}
        for judge in out["judges"].values():
            judge.pop("role", None)
        return out

    left = copy.deepcopy(original)
    right = project(copy.deepcopy(recomputed))
    left.pop("generated_at")
    right.pop("generated_at")

    diffs: list[tuple[str, object, object]] = []

    def walk(a: object, b: object, path: str = "") -> None:
        if type(a) is not type(b):
            diffs.append((path, a, b))
            return
        if isinstance(a, dict):
            for key in set(a) | set(b):
                walk(a.get(key), b.get(key), f"{path}/{key}")
        elif isinstance(a, list):
            if a != b:
                diffs.append((path, a, b))
        elif a != b:
            diffs.append((path, a, b))

    walk(left, right)
    assert diffs == []

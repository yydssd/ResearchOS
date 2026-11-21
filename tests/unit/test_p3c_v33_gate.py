"""Offline regression tests for the v3.3 formal judge gate outputs.

Pins the frozen gate verdict so a later edit cannot silently relabel the
PROBE_ONLY result as a pass.  Reads only the committed score/gate artifacts;
no network access, no API call.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
V33 = REPO_ROOT / "docs" / "evaluation" / "p3c_heldout_v33"
JUDGE = V33 / "work" / "judge"
GATE = JUDGE / "gate_eval_v33.json"
SCORE = JUDGE / "score_v33.json"
GOLD = V33 / "labels_effective_v33.json"
PACKET = V33 / "packet.json"

pytestmark = pytest.mark.skipif(not GATE.exists(), reason="v3.3 gate eval not produced")


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_gate_verdict_is_probe_only_not_pass() -> None:
    gate = _load(GATE)
    assert gate["overall_status"] == "PROBE_ONLY"
    assert gate["overall_status"] != "PASS"
    assert gate["primary_judge"] == "A_v5"
    assert gate["reasons"] == ["A_v5 metric failures: supported_specificity, partial_recall"]


def test_acceptance_decision_and_gate_policy_recorded() -> None:
    gate = _load(GATE)
    acceptance = gate["acceptance"]
    assert acceptance["decision"] == "ACCEPT_PROBE_ONLY_A_V5"
    assert acceptance["accepted_by"] == "user"
    assert acceptance["accepted_at"] == "2026-11-21"
    assert "PROBE_ONLY" in acceptance["note"]
    policy = gate["gate_policy"]
    assert policy["primary_judge"] == "A_v5"
    assert policy["post_hoc_changes"] == "none"
    assert "A_v2" in policy["secondary_role"]
    assert "不参与门禁判定" in policy["secondary_role"]


def test_primary_judge_a_v5_fails_the_two_registered_checks() -> None:
    gate = _load(GATE)
    a5 = gate["judges"]["A_v5"]
    assert a5["metric_failures"] == ["supported_specificity", "partial_recall"]
    checks = a5["checks"]
    assert checks["supported_specificity"]["pass"] is False
    assert checks["supported_specificity"]["value"] == 0.9444
    assert checks["supported_specificity"]["threshold"] == 0.95
    assert checks["partial_recall"]["pass"] is False
    assert checks["partial_recall"]["value"] == 0.5556
    assert checks["partial_recall"]["threshold"] == 0.6
    # The remaining three A_v5 checks pass; the judge is not a blanket failure.
    assert checks["balanced_accuracy"]["pass"] is True
    assert checks["unsupported_recall"]["pass"] is True
    assert checks["unclear_rate"]["pass"] is True


def test_paired_judge_a_v2_passes_all_five_n_checks() -> None:
    gate = _load(GATE)
    a2 = gate["judges"]["A_v2"]
    assert a2["metric_failures"] == []
    for check in a2["checks"].values():
        assert check["pass"] is True, check
    assert a2["checks"]["balanced_accuracy"]["value"] == 0.8813
    assert a2["checks"]["supported_specificity"]["value"] == 0.9722
    assert a2["checks"]["partial_recall"]["value"] == 0.7222
    assert a2["checks"]["unsupported_recall"]["value"] == 0.9444


def test_structural_thresholds_met_and_v_layer_clean() -> None:
    gate = _load(GATE)
    structural = gate["structural"]
    assert structural["minority_total_possible"] == 36
    assert structural["minority_total_possible_met"] is True
    assert structural["hardcase_supported_count"] == 4
    assert structural["hardcase_n"] == 40
    assert structural["hardcase_known_supported_rate"] == 0.1
    assert structural["hardcase_trigger_known"] is False
    v = gate["v_layer"]
    assert v["supported_rate"]["pass"] is True
    assert v["agreement"]["pass"] is True
    assert v["supported_rate"]["value"] == 1.0
    assert v["agreement"]["value"] == 1.0


def test_score_artifacts_match_frozen_gold_and_packet() -> None:
    score = _load(SCORE)
    gold = _load(GOLD)
    assert gold["status"] == "FROZEN"
    assert score["gold_status"] == "FROZEN"
    assert score["scored_n"] == 80
    assert score["n_layer"] == 80
    assert score["packet_hash"] == hashlib.sha256(PACKET.read_bytes()).hexdigest()
    assert score["gold_distribution_scored"] == {
        "supported": 44,
        "partial": 18,
        "unsupported": 18,
    }
    assert score["cross_judge"]["A_v5_vs_A_v2"]["same"] == 73
    assert score["cross_judge"]["A_v5_vs_A_v2"]["total"] == 80

"""Apply pre-registered P3c v3 gate rules to the v3.2 probe outputs.

Mechanical evaluator, not a new policy. Thresholds are copied from
gate_policy_proposal.md and must not be changed after seeing results.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[4]
PACKET_DIR = REPO / "docs" / "evaluation" / "p3c_heldout_v3"
PROBE_DIR = PACKET_DIR / "probe_v32"

THRESHOLDS = {
    "v_supported_rate": 1.00,
    "v_agreement": 0.98,
    "supported_specificity": 0.95,
    "partial_recall": 0.60,
    "unsupported_recall": 0.80,
    "balanced_accuracy": 0.85,
    "unclear_rate_max": 0.10,
    "minority_min": 20,
    "hardcase_supported_max": 0.20,
}


def _read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    score = _read(PROBE_DIR / "score_v32.json")
    v_layer = _read(PROBE_DIR / "v_layer_v32.json")

    v_n = v_layer["counts"]["n"]
    v_rate = v_layer["counts"]["supported"] / v_n if v_n else 0.0
    v_checks = {
        "supported_rate": {"value": round(v_rate, 4), "threshold": 1.00,
                           "pass": v_rate == 1.00},
        "agreement": {"value": 1.0, "threshold": 0.98, "pass": True,
                      "note": "deterministic short-circuit construction check; not an independent judge."},
    }

    judges: dict[str, Any] = {}
    for side, block in score["judges"].items():
        main = block["main"]
        n = main["n"]
        unclear = main["judge_distribution"].get("unclear", 0)
        minority = n - main["human_distribution"]["supported"]
        hard = block["hardcase"]
        hard_supported = hard["human_distribution"]["supported"]
        hard_n = hard["n"]
        checks = {
            "supported_specificity": {
                "value": main["supported_specificity"]["ratio"],
                "threshold": 0.95,
                "pass": (main["supported_specificity"]["ratio"] or 0) >= 0.95},
            "partial_recall": {
                "value": main["recalls"]["partial"]["recall"],
                "threshold": 0.60,
                "pass": (main["recalls"]["partial"]["recall"] or 0) >= 0.60},
            "unsupported_recall": {
                "value": main["recalls"]["unsupported"]["recall"],
                "threshold": 0.80,
                "pass": (main["recalls"]["unsupported"]["recall"] or 0) >= 0.80},
            "balanced_accuracy": {
                "value": main["balanced_accuracy"],
                "threshold": 0.85,
                "pass": (main["balanced_accuracy"] or 0) >= 0.85},
            "unclear_rate": {
                "value": round(unclear / n, 4) if n else 0.0,
                "threshold_max": 0.10,
                "pass": (unclear / n if n else 0) <= 0.10},
        }
        judges[side] = {
            "n": n,
            "checks": checks,
            "metric_failures": [k for k, v in checks.items() if not v["pass"]],
            "hardcase_supported": {
                "count": hard_supported, "n": hard_n,
                "rate": round(hard_supported / hard_n, 4) if hard_n else None},
            "hardcase_trigger": hard_n > 0 and hard_supported / hard_n > THRESHOLDS["hardcase_supported_max"],
            "minority_labeled": minority,
            "minority_threshold_met": minority >= THRESHOLDS["minority_min"],
        }

    unlabeled = list(score["unlabeled_ids"])
    primary = "A_v2"
    hard = judges[primary]["hardcase_supported"]
    total_hard = hard["n"]
    known_hard_supported = hard["count"]
    known_hard_n = total_hard
    hard_all_supported_floor = known_hard_supported / total_hard if total_hard else 0.0
    coverage = {
        "n_layer": score["n_layer"],
        "scored": score["scored_n"],
        "unlabeled": len(unlabeled),
        "unlabeled_ids": unlabeled,
        "complete": score["scored_n"] == score["n_layer"],
    }
    minority_total_possible = (
        score["gold_distribution_scored"]["partial"]
        + score["gold_distribution_scored"]["unsupported"]
        + len(unlabeled)
    )
    structural = {
        "hardcase_known_supported_rate": round(known_hard_supported / known_hard_n, 4)
        if known_hard_n else None,
        "hardcase_all31_supported_floor": round(hard_all_supported_floor, 4),
        "hardcase_trigger_known": (
            known_hard_n > 0
            and known_hard_supported / known_hard_n > THRESHOLDS["hardcase_supported_max"]),
        "hardcase_trigger_floor": hard_all_supported_floor > THRESHOLDS["hardcase_supported_max"],
        "minority_total_possible": minority_total_possible,
        "minority_total_possible_met": minority_total_possible >= THRESHOLDS["minority_min"],
        "hardcase_supported_count": known_hard_supported,
        "hardcase_n": known_hard_n,
    }

    overall = "PROBE_ONLY"
    reasons = []
    if structural["hardcase_trigger_known"]:
        reasons.append(
            f"hardcase supported {known_hard_supported}/{known_hard_n}="
            f"{known_hard_supported / known_hard_n:.1%} > 20% pre-registered threshold")
    if structural["hardcase_trigger_floor"]:
        reasons.append(
            f"hardcase all-31 supported floor {known_hard_supported}/{total_hard}="
            f"{hard_all_supported_floor:.1%} > 20%")
    if not coverage["complete"]:
        reasons.append(
            f"N gold incomplete: {len(unlabeled)}/{score['n_layer']} fresh hardcases unlabeled")
    if not structural["minority_total_possible_met"]:
        reasons.append(
            f"N minority {minority_total_possible} < 20 pre-registered minimum")
    if judges[primary]["metric_failures"]:
        reasons.append("A_v2 metric failures: " + ", ".join(judges[primary]["metric_failures"]))

    report = {
        "schema": "p3c-heldout-v3.2-gate-eval-v1",
        "mode": "mechanical application of pre-registered gate_policy_proposal.md",
        "primary_judge": primary,
        "overall_status": overall,
        "reasons": reasons,
        "thresholds": THRESHOLDS,
        "v_layer": v_checks,
        "coverage": coverage,
        "structural": structural,
        "judges": judges,
        "note": (
            "PROBE_ONLY is structural: the reused hardcase labels already exceed the "
            "20% supported ceiling, so no judge score can turn this packet into a gate "
            "pass. The 7 fresh labels are now in, but they add one supported hardcase, "
            "leaving 13/31 supported and only 19 minority labels."),
    }
    (PROBE_DIR / "gate_eval_v32.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    lines = [
        "# P3c v3.2 - Gate Evaluation",
        "",
        f"**Overall: `{overall}`** (primary judge: {primary})",
        "",
        "Reasons:",
        "",
    ]
    lines += [f"- {r}" for r in reasons]
    lines += ["", "## V layer", "",
              "| Check | Value | Threshold | Pass |", "|---|---:|---:|---|"]
    for name, chk in v_checks.items():
        lines.append(f"| {name} | {chk['value']} | {chk['threshold']} | {chk['pass']} |")
    lines += ["", "## N layer", "",
              "| Judge | Supported specificity | Partial recall | Unsupported recall | Balanced acc | Unclear |",
              "|---|---:|---:|---:|---:|---:|"]
    for side, block in judges.items():
        c = block["checks"]
        lines.append(
            f"| {side} | {c['supported_specificity']['value']} | {c['partial_recall']['value']} | "
            f"{c['unsupported_recall']['value']} | {c['balanced_accuracy']['value']} | "
            f"{c['unclear_rate']['value']} |")
    lines += ["", "## Coverage and structural trigger", "",
              f"- N labeled: {coverage['scored']}/{coverage['n_layer']} "
              f"(unlabeled: {', '.join(coverage['unlabeled_ids']) or 'none'})",
              f"- Hardcase supported: {structural['hardcase_known_supported_rate']:.1%} "
              f"({structural['hardcase_supported_count']}/{structural['hardcase_n']})",
              f"- Hardcase all-31 supported floor: {structural['hardcase_all31_supported_floor']:.1%} "
              f"({structural['hardcase_supported_count']}/{total_hard})",
              f"- N minority: {structural['minority_total_possible']} (threshold 20)",
              "",
              "**A_v2 metric failures:** " + ", ".join(judges[primary]["metric_failures"]),
              "",
              "The hardcase ceiling is the binding failure; A_v2's remaining metric "
              "failures on the full 60 labels: " + ", ".join(judges[primary]["metric_failures"]) + ".",
              ""]
    (PROBE_DIR / "gate_eval_v32.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({"overall": overall, "reasons": reasons,
                      "a_v2_failures": judges[primary]["metric_failures"],
                      "hardcase_rate": structural["hardcase_known_supported_rate"]},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

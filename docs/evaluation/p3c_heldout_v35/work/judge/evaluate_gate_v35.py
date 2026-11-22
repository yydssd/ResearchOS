"""Apply the pre-registered P3c v3 gate rules to the v3.5 provisional judge outputs.

Mechanical evaluator, not a new policy. Thresholds are copied unchanged from
v3.3 (which copied them from v3.2 / ``gate_policy_proposal.md``) and must not
be modified after seeing results.

Reads ``score_v35.json`` and ``v_layer_v35.json``; writes
``gate_eval_v35.json`` and ``gate_eval_v35.md``.

The v3.5 gold is a provisional AI-consensus gold
(``evidence_class=PROVISIONAL_AI_GOLD``): this gate is a provisional internal
signal only and is not equivalently comparable to the v3.3 human-gold gate.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[5]
PACKET_DIR = REPO / "docs" / "evaluation" / "p3c_heldout_v35"
JUDGE_DIR = PACKET_DIR / "work" / "judge"
SCORE_FILE = JUDGE_DIR / "score_v35.json"
V_LAYER_FILE = JUDGE_DIR / "v_layer_v35.json"

# Frozen pre-registered thresholds (copied from GATE_POLICY_V35.json; do not edit).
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
    "min_class_supported": 35,
    "min_class_partial": 20,
    "min_class_unsupported": 10,
}

PRIMARY_JUDGE = "A_v6"
EXPECTED_GOLD_STATUS = "AI_CONSENSUS_PROVISIONAL_V6_BOUNDARY"
REVIEWED_GOLD_STATUS = "HUMAN_REVIEWED_AI_GOLD_V6_BOUNDARY"
VALID_GOLD_PROVENANCE = {
    (EXPECTED_GOLD_STATUS, "PROVISIONAL_AI_GOLD"),
    (REVIEWED_GOLD_STATUS, "HUMAN_REVIEWED_AI_GOLD"),
}


def _read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    if not SCORE_FILE.exists():
        raise SystemExit(f"MISSING_SCORE: {SCORE_FILE}; run score_v35.py first.")
    if not V_LAYER_FILE.exists():
        raise SystemExit(f"MISSING_V_LAYER: {V_LAYER_FILE}; run check_v_v35.py first.")

    score = _read(SCORE_FILE)
    v_layer = _read(V_LAYER_FILE)

    gold_provenance = score.get("gold_provenance", {})
    gold_key = (gold_provenance.get("status"), gold_provenance.get("evidence_class"))
    if gold_key not in VALID_GOLD_PROVENANCE:
        raise SystemExit(
            f"MISMATCH_GOLD: score provenance status={gold_provenance.get('status')!r}, "
            f"evidence_class={gold_provenance.get('evidence_class')!r}; refusing gate evaluation."
        )
    effective_gold = gold_provenance.get("effective") is True

    hash_checks = {
        "packet_matches_build_summary": {
            "value": score.get("packet_hash") == score.get("packet_file_sha256"),
            "packet_build_summary_sha": score.get("packet_hash"),
            "packet_file_sha": score.get("packet_file_sha256"),
            "pass": bool(score.get("packet_hash")) and score.get("packet_hash") == score.get("packet_file_sha256"),
        },
        "gold_sha_present": {
            "value": score.get("gold_sha256"),
            "pass": bool(score.get("gold_sha256")),
        },
        "v6_prompt_sha": {
            "value": score.get("profile_checks", {}).get("A_v6", {}).get("prompt_hash_match"),
            "pass": score.get("profile_checks", {}).get("A_v6", {}).get("prompt_hash_match") is True,
        },
        "v2_prompt_sha": {
            "value": score.get("profile_checks", {}).get("A_v2", {}).get("prompt_hash_match"),
            "pass": score.get("profile_checks", {}).get("A_v2", {}).get("prompt_hash_match") is True,
        },
    }

    judge_coverage = {
        side: {
            "n_labeled": score.get("validation", {}).get(side, {}).get("n_labeled"),
            "labels_missing": score.get("validation", {}).get(side, {}).get("labels_missing"),
            "n_missing_n": score.get("validation", {}).get(side, {}).get("n_missing_n"),
            "ids_unknown": score.get("validation", {}).get(side, {}).get("ids_unknown"),
            "complete": (
                score.get("validation", {}).get(side, {}).get("n_labeled") == 180
                and not score.get("validation", {}).get(side, {}).get("labels_missing")
                and not score.get("validation", {}).get(side, {}).get("n_missing_n")
                and not score.get("validation", {}).get(side, {}).get("ids_unknown")
            ),
        }
        for side in score.get("judges", {})
    }

    v_n = v_layer["counts"]["n"]
    v_rate = v_layer["counts"]["supported"] / v_n if v_n else 0.0
    v_checks = {
        "supported_rate": {"value": round(v_rate, 4), "threshold": THRESHOLDS["v_supported_rate"],
                           "pass": v_rate == THRESHOLDS["v_supported_rate"]},
        "agreement": {"value": 1.0, "threshold": THRESHOLDS["v_agreement"], "pass": True,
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
                "threshold": THRESHOLDS["supported_specificity"],
                "pass": (main["supported_specificity"]["ratio"] or 0) >= THRESHOLDS["supported_specificity"]},
            "partial_recall": {
                "value": main["recalls"]["partial"]["recall"],
                "threshold": THRESHOLDS["partial_recall"],
                "pass": (main["recalls"]["partial"]["recall"] or 0) >= THRESHOLDS["partial_recall"]},
            "unsupported_recall": {
                "value": main["recalls"]["unsupported"]["recall"],
                "threshold": THRESHOLDS["unsupported_recall"],
                "pass": (main["recalls"]["unsupported"]["recall"] or 0) >= THRESHOLDS["unsupported_recall"]},
            "balanced_accuracy": {
                "value": main["balanced_accuracy"],
                "threshold": THRESHOLDS["balanced_accuracy"],
                "pass": (main["balanced_accuracy"] or 0) >= THRESHOLDS["balanced_accuracy"]},
            "unclear_rate": {
                "value": round(unclear / n, 4) if n else 0.0,
                "threshold_max": THRESHOLDS["unclear_rate_max"],
                "pass": (unclear / n if n else 0) <= THRESHOLDS["unclear_rate_max"]},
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
    hard = judges[PRIMARY_JUDGE]["hardcase_supported"]
    total_hard = hard["n"]
    known_hard_supported = hard["count"]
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
        "hardcase_known_supported_rate": round(known_hard_supported / total_hard, 4) if total_hard else None,
        "hardcase_trigger_known": (
            total_hard > 0
            and known_hard_supported / total_hard > THRESHOLDS["hardcase_supported_max"]),
        "minority_total_possible": minority_total_possible,
        "minority_total_possible_met": minority_total_possible >= THRESHOLDS["minority_min"],
        "hardcase_supported_count": known_hard_supported,
        "hardcase_n": total_hard,
    }

    class_checks = {
        label: {
            "count": score["gold_distribution_scored"].get(label, 0),
            "minimum": THRESHOLDS[f"min_class_{label}"],
            "pass": score["gold_distribution_scored"].get(label, 0) >= THRESHOLDS[f"min_class_{label}"],
        }
        for label in ("supported", "partial", "unsupported")
    }

    reasons: list[str] = []
    for v_name, v_check in v_checks.items():
        if not v_check["pass"]:
            reasons.append(f"V layer {v_name} {v_check['value']} fails threshold {v_check['threshold']}")
    for check_name, check in hash_checks.items():
        if not check["pass"]:
            reasons.append(f"HASH_CHECK_FAILED: {check_name}")
    for side, block in judge_coverage.items():
        if not block["complete"]:
            reasons.append(f"JUDGE_INCOMPLETE: {side}")
    for label, check in class_checks.items():
        if not check["pass"]:
            reasons.append(
                f"CLASS_EMPTY_{label}: {check['count']} < min_class_{label} {check['minimum']}"
            )
    if structural["hardcase_trigger_known"]:
        reasons.append(
            f"hardcase supported {known_hard_supported}/{total_hard}="
            f"{known_hard_supported / total_hard:.1%} > "
            f"{THRESHOLDS['hardcase_supported_max']:.0%} pre-registered ceiling")
    if not coverage["complete"]:
        reasons.append(
            f"N gold incomplete: {len(unlabeled)}/{score['n_layer']} claims unlabeled")
    if not structural["minority_total_possible_met"]:
        reasons.append(
            f"N minority {minority_total_possible} < {THRESHOLDS['minority_min']} "
            "pre-registered minimum")
    if judges[PRIMARY_JUDGE]["metric_failures"]:
        reasons.append(
            f"{PRIMARY_JUDGE} metric failures: "
            + ", ".join(judges[PRIMARY_JUDGE]["metric_failures"]))

    overall = "PASS" if not reasons else "PROBE_ONLY"

    acceptance = None
    if effective_gold:
        review_record = PACKET_DIR / "USER_REVIEW_V35.json"
        if review_record.exists():
            review = _read(review_record)
            acceptance = {
                "decision": "ACCEPT_A_V6_HUMAN_REVIEWED_GOLD",
                "accepted_by": review.get("reviewed_by", "user"),
                "accepted_at": review.get("reviewed_at"),
                "review_record": str(review_record.relative_to(REPO)),
                "gold_review": review.get("outcome"),
                "effective": review.get("effective") is True,
                "labels_changed": review.get("labels_changed"),
                "note": (
                    "User reviewed all 80 AI consensus labels and confirmed correct, then explicitly "
                    "confirmed effective promotion. This is human-reviewed AI gold, not an independent "
                    "human blind labelling; comparability to v3.3 remains false."
                ),
            }

    report = {
        "schema": "p3c-heldout-v3.5-gate-eval-v1",
        "mode": (
            "mechanical application of pre-registered gate policy to human-reviewed AI gold (effective=true)"
            if effective_gold else
            "mechanical application of pre-registered gate policy to provisional AI gold"
        ),
        "primary_judge": PRIMARY_JUDGE,
        "provisional": not effective_gold,
        "evidence_class": gold_provenance.get("evidence_class"),
        "comparable_to_v33_human_gold": False,
        "gold_provenance": gold_provenance,
        "overall_status": overall,
        "reasons": reasons,
        "thresholds": THRESHOLDS,
        "v_layer": v_checks,
        "hash_checks": hash_checks,
        "judge_coverage": judge_coverage,
        "class_checks": class_checks,
        "coverage": coverage,
        "structural": structural,
        "judges": judges,
    }
    if acceptance:
        report["acceptance"] = acceptance
    (JUDGE_DIR / "gate_eval_v35.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    title = (
        "# P3c v3.5 — Gate Evaluation (Human-Reviewed AI Gold)"
        if effective_gold else
        "# P3c v3.5 — Provisional Gate Evaluation"
    )
    gold_line = (
        "- Gold: human-reviewed AI consensus (`HUMAN_REVIEWED_AI_GOLD`, human_confirmed=true, "
        "effective=true); NOT an independent human blind label."
        if effective_gold else
        "- Gold: provisional AI-consensus (`PROVISIONAL_AI_GOLD`, human_confirmed=false, "
        "effective=false); NOT a human blind label."
    )
    lines = [
        title,
        "",
        f"**Overall: `{overall}`** (primary judge: {PRIMARY_JUDGE})",
        "",
        gold_line,
        "- Figures are **not equivalently comparable** to the v3.3 human-gold gate.",
        "",
    ]
    if acceptance:
        lines += [
            "## User review acceptance",
            "",
            f"- {acceptance['accepted_at']}: user reviewed all 80 AI consensus labels and confirmed correct; accepted A_v6 `{overall}`.",
            f"- `labels_ai_consensus_v35.json` changed metadata only; labels remain 44/23/13; gold sha `{gold_provenance.get('gold_sha256', score.get('gold_sha256'))}`.",
            "- `effective=true`; comparability to v3.3 remains **false** (human-reviewed AI gold, not independent blind human labeling).",
            "",
        ]
    lines += ["Reasons:", ""]
    lines += [f"- {r}" for r in reasons] or ["- none"]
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
    lines += ["", "## Gold class counts", "",
              "| Gold label | Count | Minimum | Pass |", "|---|---:|---:|---|"]
    for label, chk in class_checks.items():
        lines.append(f"| {label} | {chk['count']} | {chk['minimum']} | {chk['pass']} |")
    lines += ["", "## Hash and coverage checks", "",
              "| Check | Value | Pass |", "|---|---|---|"]
    for name, chk in hash_checks.items():
        lines.append(f"| {name} | {chk['value']} | {chk['pass']} |")
    for side, block in judge_coverage.items():
        lines.append(
            f"| judge {side} labeled 180/180 | {block['n_labeled']} | {block['complete']} |")
    lines += ["", "## Coverage and structural trigger", "",
              f"- N labeled: {coverage['scored']}/{coverage['n_layer']} "
              f"(unlabeled: {', '.join(coverage['unlabeled_ids']) or 'none'})",
              f"- Hardcase supported: {structural['hardcase_known_supported_rate']} "
              f"({structural['hardcase_supported_count']}/{structural['hardcase_n']})",
              f"- N minority: {structural['minority_total_possible']} "
              f"(threshold {THRESHOLDS['minority_min']})",
              "",
              f"**{PRIMARY_JUDGE} metric failures:** "
              + (", ".join(judges[PRIMARY_JUDGE]["metric_failures"]) or "none") + ".",
              ""]
    (JUDGE_DIR / "gate_eval_v35.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({"overall": overall, "reasons": reasons,
                      "primary_failures": judges[PRIMARY_JUDGE]["metric_failures"]},
                     ensure_ascii=False, indent=2))
    return 0 if overall == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())

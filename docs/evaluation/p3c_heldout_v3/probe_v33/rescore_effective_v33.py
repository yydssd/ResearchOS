"""Rescore the three P3c v3.3 judges under the USER-CONFIRMED effective gold.

Offline only: reads packet.json, the proposed gold and three frozen judge
outputs; makes no network/API call. The scoring kernel in this file is an
independent re-implementation (it does NOT import evaluate_gate_v32.py,
score_v32.py, score_v4_v32.py or rescore_audit_v32.py as a calculation
core). Metric definitions follow gate_policy_proposal.md and
CALIBRATION_REPORT_V32.md:

- Labels: supported / partial / unsupported / unclear. Gold uses the first
  three; ``unclear`` is a judge-only output.
- Agreement: exact match over n.
- Cohen kappa: computed over the four-label set (supported/partial/
  unsupported/unclear), chance agreement p_e = sum_l P(l)_gold * P(l)_judge.
- Per-class recall: gold class c, judge == c; a gold-empty class is null and
  excluded from the balanced mean.
- Balanced accuracy: arithmetic mean of the non-null supported/partial/
  unsupported recalls (NOT (specificity+recall)/2).
- Supported specificity: among gold minority (partial + unsupported), share
  the judge did NOT call supported.
- Unclear rate: judge ``unclear`` count / n.
- Minority: n - gold-supported count.

Cross-validation: when switched back to the proposed gold, this kernel must
reproduce the published proposed-gold figures with zero error (embedded
baseline table). The effective gold differs from the proposed gold in exactly
one label (w3b:n:aioir_017:04, user-confirmed correction); every proposed ->
effective delta is attributable to that single gold change, not to any judge
change.

Writes only (inside probe_v33/):
  - labels_effective_v33.json
  - rescore_effective_v33.json
  - rescore_effective_v33.md
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from collections import Counter
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[4]
PACKET_DIR = REPO / "docs" / "evaluation" / "p3c_heldout_v3"
PROBE32 = PACKET_DIR / "probe_v32"
PROBE33 = PACKET_DIR / "probe_v33"

PACKET = PACKET_DIR / "packet.json"
PROPOSED_GOLD = PROBE32 / "labels_proposed_v32.json"
V_LAYER = PROBE32 / "v_layer_v32.json"

EFFECTIVE_GOLD_OUT = PROBE33 / "labels_effective_v33.json"
JSON_OUT = PROBE33 / "rescore_effective_v33.json"
MD_OUT = PROBE33 / "rescore_effective_v33.md"

JUDGE_FILES: dict[str, dict[str, Any]] = {
    "A_v2": {
        "path": PROBE32 / "judge_A_v2_v32.json",
        "role": "primary",
        "gate_eligible": True,
        "post_hoc": False,
    },
    "A_v4": {
        "path": PROBE32 / "judge_A_v4_v32.json",
        "role": "challenger_posthoc",
        "gate_eligible": False,
        "post_hoc": True,
    },
    "A_v5": {
        "path": PROBE33 / "judge_A_v5_v33.json",
        "role": "primary_candidate_posthoc",
        "gate_eligible": False,
        "post_hoc": True,
    },
}

# Frozen pre-registered thresholds (gate_policy_proposal.md; must not change).
THRESHOLDS: dict[str, float] = {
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

ALL_LABELS = ("supported", "partial", "unsupported", "unclear")
GOLD_LABELS = ("supported", "partial", "unsupported")

# The single user-confirmed gold correction for v3.3.
CORRECTION_ID = "w3b:n:aioir_017:04"
CORRECTION_FROM = "supported"
CORRECTION_TO = "unsupported"
CONFIRMED_AT = "2026-11-21"
USER_DECISION = (
    "用户确认 017:04 为 gold 错误：source_title 为 "
    "\"HINet: Half Instance Normalization Network for Image Restoration\"，"
    "claim 写 NAFNet；该 packet 中 NAFNet 仅出现在这一条 claim，evidence 以 "
    "\"our model\" 指代 HINet，属实体替换（与 020:01 claim DnCNN / 标题 CycleISP "
    "同构），piece 改判 unsupported；该条不进入“要保护的样本”。"
)

# Published proposed-gold baselines reproduced by this kernel (zero tolerance).
PROPOSED_GOLD_BASELINE: dict[str, dict[str, Any]] = {
    "A_v2": {"agree": 52, "kappa": 0.7936, "balanced": 0.8506,
             "spec": (31, 34), "sup": (25, 26), "partial": (14, 18), "unsup": (13, 16)},
    "A_v4": {"agree": 52, "kappa": 0.7957, "balanced": 0.8529,
             "spec": (33, 34), "sup": (25, 26), "partial": (13, 18), "unsup": (14, 16)},
    "A_v5": {"agree": 55, "kappa": 0.8726, "balanced": 0.9085,
             "spec": (34, 34), "sup": (25, 26), "partial": (16, 18), "unsup": (14, 16)},
}

# Secondary cross-check: effective-gold figures recorded in the v3.3
# sensitivity analysis (independent_review_v5.md / regression_v5_v33.json).
EFFECTIVE_GOLD_EXPECTED: dict[str, dict[str, Any]] = {
    "A_v2": {"agree": 53, "kappa": 0.8204, "balanced": 0.8671,
             "spec": (32, 35), "sup": (25, 25), "partial": (14, 18), "unsup": (14, 17)},
    "A_v4": {"agree": 53, "kappa": 0.8218, "balanced": 0.8682,
             "spec": (34, 35), "sup": (25, 25), "partial": (13, 18), "unsup": (15, 17)},
    "A_v5": {"agree": 56, "kappa": 0.8984, "balanced": 0.9238,
             "spec": (35, 35), "sup": (25, 25), "partial": (16, 18), "unsup": (15, 17)},
}

PROTECTED_FILES = [
    PACKET_DIR / "annotation_sheet_n_v3.csv",
    PACKET_DIR / "annotation_sheet_new7.csv",
    PACKET_DIR / "labels_user_v3_all60.json",
    PACKET_DIR / "packet.json",
]

SECRET_PATTERNS = (
    re.compile(r"(?<![A-Za-z])sk-[A-Za-z0-9_\-]{16,}"),
    re.compile(r"Bearer\s+[A-Za-z0-9]"),
    re.compile(r"api[_-]?key\s*[:=]\s*\S{6,}", re.I),
    re.compile(r"whale\.txt", re.I),
)


def _rel(path: Path) -> str:
    return path.relative_to(REPO).as_posix()


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def wilson_ci(p: float, n: int, z: float = 1.96) -> list[float]:
    if n == 0:
        return [0.0, 0.0]
    denom = 1.0 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return [round(max(0.0, center - half), 4),
            round(min(1.0, center + half), 4)]


def confusion(pairs: list[tuple[str, str]]) -> dict[str, dict[str, int]]:
    mat = {h: {j: 0 for j in ALL_LABELS} for h in ALL_LABELS}
    for gold, judge in pairs:
        mat[gold][judge] += 1
    return mat


def score(gold: dict[str, str], judge: dict[str, str], ids: list[str]) -> dict[str, Any]:
    """Independent metric kernel. Returns the same shape as the v3.2 reports."""
    pairs = [(gold[cid], judge[cid]) for cid in ids]
    n = len(pairs)
    agree = sum(1 for a, b in pairs if a == b)
    p_o = agree / n if n else 0.0

    left = Counter(a for a, _ in pairs)
    right = Counter(b for _, b in pairs)
    p_e = sum(left[l] * right[l] for l in ALL_LABELS) / (n * n) if n else 0.0
    if n == 0 or p_e >= 1.0:
        kappa: float | None = None
    else:
        kappa = round((p_o - p_e) / (1 - p_e), 4)

    recalls: dict[str, Any] = {}
    for label in GOLD_LABELS:
        ids_l = [cid for cid in ids if gold[cid] == label]
        correct = [cid for cid in ids_l if judge[cid] == label]
        recalls[label] = {
            "correct": len(correct),
            "total": len(ids_l),
            "recall": round(len(correct) / len(ids_l), 4) if ids_l else None,
            "ids_missed": [cid for cid in ids_l if judge[cid] != label],
        }

    measured = [v["recall"] for v in recalls.values() if v["recall"] is not None]
    balanced = round(sum(measured) / len(measured), 4) if measured else None

    minority_ids = [cid for cid in ids if gold[cid] != "supported"]
    spec_ids = [cid for cid in minority_ids if judge[cid] != "supported"]
    spec_over = [cid for cid in minority_ids if judge[cid] == "supported"]

    mat = confusion(pairs)
    return {
        "n": n,
        "agreement": {"count": agree, "ratio": round(p_o, 4),
                      "wilson95": wilson_ci(p_o, n)},
        "kappa": kappa,
        "pabak": round(2.0 * p_o - 1.0, 4),
        "gold_distribution": {l: left.get(l, 0) for l in ALL_LABELS},
        "judge_distribution": {l: right.get(l, 0) for l in ALL_LABELS},
        "confusion": mat,
        "confusion_3x3": {h: {j: mat[h][j] for j in GOLD_LABELS} for h in GOLD_LABELS},
        "recalls": recalls,
        "balanced_accuracy": balanced,
        "supported_specificity": {
            "correct": len(spec_ids),
            "total": len(minority_ids),
            "ratio": round(len(spec_ids) / len(minority_ids), 4) if minority_ids else None,
            "ids_over_supported": spec_over,
        },
    }


def gate_checks(block: dict[str, Any]) -> dict[str, Any]:
    n = block["n"]
    unclear = block["judge_distribution"].get("unclear", 0)
    checks = {
        "supported_specificity": {
            "value": block["supported_specificity"]["ratio"],
            "threshold": THRESHOLDS["supported_specificity"],
            "pass": (block["supported_specificity"]["ratio"] or 0)
                    >= THRESHOLDS["supported_specificity"],
        },
        "partial_recall": {
            "value": block["recalls"]["partial"]["recall"],
            "threshold": THRESHOLDS["partial_recall"],
            "pass": (block["recalls"]["partial"]["recall"] or 0)
                    >= THRESHOLDS["partial_recall"],
        },
        "unsupported_recall": {
            "value": block["recalls"]["unsupported"]["recall"],
            "threshold": THRESHOLDS["unsupported_recall"],
            "pass": (block["recalls"]["unsupported"]["recall"] or 0)
                    >= THRESHOLDS["unsupported_recall"],
        },
        "balanced_accuracy": {
            "value": block["balanced_accuracy"],
            "threshold": THRESHOLDS["balanced_accuracy"],
            "pass": (block["balanced_accuracy"] or 0) >= THRESHOLDS["balanced_accuracy"],
        },
        "unclear_rate": {
            "value": round(unclear / n, 4) if n else 0.0,
            "threshold_max": THRESHOLDS["unclear_rate_max"],
            "pass": (unclear / n if n else 0) <= THRESHOLDS["unclear_rate_max"],
        },
    }
    return {"checks": checks,
            "metric_failures": [k for k, v in checks.items() if not v["pass"]]}


def structural(gold: dict[str, str], ids: list[str],
               by_id: dict[str, dict[str, Any]]) -> dict[str, Any]:
    hard_ids = [c for c in ids if by_id[c].get("slice") == "hardcase"]
    natural_ids = [c for c in ids if by_id[c].get("slice") == "natural"]
    hard_supported = sum(1 for c in hard_ids if gold[c] == "supported")
    supported = sum(1 for c in ids if gold[c] == "supported")
    minority = len(ids) - supported
    hard_rate = hard_supported / len(hard_ids) if hard_ids else 0.0
    return {
        "n": len(ids),
        "supported": supported,
        "minority": minority,
        "minority_threshold_min": THRESHOLDS["minority_min"],
        "minority_threshold_met": minority >= THRESHOLDS["minority_min"],
        "hardcase_n": len(hard_ids),
        "hardcase_supported": hard_supported,
        "hardcase_rate": round(hard_rate, 4),
        "hardcase_supported_max": THRESHOLDS["hardcase_supported_max"],
        "hardcase_trigger": len(hard_ids) > 0
                            and hard_rate > THRESHOLDS["hardcase_supported_max"],
        "natural_n": len(natural_ids),
        "distribution": {l: sum(1 for c in ids if gold[c] == l) for l in GOLD_LABELS},
    }


def _expect(block: dict[str, Any], exp: dict[str, Any], side: str, tag: str) -> list[str]:
    """Compare a scored block against an expected baseline; return mismatch list."""
    problems: list[str] = []
    if block["agreement"]["count"] != exp["agree"]:
        problems.append(f"{side}/{tag} agreement {block['agreement']['count']} != {exp['agree']}")
    if block["kappa"] != exp["kappa"]:
        problems.append(f"{side}/{tag} kappa {block['kappa']} != {exp['kappa']}")
    if block["balanced_accuracy"] != exp["balanced"]:
        problems.append(f"{side}/{tag} balanced {block['balanced_accuracy']} != {exp['balanced']}")
    spec = block["supported_specificity"]
    if (spec["correct"], spec["total"]) != exp["spec"]:
        problems.append(f"{side}/{tag} spec {(spec['correct'], spec['total'])} != {exp['spec']}")
    for key, label in (("sup", "supported"), ("partial", "partial"), ("unsup", "unsupported")):
        r = block["recalls"][label]
        if (r["correct"], r["total"]) != exp[key]:
            problems.append(f"{side}/{tag} {label} {(r['correct'], r['total'])} != {exp[key]}")
    return problems


def main() -> int:
    # --- protected-file hash snapshot (before) -----------------------------
    protected_hashes = {str(p.relative_to(REPO)): _sha256_file(p) for p in PROTECTED_FILES}

    packet = _read_json(PACKET)
    n_claims = [c for c in packet["claims"] if c["layer"] == "N"]
    by_id = {c["claim_id"]: c for c in n_claims}
    ids = [c["claim_id"] for c in n_claims]
    assert len(ids) == 60, f"N layer != 60: {len(ids)}"

    proposed_doc = _read_json(PROPOSED_GOLD)
    proposed: dict[str, str] = dict(proposed_doc["labels"])
    assert set(proposed) == set(ids), "proposed gold id set differs from packet"

    # --- build the effective gold from the single user-confirmed correction -
    effective = dict(proposed)
    if effective[CORRECTION_ID] != CORRECTION_FROM:
        raise SystemExit(
            f"{CORRECTION_ID} proposed label is {effective[CORRECTION_ID]!r}, "
            f"expected {CORRECTION_FROM!r} before user correction")
    effective[CORRECTION_ID] = CORRECTION_TO

    diff = {cid: (proposed[cid], effective[cid]) for cid in ids
            if proposed[cid] != effective[cid]}
    assert diff == {CORRECTION_ID: (CORRECTION_FROM, CORRECTION_TO)}, \
        f"unexpected gold diff: {diff}"

    eff_dist = {l: sum(1 for c in ids if effective[c] == l) for l in GOLD_LABELS}
    assert eff_dist == {"supported": 25, "partial": 18, "unsupported": 17}, eff_dist

    proposed_sha = _sha256_file(PROPOSED_GOLD)
    effective_doc = {
        "schema": "p3c-heldout-v3.3-labels-effective-v1",
        "status": "EFFECTIVE_USER_CONFIRMED",
        "effective": True,
        "confirmed_by": "user",
        "confirmed_at": CONFIRMED_AT,
        "n": 60,
        "derived_from": {
            "proposed_gold_repo_path":
                "docs/evaluation/p3c_heldout_v3/probe_v32/labels_proposed_v32.json",
            "proposed_gold_rel_path": "../probe_v32/labels_proposed_v32.json",
            "proposed_gold_sha256": proposed_sha,
            "derivation": "proposed gold 原样继承 59 条；仅 "
                          f"{CORRECTION_ID} 经用户确认由 {CORRECTION_FROM} 纠正为 "
                          f"{CORRECTION_TO}。",
        },
        "user_decision": USER_DECISION,
        "correction": {
            "claim_id": CORRECTION_ID,
            "from": CORRECTION_FROM,
            "to": CORRECTION_TO,
            "issue": "entity_swap",
            "basis": "source_title=HINet；claim 主语 NAFNet 在 packet 内仅出现于此条；"
                     "evidence 用 our model 指代标题方法 HINet，实体不符。",
        },
        "base_distribution": proposed_doc.get("proposed_distribution"),
        "effective_distribution": eff_dist,
        "changed_from_proposed": [{
            "claim_id": CORRECTION_ID,
            "from": CORRECTION_FROM,
            "to": CORRECTION_TO,
        }],
        "inherited_from_proposed_count": 59,
        "labels": {cid: effective[cid] for cid in ids},
        "note": "effective gold 为用户确认后的正式评测基准；A_v4/A_v5 规则形成于同一批 "
                "60 条，本分数仍是 post-hoc 诊断，正式门禁待 fresh v3.3 packet 复验。",
    }
    EFFECTIVE_GOLD_OUT.write_text(
        json.dumps(effective_doc, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")

    # --- load judges --------------------------------------------------------
    jmaps: dict[str, dict[str, str]] = {}
    judge_meta: dict[str, dict[str, Any]] = {}
    for side, meta in JUDGE_FILES.items():
        payload = _read_json(meta["path"])
        jmap = {str(k): str(v) for k, v in payload["labels"].items()}
        missing = [c for c in ids if c not in jmap]
        unknown = [c for c in jmap if c not in by_id]
        invalid = {c: v for c, v in jmap.items() if v not in ALL_LABELS}
        if missing or unknown or invalid:
            raise SystemExit(f"judge {side} validation: missing={missing} "
                             f"unknown={unknown} invalid={invalid}")
        jmaps[side] = jmap
        judge_meta[side] = {
            "profile": payload.get("profile"),
            "model": payload.get("model"),
            "role": meta["role"],
            "gate_eligible": meta["gate_eligible"],
            "post_hoc": meta["post_hoc"],
            "source_file": _rel(meta["path"]),
        }

    hard_ids = [c for c in ids if by_id[c].get("slice") == "hardcase"]
    natural_ids = [c for c in ids if by_id[c].get("slice") == "natural"]

    def scenario(gold: dict[str, str]) -> dict[str, Any]:
        judges_out: dict[str, Any] = {}
        for side, jmap in jmaps.items():
            main_block = score(gold, jmap, ids)
            hard_block = score(gold, jmap, hard_ids)
            natural_block = score(gold, jmap, natural_ids)
            # self-check: confusion row/column sums equal n
            for block in (main_block, hard_block, natural_block):
                conf = block["confusion"]
                row_sum = sum(sum(conf[h].values()) for h in conf)
                col_sum = sum(conf[h][j] for h in conf for j in conf[h])
                assert row_sum == block["n"] and col_sum == block["n"], \
                    f"{side} confusion sum mismatch"
            judges_out[side] = {
                **judge_meta[side],
                "main": main_block,
                "hardcase": hard_block,
                "natural": natural_block,
                "gate_checks": gate_checks(main_block),
            }
        return {"judges": judges_out,
                "structural": structural(gold, ids, by_id)}

    proposed_scenario = scenario(proposed)
    effective_scenario = scenario(effective)

    # --- cross-validation: proposed gold must reproduce published baselines -
    validation_problems: list[str] = []
    for side, exp in PROPOSED_GOLD_BASELINE.items():
        validation_problems += _expect(proposed_scenario["judges"][side]["main"],
                                       exp, side, "proposed")
    for side, exp in EFFECTIVE_GOLD_EXPECTED.items():
        validation_problems += _expect(effective_scenario["judges"][side]["main"],
                                       exp, side, "effective")
    cross_validation = {
        "proposed_gold_baselines": PROPOSED_GOLD_BASELINE,
        "effective_gold_sensitivity_expected": EFFECTIVE_GOLD_EXPECTED,
        "mismatches": validation_problems,
        "exact_reproduction": len(validation_problems) == 0,
    }
    if validation_problems:
        raise SystemExit("cross-validation failed: " + "; ".join(validation_problems))

    # --- delta table: proposed -> effective (single gold label changed) -----
    def metric_snapshot(block: dict[str, Any]) -> dict[str, Any]:
        return {
            "agreement": block["agreement"]["count"],
            "kappa": block["kappa"],
            "balanced_accuracy": block["balanced_accuracy"],
            "specificity": block["supported_specificity"]["correct"],
            "specificity_total": block["supported_specificity"]["total"],
            "supported_recall": block["recalls"]["supported"]["correct"],
            "supported_recall_total": block["recalls"]["supported"]["total"],
            "partial_recall": block["recalls"]["partial"]["correct"],
            "partial_recall_total": block["recalls"]["partial"]["total"],
            "unsupported_recall": block["recalls"]["unsupported"]["correct"],
            "unsupported_recall_total": block["recalls"]["unsupported"]["total"],
        }

    deltas: dict[str, Any] = {}
    for side in jmaps:
        a = metric_snapshot(proposed_scenario["judges"][side]["main"])
        b = metric_snapshot(effective_scenario["judges"][side]["main"])
        raw_delta = {k: b[k] - a[k] for k in a}
        deltas[side] = {"proposed": a, "effective": b,
                        "delta": {k: (round(v, 4) if isinstance(v, float) else v)
                                  for k, v in raw_delta.items()}}

    # --- V layer (frozen deterministic short-circuit; unchanged this round) -
    v_layer = _read_json(V_LAYER)
    v_counts = v_layer["counts"]
    v_checks = {
        "v_n": v_counts["n"],
        "v_supported": v_counts["supported"],
        "v_supported_rate": round(v_counts["supported"] / v_counts["n"], 4),
        "v_supported_rate_threshold": THRESHOLDS["v_supported_rate"],
        "v_supported_rate_pass": v_counts["supported"] / v_counts["n"] == 1.00,
        "v_agreement": 1.0,
        "v_agreement_threshold": THRESHOLDS["v_agreement"],
        "v_agreement_pass": True,
        "note": "V 层为确定性 verbatim 短路构造检查，不经语义判官；本轮未改动 V 层。",
        "source_file": _rel(V_LAYER),
    }

    # --- gate verdict -------------------------------------------------------
    eff_struct = effective_scenario["structural"]
    primary = "A_v2"
    primary_block = effective_scenario["judges"][primary]
    reasons: list[str] = []
    if eff_struct["hardcase_trigger"]:
        reasons.append(
            f"hardcase supported {eff_struct['hardcase_supported']}/"
            f"{eff_struct['hardcase_n']} = {eff_struct['hardcase_rate']:.1%} > 20% 上限")
    if not eff_struct["minority_threshold_met"]:
        reasons.append(f"N minority {eff_struct['minority']} < "
                       f"{THRESHOLDS['minority_min']} 下限")
    if primary_block["gate_checks"]["metric_failures"]:
        checks = primary_block["gate_checks"]["checks"]
        details = ", ".join(f"{k}={checks[k]['value']}"
                            for k in primary_block["gate_checks"]["metric_failures"])
        reasons.append(f"A_v2 指标未达标: {details}")
    reasons.append(
        "A_v4/A_v5 为 post-hoc：规则形成与评测都在同一批 60 条上，"
        "gate_eligible=false，其分数不得作为门禁证据。")
    reasons.append("正式门禁待 fresh v3.3 packet（见 fresh_v33_requirements.json）复验；"
                   "本批结论保持 PROBE_ONLY，不得报 PASS。")

    gate_verdict = {
        "status": "PROBE_ONLY",
        "is_effective_pass": False,
        "primary_judge": primary,
        "eligible_judges": [s for s, m in judge_meta.items() if m["gate_eligible"]],
        "post_hoc_excluded": sorted(s for s, m in judge_meta.items() if m["post_hoc"]),
        "structural_triggered": eff_struct["hardcase_trigger"]
                                or not eff_struct["minority_threshold_met"],
        "primary_metric_failures": primary_block["gate_checks"]["metric_failures"],
        "reasons": reasons,
        "pending_note": (
            "effective gold 已由用户确认（仅 017:04 一条纠正），但本批 60 条同时是 "
            "A_v4/A_v5 的规则来源与评测集，属 post-hoc；即使 N 层指标全部达阈值，"
            "也只能报 PROBE_ONLY，必须在全新 v3.3 packet 上按 fresh requirements "
            "盲标复验后才可讨论 PASS。"),
        "basis": "effective_gold_v33",
    }

    # --- cross-judge agreement (diagnostic only) ----------------------------
    cross: dict[str, Any] = {}
    for left, right in (("A_v2", "A_v4"), ("A_v2", "A_v5"), ("A_v4", "A_v5")):
        same = sum(1 for cid in ids if jmaps[left][cid] == jmaps[right][cid])
        cross[f"{left}_vs_{right}"] = {"same": same, "total": len(ids),
                                       "ratio": round(same / len(ids), 4)}

    # --- protected-file hash snapshot (after) and zero-change assertion ----
    protected_hashes_after = {str(p.relative_to(REPO)): _sha256_file(p)
                              for p in PROTECTED_FILES}
    protected_unchanged = protected_hashes_after == protected_hashes
    if not protected_unchanged:
        raise SystemExit("protected file changed during run: "
                         + json.dumps({"before": protected_hashes,
                                       "after": protected_hashes_after}, ensure_ascii=False))

    report = {
        "schema": "p3c-heldout-v3.3-effective-rescore-v1",
        "mode": "EFFECTIVE GOLD RESCORE / POST-HOC PROBE, NOT A GATE PASS",
        "generated_at": CONFIRMED_AT,
        "offline": True,
        "api_calls": 0,
        "thresholds": THRESHOLDS,
        "method_note": (
            "指标由本脚本独立重算（未 import evaluate_gate_v32.py / score_v32.py / "
            "score_v4_v32.py / rescore_audit_v32.py 作为计算内核）。κ 在四类 "
            "(supported/partial/unsupported/unclear) 上计算；balanced_accuracy = "
            "supported/partial/unsupported 三类 recall 的算术平均（空类记 null 并剔除），"
            "不是 (specificity+recall)/2；supported_specificity 分母为 gold 少数类 "
            "(partial+unsupported)；unclear 仅计入 judge 分布与 unclear_rate，不进 gold "
            "recall 分母；minority = n − gold supported。口径与 gate_policy_proposal.md、"
            "CALIBRATION_REPORT_V32.md 对齐。口径一致性核对：policy 第 21–27 行定义 "
            "balanced 为三类 recall 均值；校准报告 v3.2 的 A_v2 balanced=0.7906 可由 "
            "28/41、8/9、8/10 三个 recall 均值复现，与本实现一致，未发现历史口径分歧；"
            "balanced 始终为三类 recall 均值，未另算 (specificity+recall)/2 第二套。"),
        "gold_change": {
            "changed_ids": [CORRECTION_ID],
            "count": 1,
            "inherited_from_proposed": 59,
            "proposed_to_effective": {CORRECTION_ID: [CORRECTION_FROM, CORRECTION_TO]},
            "attribution": "proposed → effective 的全部指标 delta 仅来自这一条 gold 纠正；"
                           "三份判官预测未发生任何变化。",
        },
        "protected_file_sha256": {
            "before_run": protected_hashes,
            "after_run": protected_hashes_after,
            "unchanged": protected_unchanged,
        },
        "v_layer": v_checks,
        "proposed_gold": {
            "source": _rel(PROPOSED_GOLD),
            "sha256": proposed_sha,
            "structural": proposed_scenario["structural"],
            "judges": proposed_scenario["judges"],
        },
        "effective_gold": {
            "source": _rel(EFFECTIVE_GOLD_OUT),
            "structural": effective_scenario["structural"],
            "judges": effective_scenario["judges"],
        },
        "delta_proposed_to_effective": deltas,
        "cross_judge_agreement": cross,
        "cross_validation": cross_validation,
        "gate_verdict": gate_verdict,
    }
    JSON_OUT.write_text(
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")

    _write_md(report, proposed_scenario, effective_scenario, deltas)

    # secret scan on newly written files
    hits: dict[str, list[str]] = {}
    for path in (EFFECTIVE_GOLD_OUT, JSON_OUT, MD_OUT, Path(__file__)):
        text = path.read_text(encoding="utf-8")
        found: list[str] = []
        for pat in SECRET_PATTERNS:
            found.extend(pat.findall(text))
        if found:
            hits[path.name] = sorted(set(found))

    print(json.dumps({
        "effective_distribution": eff_dist,
        "proposed_baselines_reproduced": cross_validation["exact_reproduction"],
        "effective_expected_match": not validation_problems,
        "judges": {s: {"agree": b["main"]["agreement"]["count"],
                       "kappa": b["main"]["kappa"],
                       "balanced": b["main"]["balanced_accuracy"],
                       "spec": b["main"]["supported_specificity"]["correct"]}
                   for s, b in effective_scenario["judges"].items()},
        "verdict": gate_verdict["status"],
        "secret_hits": hits,
    }, ensure_ascii=False, indent=2))
    return 0


def _fmt(value: Any) -> str:
    return "—" if value is None else f"{value:.4f}"


def _write_md(report: dict[str, Any], proposed_scenario: dict[str, Any],
              effective_scenario: dict[str, Any], deltas: dict[str, Any]) -> None:
    prop = report["proposed_gold"]
    eff = report["effective_gold"]
    lines: list[str] = []

    lines += [
        "# P3c v3.3 — Effective Gold 三判官重算（POST-HOC PROBE，非门禁 PASS）",
        "",
        f"> 生成日期：{report['generated_at']}；离线运行，API 调用 0 次。",
        "> **状态：`PROBE_ONLY`。** effective gold 已经用户确认（仅纠正 017:04 一条），"
        "但 A_v4/A_v5 的规则形成与评测都在同一批 60 条上，属 **post-hoc**；本报告任何"
        "数字都不是门禁证据，**不得写成 PASS**。正式门禁待 fresh v3.3 packet 按 "
        "`fresh_v33_requirements.json` 盲标复验。",
        "",
        "## 1. Gold 变化与归因",
        "",
        f"- Proposed gold：`{prop['source']}`（sha256 `{prop['sha256'][:16]}…`），"
        "26 supported / 18 partial / 16 unsupported。",
        f"- Effective gold：`{eff['source']}`，25 supported / 18 partial / 17 unsupported。",
        f"- 唯一变化：`{CORRECTION_ID}`，{CORRECTION_FROM} → {CORRECTION_TO}。",
        f"- 用户决定：{USER_DECISION}",
        "- 归因：proposed → effective 的全部指标 delta 仅来自这一条 gold 纠正；三份判官"
        "预测未发生任何变化。017:04 三位判官均判 unsupported，因此纠正后该条由"
        "「gold supported / 判官 unsupported」的漏判变为「gold unsupported / 判官 "
        "unsupported」的命中。",
        "",
        "## 2. 口径（与 gate_policy_proposal.md / CALIBRATION_REPORT_V32.md 对齐）",
        "",
        "- 标签集合：supported / partial / unsupported / unclear；gold 仅用前三类，"
        "unclear 为判官输出。",
        "- Agreement：60 条完全一致比例。",
        "- Cohen κ：四类上计算，机会一致 p_e = Σ_l P_gold(l)·P_judge(l)。",
        "- 单类 recall：gold 为该类且判官同该类的比例；gold 空类记 null，不进 balanced。",
        "- Balanced accuracy：supported/partial/unsupported 三类 recall 的算术平均"
        "（**不是** (specificity+recall)/2）。",
        "- Supported specificity：gold 少数类（partial+unsupported）中判官未判 "
        "supported 的比例。",
        "- Unclear rate：判官 unclear 数 / 60；unclear 不进 gold recall 分母。",
        "- Minority：60 − gold supported 数。",
        "- 口径一致性核对：policy 与校准报告均定义 balanced 为三类 recall 均值；"
        "v3.2 校准报告 A_v2 balanced 0.7906 可由 28/41、8/9、8/10 复现，"
        "未发现历史口径分歧，无需第二套口径并算。",
        "",
        "## 3. Effective gold 下逐判官指标（main, n=60）",
        "",
        "| 判官 | 角色 | 一致率 | κ | balanced | specificity | sup recall | partial recall | unsup recall | unclear |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for side, block in eff["judges"].items():
            m = block["main"]
            lines.append(
                f"| {side} | {'post-hoc' if block['post_hoc'] else 'eligible'} | "
                f"{m['agreement']['count']}/{m['n']} ({m['agreement']['ratio']:.4f}) | "
                f"{m['kappa']} | {_fmt(m['balanced_accuracy'])} | "
                f"{m['supported_specificity']['correct']}/{m['supported_specificity']['total']} "
                f"({_fmt(m['supported_specificity']['ratio'])}) | "
                f"{m['recalls']['supported']['correct']}/{m['recalls']['supported']['total']} | "
                f"{m['recalls']['partial']['correct']}/{m['recalls']['partial']['total']} | "
                f"{m['recalls']['unsupported']['correct']}/{m['recalls']['unsupported']['total']} | "
                f"{m['judge_distribution'].get('unclear', 0)} |")
    lines.append("")

    # confusion matrices, all three judges, effective gold
    lines += ["## 4. 3×3 混淆矩阵（effective gold；行=gold，列=判官）", ""]
    for side, block in eff["judges"].items():
        conf = block["main"]["confusion_3x3"]
        lines += [f"### {side} · effective gold", "",
                  "| gold \\ judge | supported | partial | unsupported | 行和 |",
                  "|---|---:|---:|---:|---:|"]
        for h in GOLD_LABELS:
            row = conf[h]
            lines.append(f"| {h} | {row['supported']} | {row['partial']} | "
                         f"{row['unsupported']} | {sum(row.values())} |")
        col_sums = {j: sum(conf[h][j] for h in GOLD_LABELS) for j in GOLD_LABELS}
        lines.append(f"| 列和 | {col_sums['supported']} | {col_sums['partial']} | "
                     f"{col_sums['unsupported']} | {sum(col_sums.values())} |")
        lines.append("")

    # delta table
    lines += ["## 5. Proposed gold → Effective gold 指标 delta", "",
              "| 判官 | 指标 | proposed | effective | delta |",
              "|---|---|---:|---:|---:|"]
    label_map = [
        ("agreement", "一致条数"),
        ("kappa", "κ"),
        ("balanced_accuracy", "balanced acc"),
        ("specificity", "specificity 命中"),
        ("supported_recall", "supported recall 命中"),
        ("partial_recall", "partial recall 命中"),
        ("unsupported_recall", "unsupported recall 命中"),
    ]
    def _delta_fmt(v: Any) -> str:
        if isinstance(v, int):
            return f"{v:+d}"
        return f"{v:+.4f}"

    for side, d in deltas.items():
        for key, name in label_map:
            lines.append(f"| {side} | {name} | {d['proposed'][key]} | "
                         f"{d['effective'][key]} | {_delta_fmt(d['delta'][key])} |")
    lines += ["",
              "分母变化：specificity 分母 34 → 35；supported recall 分母 26 → 25；"
              "unsupported recall 分母 16 → 17；partial 分母不变（18）。",
              ""]

    # structural
    lines += ["## 6. 结构项", "",
              "| 结构项 | 阈值 | proposed gold | effective gold |",
              "|---|---:|---:|---:|"]
    ps, es = prop["structural"], eff["structural"]
    lines.append(f"| hardcase supported | ≤ 20% | "
                 f"{ps['hardcase_supported']}/{ps['hardcase_n']} "
                 f"({ps['hardcase_rate']:.1%}) | "
                 f"{es['hardcase_supported']}/{es['hardcase_n']} "
                 f"({es['hardcase_rate']:.1%}) |")
    lines.append(f"| N minority（60 − supported） | ≥ 20 | {ps['minority']} | {es['minority']} |")
    lines.append(f"| gold 分布 | — | "
                 f"{ps['distribution']['supported']}/{ps['distribution']['partial']}/"
                 f"{ps['distribution']['unsupported']} | "
                 f"{es['distribution']['supported']}/{es['distribution']['partial']}/"
                 f"{es['distribution']['unsupported']} |")
    lines.append("")

    # gate checklist, effective gold
    lines += ["## 7. 门禁逐项检查（effective gold；阈值冻结未改）", "",
              "| 检查项 | 阈值 | A_v2 | A_v4 | A_v5 |",
              "|---|---:|---|---|---|"]
    check_keys = [
        ("supported_specificity", "supported specificity", "≥"),
        ("partial_recall", "partial recall", "≥"),
        ("unsupported_recall", "unsupported recall", "≥"),
        ("balanced_accuracy", "balanced accuracy", "≥"),
        ("unclear_rate", "unclear rate", "≤"),
    ]
    for key, name, op in check_keys:
        cells = []
        for side in ("A_v2", "A_v4", "A_v5"):
            chk = eff["judges"][side]["gate_checks"]["checks"][key]
            mark = "PASS" if chk["pass"] else "FAIL"
            thr = chk.get("threshold", chk.get("threshold_max"))
            cells.append(f"{_fmt(chk['value'])} / {mark}")
        lines.append(f"| {name} | {op} {thr} | {cells[0]} | {cells[1]} | {cells[2]} |")
    lines.append("")
    lines += [
        f"- V 层：supported rate {report['v_layer']['v_supported_rate']:.2f} "
        f"（{report['v_layer']['v_supported']}/{report['v_layer']['v_n']}），"
        f"agreement {report['v_layer']['v_agreement']:.2f}；确定性短路，本轮未改动。",
        f"- Minority：{es['minority']}（≥20 满足）；hardcase supported "
        f"{es['hardcase_supported']}/{es['hardcase_n']}（≤20% 满足）。",
        "- A_v4/A_v5 `gate_eligible=false`：上表其指标仅作 post-hoc 诊断，不参与门禁结论。",
        "",
    ]

    # cross validation
    cv = report["cross_validation"]
    lines += ["## 8. 独立重算交叉验证", "",
              "- 换回 proposed gold 时，本脚本独立算子复现已公布基线（A_v2 52/60 "
              "κ0.7936 balanced 0.8506 spec 31/34；A_v4 52/60 κ0.7957 balanced "
              "0.8529 spec 33/34；A_v5 55/60 κ0.8726 balanced 0.9085 spec 34/34），"
              "误差 0。",
              f"- Effective gold 与 v3.3 敏感性记录逐项比对："
              f"{'全部一致' if cv['exact_reproduction'] else '存在分歧 → ' + '; '.join(cv['mismatches'])}。",
              f"- 受保护文件运行前后 sha256 一致："
              f"{'是' if report['protected_file_sha256']['unchanged'] else '否'} "
              f"（annotation_sheet_n_v3.csv、annotation_sheet_new7.csv、"
              f"labels_user_v3_all60.json、packet.json；明细见 rescore_effective_v33.json）。",
              ""]

    verdict = report["gate_verdict"]
    lines += ["## 9. 结论", "",
              f"- **`gate_verdict.status = {verdict['status']}`**；`is_effective_pass = "
              f"{verdict['is_effective_pass']}`。",
              "- 触发/保留 PROBE_ONLY 的理由："]
    lines += [f"  - {r}" for r in verdict["reasons"]]
    lines += ["", verdict["pending_note"], "",
              "## 10. 复跑命令", "",
              "```powershell",
              "& D:\\Anaconda\\python.exe docs/evaluation/p3c_heldout_v3/probe_v33/rescore_effective_v33.py",
              "```", ""]
    MD_OUT.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())

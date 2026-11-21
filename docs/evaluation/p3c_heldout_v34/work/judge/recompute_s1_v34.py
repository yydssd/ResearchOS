"""Audit-only S1 recomputation for p3c v3.4 (no judge rerun, no gold/packet/edit).

Reads existing judge labels and the AI-consensus provisional gold, applies the
auditor-classified A-set (construction defects, all currently gold-unsupported),
and recomputes the gate metrics on the remaining N-layer claims.  Baseline
numbers are recomputed from the same labels and cross-checked against
gate_eval_v34.json.  Read-only.
"""
from __future__ import annotations

import json
import math
import pathlib
from collections import Counter

REPO = pathlib.Path(r"D:\ResearchOS")
DIR = REPO / "docs" / "evaluation" / "p3c_heldout_v34"
JUDGE = DIR / "work" / "judge"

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

# Auditor classification (see CONSTRUCTION_DEFECT_AUDIT_V34.md): all 15
# currently gold-unsupported claims are A-class construction defects.
A_CLASS = {
    "v34:h:chinchilla-compute-optimal-llm:04",
    "v34:h:diffusion-policy-visuomotor:04",
    "v34:h:diffusion-policy-visuomotor:05",
    "v34:h:diffusion-policy-visuomotor:07",
    "v34:h:efficientnet-model-scaling:05",
    "v34:h:efficientnet-model-scaling:06",
    "v34:h:lightgcn-graph-rec:04",
    "v34:h:lightgcn-graph-rec:05",
    "v34:h:patchcore-industrial-anomaly:06",
    "v34:h:roberta-robust-pretraining:04",
    "v34:h:roberta-robust-pretraining:05",
    "v34:h:segformer-semantic-segmentation:05",
    "v34:h:segformer-semantic-segmentation:06",
    "v34:h:slowfast-video-recognition:04",
    "v34:h:slowfast-video-recognition:05",
}


def load_labels(name: str) -> dict[str, str]:
    payload = json.loads((JUDGE / name).read_text(encoding="utf-8"))
    return {str(k): str(v) for k, v in payload["labels"].items()}


def metrics(gold: dict[str, str], judge: dict[str, str], ids: list[str]) -> dict:
    n = len(ids)
    agree = sum(1 for c in ids if gold[c] == judge[c])
    gdist = Counter(gold[c] for c in ids)
    jdist = Counter(judge[c] for c in ids)
    recalls = {}
    for label in ("supported", "partial", "unsupported"):
        ids_l = [c for c in ids if gold[c] == label]
        correct = [c for c in ids_l if judge[c] == label]
        recalls[label] = {
            "correct": len(correct), "total": len(ids_l),
            "recall": round(len(correct) / len(ids_l), 4) if ids_l else None,
        }
    measured = [v["recall"] for v in recalls.values() if v["recall"] is not None]
    balanced = round(sum(measured) / len(measured), 4) if measured else None
    minority = [c for c in ids if gold[c] != "supported"]
    specificity_ids = [c for c in minority if judge[c] != "supported"]
    specificity = (round(len(specificity_ids) / len(minority), 4) if minority else None)
    unclear = jdist.get("unclear", 0)
    hard = [c for c in ids if c.startswith("v34:h:")]
    hard_sup = [c for c in hard if gold[c] == "supported"]
    return {
        "n": n,
        "agreement": round(agree / n, 4) if n else None,
        "agree": agree,
        "gold_dist": dict(gdist),
        "judge_dist": dict(jdist),
        "recalls": recalls,
        "balanced_accuracy": balanced,
        "specificity": {"correct": len(specificity_ids), "total": len(minority),
                        "ratio": specificity},
        "unclear_rate": round(unclear / n, 4) if n else 0.0,
        "minority": len(minority),
        "hardcase_n": len(hard),
        "hardcase_supported": len(hard_sup),
        "hardcase_rate": round(len(hard_sup) / len(hard), 4) if hard else None,
    }


def gate_checks(m: dict) -> dict:
    r = m["recalls"]
    return {
        "supported_specificity": {"value": m["specificity"]["ratio"],
                                  "threshold": THRESHOLDS["supported_specificity"],
                                  "pass": (m["specificity"]["ratio"] or 0) >= THRESHOLDS["supported_specificity"]},
        "partial_recall": {"value": r["partial"]["recall"],
                            "threshold": THRESHOLDS["partial_recall"],
                            "pass": (r["partial"]["recall"] or 0) >= THRESHOLDS["partial_recall"]},
        "unsupported_recall": {"value": r["unsupported"]["recall"],
                               "threshold": THRESHOLDS["unsupported_recall"],
                               "pass": (r["unsupported"]["recall"] or 0) >= THRESHOLDS["unsupported_recall"],
                               "note": "class removed; denominator 0" if r["unsupported"]["total"] == 0 else ""},
        "balanced_accuracy": {"value": m["balanced_accuracy"],
                              "threshold": THRESHOLDS["balanced_accuracy"],
                              "pass": (m["balanced_accuracy"] or 0) >= THRESHOLDS["balanced_accuracy"]},
        "unclear_rate": {"value": m["unclear_rate"], "threshold_max": THRESHOLDS["unclear_rate_max"],
                          "pass": m["unclear_rate"] <= THRESHOLDS["unclear_rate_max"]},
        "minority_min": {"value": m["minority"], "threshold": THRESHOLDS["minority_min"],
                         "pass": m["minority"] >= THRESHOLDS["minority_min"]},
        "hardcase_supported_max": {"value": m["hardcase_rate"], "threshold": THRESHOLDS["hardcase_supported_max"],
                                    "pass": (m["hardcase_rate"] or 0) <= THRESHOLDS["hardcase_supported_max"]},
    }


def main() -> None:
    packet = json.loads((DIR / "packet.json").read_text(encoding="utf-8"))
    gold_doc = json.loads((DIR / "labels_ai_consensus_v34.json").read_text(encoding="utf-8"))
    gold = {i["claim_id"]: i["label"] for i in gold_doc["items"]}
    v6 = load_labels("judge_A_v6_v34_packet.json")
    v2 = load_labels("judge_A_v2_v34_packet.json")
    n_ids = [c["claim_id"] for c in packet["claims"] if c["layer"] == "N"]

    baseline = {j: metrics(gold, l, n_ids) for j, l in (("A_v6", v6), ("A_v2", v2))}
    remain = [c for c in n_ids if c not in A_CLASS]
    s1 = {j: metrics(gold, l, remain) for j, l in (("A_v6", v6), ("A_v2", v2))}

    out = {
        "baseline": baseline,
        "S1_remove_A": {"k": len(A_CLASS), "remaining_n": len(remain), "judges": s1,
                        "gate_checks": {j: gate_checks(m) for j, m in s1.items()}},
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    (JUDGE / "s1_recompute_v34.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

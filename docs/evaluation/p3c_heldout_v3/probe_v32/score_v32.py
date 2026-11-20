"""Score the P3c held-out v3.2 N-layer diagnostic probe (NOT a gate).

Only the 53 of 60 N claims with human labels are scored. The 7 fresh hard cases
are blank and excluded; they must not be treated as unsupported. V=100 is not
sent to the semantic judge in this probe (verbatim short-circuit path), so no V
metrics are produced here.

Writes ``probe_v32/score_v32.json`` and ``score_v32.md``. Read-only over the
packet and judge outputs; no network access.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / "scripts"))
import run_citation_judge_api as japi  # noqa: E402

PACKET_DIR = REPO / "docs" / "evaluation" / "p3c_heldout_v3"
PROBE_DIR = PACKET_DIR / "probe_v32"
SHEET = PACKET_DIR / "annotation_sheet_n_v3.csv"

LABELS = ("supported", "partial", "unsupported", "unclear")
GOLD_LABELS = ("supported", "partial", "unsupported")
JUDGE_FILES = {
    "A_v2": {"profile": "strict-a-v2", "labels": "judge_A_v2_v32.json",
             "raw": "judge_A_v2_v32_raw.jsonl", "cost": "cost_A_v2.json"},
    "A_v3": {"profile": "strict-a-v3", "labels": "judge_A_v3_v32.json",
             "raw": "judge_A_v3_v32_raw.jsonl", "cost": "cost_A_v3.json"},
    "B": {"profile": "baseline", "labels": "judge_B_v32.json",
          "raw": "judge_B_v32_raw.jsonl", "cost": "cost_B.json"},
}
SECRET_PATTERNS = (
    re.compile(r"(?<![A-Za-z])sk-[A-Za-z0-9_\-]{16,}"),
    re.compile(r"Bearer\s+[A-Za-z0-9]"),
    re.compile(r"whale\.txt", re.I),
    re.compile(r"api[_-]?key\s*[:=]\s*\S{6,}", re.I),
)


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def wilson_ci(p: float, n: int, z: float = 1.96) -> list[float]:
    if n == 0:
        return [0.0, 0.0]
    denom = 1.0 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return [round(max(0.0, center - half), 4), round(min(1.0, center + half), 4)]


def _confusion(pairs: list[tuple[str, str]]) -> dict[str, dict[str, int]]:
    matrix = {h: {j: 0 for j in LABELS} for h in LABELS}
    for human, judge in pairs:
        matrix[human][judge] += 1
    return matrix


def compare(human: dict[str, str], judge: dict[str, str], ids: list[str]) -> dict[str, Any]:
    pairs = [(human[cid], judge[cid]) for cid in ids]
    n = len(pairs)
    agree = sum(1 for a, b in pairs if a == b)
    p_o = agree / n if n else 0.0
    left = Counter(a for a, _ in pairs)
    right = Counter(b for _, b in pairs)
    p_e = sum(left[l] * right[l] for l in LABELS) / (n * n) if n else 0.0
    if n == 0 or p_e >= 1.0:
        kappa = None
    else:
        kappa = round((p_o - p_e) / (1 - p_e), 4)
    recalls: dict[str, Any] = {}
    for label in GOLD_LABELS:
        ids_l = [cid for cid in ids if human[cid] == label]
        correct = [cid for cid in ids_l if judge[cid] == label]
        recalls[label] = {
            "correct": len(correct), "total": len(ids_l),
            "recall": round(len(correct) / len(ids_l), 4) if ids_l else None,
            "ids_missed": [cid for cid in ids_l if judge[cid] != label],
        }
    measured = [v["recall"] for v in recalls.values() if v["recall"] is not None]
    balanced = round(sum(measured) / len(measured), 4) if measured else None
    minority_ids = [cid for cid in ids if human[cid] != "supported"]
    specificity_ids = [cid for cid in minority_ids if judge[cid] != "supported"]
    return {
        "n": n,
        "agreement": {"count": agree, "ratio": round(p_o, 4), "wilson95": wilson_ci(p_o, n)},
        "kappa": kappa,
        "pabak": round(2.0 * p_o - 1.0, 4),
        "human_distribution": {l: left.get(l, 0) for l in LABELS},
        "judge_distribution": {l: right.get(l, 0) for l in LABELS},
        "confusion": _confusion(pairs),
        "recalls": recalls,
        "balanced_accuracy": balanced,
        "supported_specificity": {
            "correct": len(specificity_ids), "total": len(minority_ids),
            "ratio": round(len(specificity_ids) / len(minority_ids), 4) if minority_ids else None,
            "ids_over_supported": [cid for cid in minority_ids if judge[cid] == "supported"],
        },
    }


def _validate(jmap: dict[str, str], canonical: list[str]) -> dict[str, Any]:
    return {
        "n_labeled": len(jmap),
        "labels_missing": sorted(c for c in canonical if c not in jmap),
        "ids_unknown": sorted(c for c in jmap if c not in canonical),
        "invalid_labels": {c: v for c, v in jmap.items() if v not in LABELS},
    }


def _read_gold() -> tuple[dict[str, str], list[str]]:
    rows = list(csv.DictReader(SHEET.open(encoding="utf-8-sig")))
    human: dict[str, str] = {}
    blank: list[str] = []
    for row in rows:
        cid = str(row["claim_id"]).strip()
        label = str(row.get("label") or "").strip().lower()
        if label in GOLD_LABELS:
            human[cid] = label
        elif not label or label in {"待标", "blank", "null"}:
            blank.append(cid)
        else:
            raise SystemExit(f"invalid gold label {label!r} for {cid}")
    return human, blank


def main() -> int:
    packet = _read_json(PACKET_DIR / "packet.json")
    n_claims = [c for c in packet["claims"] if c["layer"] == "N"]
    by_id = {c["claim_id"]: c for c in n_claims}
    human, blank = _read_gold()
    scored = [c["claim_id"] for c in n_claims if c["claim_id"] in human]

    judges: dict[str, Any] = {}
    validation: dict[str, Any] = {}
    for side, meta in JUDGE_FILES.items():
        payload = _read_json(PROBE_DIR / meta["labels"])
        jmap = {str(k): str(v) for k, v in payload["labels"].items()}
        reasons = {str(k): str(v) for k, v in payload.get("reasons", {}).items()}
        validation[side] = _validate(jmap, [c["claim_id"] for c in n_claims])
        main_block = compare(human, jmap, scored)

        hard_ids = [cid for cid in scored if by_id[cid].get("slice") == "hardcase"]
        natural_ids = [cid for cid in scored if by_id[cid].get("slice") == "natural"]
        hard_block = compare(human, jmap, hard_ids)
        natural_block = compare(human, jmap, natural_ids)

        supported_ids = [cid for cid in scored if human[cid] == "supported"]
        fps = [
            {"claim_id": cid, "human": human[cid], "judge": jmap[cid],
             "slice": by_id[cid].get("slice"),
             "hardcase_type": by_id[cid].get("hardcase_type"),
             "reason": reasons.get(cid, "").strip()[:200],
             "claim_head": by_id[cid]["claim_text"][:100]}
            for cid in supported_ids if jmap[cid] != "supported"
        ]
        hard_supported = [cid for cid in hard_ids if human[cid] == "supported"]
        hard_supported_judged_supported = [cid for cid in hard_supported if jmap[cid] == "supported"]
        judges[side] = {
            "profile": payload.get("profile") or meta["profile"],
            "model": payload.get("model"),
            "main": main_block,
            "hardcase": hard_block,
            "natural": natural_block,
            "supported_recall": main_block["recalls"]["supported"],
            "partial_recall": main_block["recalls"]["partial"],
            "unsupported_recall": main_block["recalls"]["unsupported"],
            "false_negatives_on_supported": fps,
            "hardcase_human_supported": len(hard_supported),
            "hardcase_judge_supported_among_human_supported": len(hard_supported_judged_supported),
        }

    # Judge agreement with each other on all 60 (diagnostic only).
    cross: dict[str, Any] = {}
    jmaps = {side: {str(k): str(v) for k, v in _read_json(PROBE_DIR / meta["labels"])["labels"].items()}
             for side, meta in JUDGE_FILES.items()}
    for left, right in (("A_v2", "A_v3"), ("A_v2", "B"), ("A_v3", "B")):
        ids = [c["claim_id"] for c in n_claims]
        same = sum(1 for cid in ids if jmaps[left][cid] == jmaps[right][cid])
        cross[f"{left}_vs_{right}"] = {"same": same, "total": len(ids),
                                       "ratio": round(same / len(ids), 4)}

    profile_checks: dict[str, Any] = {}
    for side, meta in JUDGE_FILES.items():
        rows = [json.loads(line) for line in (PROBE_DIR / meta["raw"]).read_text(encoding="utf-8").splitlines() if line.strip()]
        expected = hashlib.sha256(japi.PROMPT_PROFILES[meta["profile"]].encode("utf-8")).hexdigest()
        profile_checks[side] = {"rows": len(rows),
                                "prompt_hash_match": {r.get("prompt_sha256") for r in rows} == {expected}}
    secret_hits: dict[str, list[str]] = {}
    for side, meta in JUDGE_FILES.items():
        for fname in (meta["labels"], meta["raw"], meta["cost"]):
            text = (PROBE_DIR / fname).read_text(encoding="utf-8")
            hits = []
            for pat in SECRET_PATTERNS:
                hits.extend(pat.findall(text))
            secret_hits[f"{side}/{fname}"] = sorted(set(hits))

    score = {
        "schema": "p3c-heldout-v3.2-probe-score-v1",
        "mode": "PROBE_ONLY / NOT_A_GATE",
        "packet_hash": _read_json(PACKET_DIR / "build_summary_v3.json").get("packet_sha256"),
        "n_layer": len(n_claims),
        "scored_n": len(scored),
        "unlabeled_ids": blank,
        "gold_distribution_scored": {l: sum(1 for cid in scored if human[cid] == l) for l in GOLD_LABELS},
        "validation": validation,
        "judges": judges,
        "cross_judge": cross,
        "profile_checks": profile_checks,
        "secret_scan": {"clean": not any(secret_hits.values()), "hits": secret_hits},
        "costs": {side: _read_json(PROBE_DIR / meta["cost"]) for side, meta in JUDGE_FILES.items()},
    }
    (PROBE_DIR / "score_v32.json").write_text(
        json.dumps(score, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    lines = [
        "# P3c Held-out v3.2 — N-layer Probe Score",
        "",
        f"**MODE: `PROBE_ONLY / NOT_A_GATE`.** {score['scored_n']} of "
        f"{score['n_layer']} N claims scored; unlabeled: "
        f"{', '.join(score['unlabeled_ids']) or 'none'}. V=100 is not sent to the "
        "semantic judge here.",
        "",
        f"Packet hash: `{score['packet_hash']}`",
        "",
        "| Judge | Exact agree | κ | Balanced acc | Supported specificity | Supported recall | Partial recall | Unsupported recall |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for side, block in judges.items():
        m = block["main"]
        lines.append(
            f"| {side} | {m['agreement']['count']}/{m['n']} ({m['agreement']['ratio']:.4f}) | "
            f"{m['kappa']} | {m['balanced_accuracy']} | "
            f"{m['supported_specificity']['correct']}/{m['supported_specificity']['total']} | "
            f"{block['supported_recall']['correct']}/{block['supported_recall']['total']} | "
            f"{block['partial_recall']['correct']}/{block['partial_recall']['total']} | "
            f"{block['unsupported_recall']['correct']}/{block['unsupported_recall']['total']} |")
    lines += ["", "## Hardcase vs natural", "",
              "| Judge | Hardcase exact | Hardcase supported recall | Natural exact | Natural supported recall |",
              "|---|---:|---:|---:|---:|"]
    for side, block in judges.items():
        h, nat = block["hardcase"], block["natural"]
        lines.append(
            f"| {side} | {h['agreement']['count']}/{h['n']} | "
            f"{h['recalls']['supported']['correct']}/{h['recalls']['supported']['total']} | "
            f"{nat['agreement']['count']}/{nat['n']} | "
            f"{nat['recalls']['supported']['correct']}/{nat['recalls']['supported']['total']} |")
    lines += ["", "## False negatives on human-supported claims", ""]
    for side, block in judges.items():
        lines.append(f"### {side} ({len(block['false_negatives_on_supported'])} FNs)")
        lines.append("")
        for fp in block["false_negatives_on_supported"]:
            lines.append(f"- `{fp['claim_id']}` [{fp['slice']}/{fp['hardcase_type']}] human=supported judge={fp['judge']}")
        lines.append("")
    lines += ["## Cross-judge agreement (all 60)", ""]
    for pair, block in cross.items():
        lines.append(f"- {pair}: {block['same']}/{block['total']} = {block['ratio']}")
    lines.append("")
    (PROBE_DIR / "score_v32.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({
        "scored_n": len(scored),
        "gold": score["gold_distribution_scored"],
        "judges": {s: {"agree": b["main"]["agreement"]["ratio"], "kappa": b["main"]["kappa"],
                       "balanced": b["main"]["balanced_accuracy"],
                       "sup": b["supported_recall"]["correct"], "partial": b["partial_recall"]["correct"],
                       "unsup": b["unsupported_recall"]["correct"],
                       "hard_exact": f"{b['hardcase']['agreement']['count']}/{b['hardcase']['n']}",
                       "natural_exact": f"{b['natural']['agreement']['count']}/{b['natural']['n']}"}
                   for s, b in judges.items()},
        "secret_clean": score["secret_scan"]["clean"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

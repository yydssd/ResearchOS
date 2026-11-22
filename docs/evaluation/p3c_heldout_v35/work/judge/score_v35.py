"""Score the P3c held-out v3.5 judge outputs against the frozen/human-reviewed gold.

N-layer metrics only (V=100 is the deterministic verbatim short-circuit, checked
by ``check_v_v35.py``).  The sole gold source is
``docs/evaluation/p3c_heldout_v35/labels_ai_consensus_v35.json``.  This guard
accepts either the pre-registered provisional AI-consensus gold
(``status == "AI_CONSENSUS_PROVISIONAL_V6_BOUNDARY"``,
``evidence_class == "PROVISIONAL_AI_GOLD"``, ``human_confirmed=false``,
``effective=false``) or the post-review human-reviewed AI gold
(``status == "HUMAN_REVIEWED_AI_GOLD_V6_BOUNDARY"``,
``evidence_class == "HUMAN_REVIEWED_AI_GOLD"``, ``human_confirmed=true``,
``effective=true``).  Any other combination makes the script exit with an
explicit error; it never falls back to another gold.

Read-only over the packet and judge outputs; no network access.
Writes ``work/judge/score_v35.json`` and ``score_v35.md``.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(REPO / "scripts"))
import run_citation_judge_api as japi  # noqa: E402

PACKET_DIR = REPO / "docs" / "evaluation" / "p3c_heldout_v35"
JUDGE_DIR = PACKET_DIR / "work" / "judge"
PACKET_FILE = PACKET_DIR / "packet.json"
BUILD_SUMMARY = PACKET_DIR / "build_summary_v35.json"
GOLD_FILE = PACKET_DIR / "labels_ai_consensus_v35.json"
V_LAYER_FILE = JUDGE_DIR / "v_layer_v35.json"

LABELS = ("supported", "partial", "unsupported", "unclear")
GOLD_LABELS = ("supported", "partial", "unsupported")
JUDGE_FILES = {
    "A_v6": {"profile": "strict-a-v6", "labels": "judge_A_v6_v35_packet.json",
             "raw": "judge_A_v6_v35_packet_raw.jsonl", "cost": "cost_A_v6_packet.json"},
    "A_v2": {"profile": "strict-a-v2", "labels": "judge_A_v2_v35_packet.json",
             "raw": "judge_A_v2_v35_packet_raw.jsonl", "cost": "cost_A_v2_packet.json"},
}
SECRET_PATTERNS = (
    re.compile(r"(?<![A-Za-z])sk-[A-Za-z0-9_\-]{16,}"),
    re.compile(r"Bearer\s+[A-Za-z0-9]"),
    re.compile(r"whale\.txt", re.I),
    re.compile(r"api[_-]?key\s*[:=]\s*\S{6,}", re.I),
)

EXPECTED_STATUS = "AI_CONSENSUS_PROVISIONAL_V6_BOUNDARY"
EXPECTED_EVIDENCE_CLASS = "PROVISIONAL_AI_GOLD"
REVIEWED_STATUS = "HUMAN_REVIEWED_AI_GOLD_V6_BOUNDARY"
REVIEWED_EVIDENCE_CLASS = "HUMAN_REVIEWED_AI_GOLD"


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


def _read_provisional_gold() -> tuple[dict[str, str], dict[str, Any]]:
    if not GOLD_FILE.exists():
        raise SystemExit(
            f"NO_GOLD: provisional AI-consensus gold not found at {GOLD_FILE}. "
            "Refusing to fall back to any other gold."
        )
    doc = _read_json(GOLD_FILE)

    status = doc.get("status")
    evidence_class = doc.get("evidence_class")
    human_confirmed = doc.get("human_confirmed")
    effective = doc.get("effective")

    allowed = (
        (EXPECTED_STATUS, EXPECTED_EVIDENCE_CLASS, False, False),
        (REVIEWED_STATUS, REVIEWED_EVIDENCE_CLASS, True, True),
    )
    if (status, evidence_class, human_confirmed, effective) not in allowed:
        raise SystemExit(
            f"NO_GOLD: {GOLD_FILE} has unsupported provenance "
            f"status={status!r}, evidence_class={evidence_class!r}, "
            f"human_confirmed={human_confirmed!r}, effective={effective!r}; refusing to score."
        )

    labels: dict[str, str] = {}
    items = doc.get("items")
    if isinstance(items, list):
        for row in items:
            cid = str(row["claim_id"]).strip()
            label = str(row.get("label") or "").strip().lower()
            labels[cid] = label
    elif isinstance(doc.get("rows"), list):
        for row in doc["rows"]:
            cid = str(row["claim_id"]).strip()
            label = str(row.get("label") or "").strip().lower()
            labels[cid] = label
    elif isinstance(doc.get("labels"), dict):
        labels = {str(k): str(v).strip().lower() for k, v in doc["labels"].items()}
    else:
        raise SystemExit(f"NO_GOLD: {GOLD_FILE} has neither items[] nor rows[] nor labels{{}}.")
    invalid = {cid: v for cid, v in labels.items() if v not in GOLD_LABELS}
    if invalid:
        raise SystemExit(f"NO_GOLD: invalid gold labels: {invalid}")
    return labels, doc


def main() -> int:
    packet = _read_json(PACKET_FILE)
    all_ids = [c["claim_id"] for c in packet["claims"]]
    n_claims = [c for c in packet["claims"] if c["layer"] == "N"]
    by_id = {c["claim_id"]: c for c in n_claims}
    n_ids = [c["claim_id"] for c in n_claims]

    human, gold_doc = _read_provisional_gold()
    unknown_gold = sorted(cid for cid in human if cid not in by_id)
    scored = [cid for cid in n_ids if cid in human]
    unlabeled = [cid for cid in n_ids if cid not in human]

    missing_judges = [
        side for side, meta in JUDGE_FILES.items()
        if not (JUDGE_DIR / meta["labels"]).exists()
    ]
    if missing_judges:
        raise SystemExit(
            f"MISSING_JUDGE_OUTPUT: {missing_judges}; run run_judge_v35.py before scoring."
        )

    judges: dict[str, Any] = {}
    validation: dict[str, Any] = {}
    for side, meta in JUDGE_FILES.items():
        payload = _read_json(JUDGE_DIR / meta["labels"])
        jmap = {str(k): str(v) for k, v in payload["labels"].items()}
        reasons = {str(k): str(v) for k, v in payload.get("reasons", {}).items()}
        validation[side] = _validate(jmap, all_ids)
        validation[side]["n_missing_n"] = sorted(c for c in n_ids if c not in jmap)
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

    jmaps = {
        side: {str(k): str(v) for k, v in _read_json(JUDGE_DIR / meta["labels"])["labels"].items()}
        for side, meta in JUDGE_FILES.items()
    }
    cross: dict[str, Any] = {}
    for left, right in (("A_v6", "A_v2"),):
        same = sum(1 for cid in n_ids if jmaps[left].get(cid) == jmaps[right].get(cid))
        cross[f"{left}_vs_{right}"] = {"same": same, "total": len(n_ids),
                                       "ratio": round(same / len(n_ids), 4) if n_ids else None}

    profile_checks: dict[str, Any] = {}
    for side, meta in JUDGE_FILES.items():
        raw_path = JUDGE_DIR / meta["raw"]
        rows = []
        if raw_path.exists():
            rows = [json.loads(line) for line in raw_path.read_text(encoding="utf-8").splitlines() if line.strip()]
        expected = hashlib.sha256(japi.PROMPT_PROFILES[meta["profile"]].encode("utf-8")).hexdigest()
        observed = {r.get("prompt_sha256") for r in rows}
        profile_checks[side] = {"rows": len(rows),
                                "prompt_hash_match": observed == {expected} if rows else None}

    secret_hits: dict[str, list[str]] = {}
    for side, meta in JUDGE_FILES.items():
        for fname in (meta["labels"], meta["raw"], meta["cost"]):
            fpath = JUDGE_DIR / fname
            if not fpath.exists():
                continue
            text = fpath.read_text(encoding="utf-8")
            hits = []
            for pat in SECRET_PATTERNS:
                hits.extend(pat.findall(text))
            secret_hits[f"{side}/{fname}"] = sorted(set(hits))

    v_layer: dict[str, Any] = {}
    if V_LAYER_FILE.exists():
        v_layer = _read_json(V_LAYER_FILE)

    packet_hash = None
    if BUILD_SUMMARY.exists():
        packet_hash = _read_json(BUILD_SUMMARY).get("packet_sha256")

    packet_file_sha = hashlib.sha256(PACKET_FILE.read_bytes()).hexdigest()
    gold_file_sha = hashlib.sha256(GOLD_FILE.read_bytes()).hexdigest()
    effective_gold = gold_doc.get("effective") is True
    score = {
        "schema": "p3c-heldout-v3.5-score-v1",
        "mode": (
            "re-verification against human-reviewed AI gold (effective=true)"
            if effective_gold else
            "provisional re-verification against AI-consensus provisional gold"
        ),
        "gold_file": str(GOLD_FILE.relative_to(REPO)),
        "gold_sha256": gold_file_sha,
        "gold_provenance": {
            "labeler": gold_doc.get("labeler"),
            "label_mode": gold_doc.get("label_mode"),
            "human_confirmed": gold_doc.get("human_confirmed"),
            "status": gold_doc.get("status"),
            "effective": gold_doc.get("effective"),
            "evidence_class": gold_doc.get("evidence_class"),
            "confirmed_by": gold_doc.get("confirmed_by"),
            "confirmed_at": gold_doc.get("confirmed_at"),
            "review_record": gold_doc.get("review_record"),
        },
        "provisional": not effective_gold,
        "comparable_to_v33_human_gold": False,
        "packet_hash": packet_hash,
        "packet_file_sha256": packet_file_sha,
        "n_layer": len(n_claims),
        "scored_n": len(scored),
        "unlabeled_ids": unlabeled,
        "unknown_gold_ids": unknown_gold,
        "gold_distribution_scored": {l: sum(1 for cid in scored if human[cid] == l) for l in GOLD_LABELS},
        "validation": validation,
        "judges": judges,
        "cross_judge": cross,
        "profile_checks": profile_checks,
        "secret_scan": {"clean": not any(secret_hits.values()), "hits": secret_hits},
        "costs": {side: _read_json(JUDGE_DIR / meta["cost"]) for side, meta in JUDGE_FILES.items()},
        "v_layer": {"counts": v_layer.get("counts"), "all_supported": v_layer.get("all_supported")},
    }
    (JUDGE_DIR / "score_v35.json").write_text(
        json.dumps(score, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    title = (
        "# P3c Held-out v3.5 — Judge Score (Human-Reviewed AI Gold)"
        if effective_gold else
        "# P3c Held-out v3.5 — Provisional Judge Score"
    )
    gold_note = (
        "> Human-reviewed AI-consensus gold, NOT an independent human blind label. These figures "
        "are not equivalently comparable to the v3.3 human-gold results."
        if effective_gold else
        "> Provisional AI-consensus gold, NOT a human blind label. These figures are not "
        "equivalently comparable to the v3.3 human-gold results."
    )
    lines = [
        title,
        "",
        f"**Gold:** `{score['gold_file']}` (status {score['gold_provenance']['status']}, "
        f"evidence_class {score['gold_provenance']['evidence_class']}, "
        f"human_confirmed={score['gold_provenance']['human_confirmed']}, "
        f"effective={score['gold_provenance']['effective']}).",
        "",
        gold_note,
        "",
        f"{score['scored_n']} of {score['n_layer']} N claims scored; unlabeled: "
        f"{', '.join(score['unlabeled_ids']) or 'none'}. V=100 handled by the "
        "deterministic verbatim short-circuit.",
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
    lines += ["", "## Cross-judge agreement (N layer)", ""]
    for pair, block in cross.items():
        lines.append(f"- {pair}: {block['same']}/{block['total']} = {block['ratio']}")
    lines.append("")
    (JUDGE_DIR / "score_v35.md").write_text("\n".join(lines), encoding="utf-8")

    print(json.dumps({
        "scored_n": len(scored),
        "gold": score["gold_distribution_scored"],
        "gold_provenance": score["gold_provenance"],
        "judges": {s: {"agree": b["main"]["agreement"]["ratio"], "kappa": b["main"]["kappa"],
                       "balanced": b["main"]["balanced_accuracy"],
                       "sup": b["supported_recall"]["correct"], "partial": b["partial_recall"]["correct"],
                       "unsup": b["unsupported_recall"]["correct"]}
                   for s, b in judges.items()},
        "secret_clean": score["secret_scan"]["clean"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

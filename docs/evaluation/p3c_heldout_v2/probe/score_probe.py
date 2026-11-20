"""Score the P3c held-out v2 probe (specificity probe, NOT a gate).

Main metrics are computed on the 101 original claims only; the 12 blind
duplicates enter a model-consistency check and never the main kappa.

Writes ``probe/score_probe.json``. Read-only over the packet and judge outputs;
no network access, no prompt/label mutation.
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

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / "scripts"))
import run_citation_judge_api as japi  # noqa: E402

PACKET_DIR = REPO / "docs" / "evaluation" / "p3c_heldout_v2"
PROBE_DIR = PACKET_DIR / "probe"

LABELS = ("supported", "partial", "unsupported", "unclear")
NON_SUPPORTED = ("partial", "unsupported", "unclear")

JUDGE_FILES = {
    "A_v3": {"profile": "strict-a-v3", "labels": "judge_A_v3_heldout.json",
             "raw": "judge_A_v3_heldout_raw.jsonl", "cost": "cost_A_v3.json"},
    "A_v2": {"profile": "strict-a-v2", "labels": "judge_A_v2_heldout.json",
             "raw": "judge_A_v2_heldout_raw.jsonl", "cost": "cost_A_v2.json"},
    "B": {"profile": "baseline", "labels": "judge_B_heldout.json",
          "raw": "judge_B_heldout_raw.jsonl", "cost": "cost_B.json"},
}

SECRET_PATTERNS = (
    re.compile(r"(?<![A-Za-z])sk-[A-Za-z0-9_\-]{16,}"),
    re.compile(r"Bearer\s+[A-Za-z0-9]"),
    re.compile(r"whale\.txt", re.I),
    re.compile(r"api[_-]?key\s*[:=]\s*\S{6,}", re.I),
)
_HEX64 = re.compile(r"^[0-9a-f]{64}$")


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
    degenerate = len(left) <= 1 or len(right) <= 1
    if n == 0 or p_e >= 1.0:
        kappa: float | None = None
        note = "chance agreement 1.0 or no pairs; kappa undefined."
    else:
        kappa = round((p_o - p_e) / (1 - p_e), 4)
        note = ("single-category prevalence on one side; degenerate is a "
                "prevalence diagnostic only.") if degenerate else ""
    return {
        "n": n,
        "agreement": {"count": agree, "ratio": round(p_o, 4)},
        "p_o": round(p_o, 4),
        "p_e": round(p_e, 4),
        "kappa": kappa,
        "pabak": round(2.0 * p_o - 1.0, 4),
        "wilson95": wilson_ci(p_o, n),
        "degenerate": degenerate,
        "human_distribution": {l: left.get(l, 0) for l in LABELS},
        "judge_distribution": {l: right.get(l, 0) for l in LABELS},
        "confusion": _confusion(pairs),
        "note": note,
    }


def _validate(judge: dict[str, str], canonical: list[str], side: str) -> dict[str, Any]:
    cset = set(canonical)
    seen: list[str] = []
    for cid in judge:
        if cid in seen:
            pass
        seen.append(cid)
    duplicates = sorted({c for c in seen if seen.count(c) > 1})
    unknown = sorted(c for c in judge if c not in cset)
    missing = sorted(c for c in canonical if c not in judge)
    invalid = {c: judge[c] for c in judge if judge[c] not in LABELS}
    return {"side": side, "n_labeled": len(judge), "labels_missing": missing,
            "ids_unknown": unknown, "ids_duplicate": duplicates,
            "invalid_labels": invalid}


def main() -> int:
    packet = _read_json(PACKET_DIR / "packet.json")
    claims = packet["claims"]
    by_id = {c["claim_id"]: c for c in claims}
    canonical = [c["claim_id"] for c in claims]

    human_payload = _read_json(PACKET_DIR / "labels_user.json")
    human = {str(k): str(v) for k, v in human_payload["labels"].items()}

    originals = [c["claim_id"] for c in claims if not c.get("duplicate_of")]
    duplicates = [c for c in claims if c.get("duplicate_of")]
    dup_pairs = [{"dup": c["claim_id"], "orig": c["duplicate_of"]} for c in duplicates]

    judges: dict[str, Any] = {}
    validation: dict[str, Any] = {}
    costs: dict[str, Any] = {}

    for side, meta in JUDGE_FILES.items():
        payload = _read_json(PROBE_DIR / meta["labels"])
        jmap = {str(k): str(v) for k, v in payload.get("labels", {}).items()}
        reasons = {str(k): str(v) for k, v in payload.get("reasons", {}).items()}
        validation[side] = _validate(jmap, canonical, side)

        block = compare(human, jmap, originals)

        # recalls on originals.
        sup_ids = [c for c in originals if human[c] == "supported"]
        unsup_ids = [c for c in originals if human[c] == "unsupported"]
        sup_correct = [c for c in sup_ids if jmap[c] == "supported"]
        unsup_correct = [c for c in unsup_ids if jmap[c] == "unsupported"]

        fps = [
            {"claim_id": c, "human": human[c], "judge": jmap[c],
             "reason": reasons.get(c, "").strip()[:160],
             "risk_tags": by_id[c].get("risk_tags", []),
             "claim_head": by_id[c]["claim_text"][:80]}
            for c in originals if human[c] == "supported" and jmap[c] != "supported"
        ]

        judges[side] = {
            "profile": payload.get("profile") or meta["profile"],
            "model": payload.get("model"),
            "main": block,
            "supported_recall": {
                "correct": len(sup_correct), "total": len(sup_ids),
                "ratio": round(len(sup_correct) / len(sup_ids), 4) if sup_ids else None,
            },
            "unsupported_recall": {
                "correct": len(unsup_correct), "total": len(unsup_ids),
                "ratio": round(len(unsup_correct) / len(unsup_ids), 4) if unsup_ids else None,
                "caught_ids": unsup_correct,
            },
            "false_positives": fps,
            "false_positive_count": len(fps),
            "reasons": reasons,
        }

        cost = _read_json(PROBE_DIR / meta["cost"])
        costs[side] = cost

    # Duplicate consistency per judge.
    consistency: dict[str, Any] = {}
    for side in JUDGE_FILES:
        payload = _read_json(PROBE_DIR / JUDGE_FILES[side]["labels"])
        jmap = {str(k): str(v) for k, v in payload.get("labels", {}).items()}
        pairs = []
        matches = 0
        for pr in dup_pairs:
            o, d = pr["orig"], pr["dup"]
            same = jmap[o] == jmap[d]
            matches += int(same)
            pairs.append({"orig": o, "dup": d, "orig_label": jmap[o],
                          "dup_label": jmap[d], "match": same})
        consistency[side] = {"matches": matches, "total": len(dup_pairs),
                             "ratio": round(matches / len(dup_pairs), 4), "pairs": pairs}

    # Slice FP analysis on supported originals, per tag (multi-label).
    supported_orig_ids = [c for c in originals if human[c] == "supported"]
    tag_slices: dict[str, Any] = {}
    for tag in ("footnote", "qualifier", "table", "trade-off", "verbatim"):
        ids = [c for c in supported_orig_ids if tag in by_id[c].get("risk_tags", [])]
        slice_block: dict[str, Any] = {"n": len(ids), "judges": {}}
        for side in JUDGE_FILES:
            jmap = judges[side]["reasons"]  # placeholder; replaced below
            payload = _read_json(PROBE_DIR / JUDGE_FILES[side]["labels"])
            jm = {str(k): str(v) for k, v in payload.get("labels", {}).items()}
            fp = [c for c in ids if jm[c] != "supported"]
            slice_block["judges"][side] = {"n": len(ids), "false_positives": fp,
                                           "fp_count": len(fp)}
        tag_slices[tag] = slice_block
    no_tag = [c for c in supported_orig_ids if not by_id[c].get("risk_tags")]
    tag_slices["no_tag"] = {"n": len(no_tag), "judges": {}}
    for side in JUDGE_FILES:
        payload = _read_json(PROBE_DIR / JUDGE_FILES[side]["labels"])
        jm = {str(k): str(v) for k, v in payload.get("labels", {}).items()}
        tag_slices["no_tag"]["judges"][side] = {
            "n": len(no_tag), "false_positives": [c for c in no_tag if jm[c] != "supported"],
            "fp_count": sum(1 for c in no_tag if jm[c] != "supported")}

    # A v3 vs A V2 new FPs: V2 supported, V3 non-supported.
    v2_payload = _read_json(PROBE_DIR / JUDGE_FILES["A_v2"]["labels"])
    v3_payload = _read_json(PROBE_DIR / JUDGE_FILES["A_v3"]["labels"])
    jv2 = {str(k): str(v) for k, v in v2_payload["labels"].items()}
    jv3 = {str(k): str(v) for k, v in v3_payload["labels"].items()}
    rv3 = {str(k): str(v) for k, v in v3_payload.get("reasons", {}).items()}
    new_fps = [
        {"claim_id": c, "v2": jv2[c], "v3": jv3[c],
         "reason_v3": rv3.get(c, "").strip()[:160],
         "risk_tags": by_id[c].get("risk_tags", []),
         "claim_head": by_id[c]["claim_text"][:80]}
        for c in originals if jv2[c] == "supported" and jv3[c] != "supported"
    ]

    # 008:09 special case.
    target = "ho2:aioir_008:09"
    target_detail = {"claim_id": target, "human": human[target],
                     "claim": by_id[target]["claim_text"],
                     "evidence": by_id[target]["evidence_text"], "judges": {}}
    for side in JUDGE_FILES:
        payload = _read_json(PROBE_DIR / JUDGE_FILES[side]["labels"])
        jm = {str(k): str(v) for k, v in payload["labels"].items()}
        rs = {str(k): str(v) for k, v in payload.get("reasons", {}).items()}
        target_detail["judges"][side] = {"label": jm[target], "reason": rs.get(target, "")}

    # Profile hash + secret scan on raw/cost outputs.
    profile_checks: dict[str, Any] = {}
    secret_hits: dict[str, list[str]] = {}
    for side, meta in JUDGE_FILES.items():
        raw_path = PROBE_DIR / meta["raw"]
        rows = [json.loads(line) for line in raw_path.read_text(encoding="utf-8").splitlines()
                if line.strip()]
        expected_hash = hashlib.sha256(
            japi.PROMPT_PROFILES[meta["profile"]].encode("utf-8")).hexdigest()
        recorded = {r.get("prompt_sha256") for r in rows}
        profile_checks[side] = {"profile": rows[0].get("profile") if rows else None,
                                "rows": len(rows),
                                "hash_match": recorded == {expected_hash},
                                "distinct_hashes": len(recorded)}
        for fname in (meta["raw"], meta["cost"], meta["labels"]):
            text = (PROBE_DIR / fname).read_text(encoding="utf-8")
            hits = []
            for pat in SECRET_PATTERNS:
                hits.extend(pat.findall(text))
            for token in re.findall(r"[0-9a-f]{64}", text):
                if not _HEX64.match(token):
                    hits.append(token)
            secret_hits[f"{side}/{fname}"] = sorted(set(hits))

    score = {
        "schema": "p3c-heldout-v2-probe-score-v1",
        "mode": "PROBE_ONLY / NOT_A_GATE",
        "packet_n": len(canonical),
        "originals_n": len(originals),
        "duplicates_n": len(duplicates),
        "human_distribution_all": {l: sum(1 for v in human.values() if v == l) for l in LABELS},
        "human_distribution_originals": {l: sum(1 for c in originals if human[c] == l) for l in LABELS},
        "validation": validation,
        "judges": judges,
        "duplicate_consistency": consistency,
        "tag_slices": tag_slices,
        "v3_new_fps_vs_v2": new_fps,
        "target_008_09": target_detail,
        "profile_checks": profile_checks,
        "secret_scan": {"clean": not any(secret_hits.values()), "hits": secret_hits},
        "costs": {side: {"profile": c["profile"], "requests": c["requests"],
                          "wall_seconds": c["wall_seconds"], "totals": c["totals"],
                          "errors": c["errors"]} for side, c in costs.items()},
        "degeneration_note": (
            "Originals: 100 supported / 1 unsupported / 0 partial. The single "
            "minority case makes prevalence degenerate: p_e sits near 1, so "
            "Cohen's kappa is unstable and descriptive only; it must NOT be "
            "used as a gate statistic. Partial recall is entirely unmeasured "
            "(0 partial labels in this batch)."),
    }
    (PROBE_DIR / "score_probe.json").write_text(
        json.dumps(score, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")
    print(json.dumps({
        "validation_ok": all(not v["labels_missing"] and not v["ids_unknown"]
                             and not v["ids_duplicate"] and not v["invalid_labels"]
                             for v in validation.values()),
        "judges": {s: {"agree": j["main"]["agreement"]["ratio"],
                       "kappa": j["main"]["kappa"],
                       "sup_recall": j["supported_recall"]["ratio"],
                       "unsup": j["unsupported_recall"]["caught_ids"],
                       "fp": j["false_positive_count"]}
                   for s, j in judges.items()},
        "consistency": {s: c["ratio"] for s, c in consistency.items()},
        "secret_clean": score["secret_scan"]["clean"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

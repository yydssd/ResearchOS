"""Aggregate pilot judge results against construction expectations (no model call).

Reads:
- pilot_packet.json (construction metadata, expected_label)
- judge/judge_pilot_A_v6.json, judge/judge_pilot_A_v2.json (labels + reasons)

Writes pilot_score.json and prints the pilot summary.  Pilot-only: not gold,
effective=false, must not be merged with v3.4 provisional gold.
"""
from __future__ import annotations

import json
import pathlib
from typing import Any

PILOT_DIR = pathlib.Path(__file__).resolve().parent
JUDGE_DIR = PILOT_DIR / "judge"
OUT = PILOT_DIR / "pilot_score.json"

JUDGE_FILES = {
    "A_v6": JUDGE_DIR / "judge_pilot_A_v6.json",
    "A_v2": JUDGE_DIR / "judge_pilot_A_v2.json",
}
LABELS = ("supported", "partial", "unsupported", "unclear")


def _read(path: pathlib.Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    packet = _read(PILOT_DIR / "pilot_packet.json")
    claims = {c["claim_id"]: c for c in packet["claims"]}
    judge_labels: dict[str, dict[str, str]] = {}
    judge_reasons: dict[str, dict[str, str]] = {}
    for key, path in JUDGE_FILES.items():
        payload = _read(path)
        judge_labels[key] = {str(k): str(v) for k, v in payload.get("labels", {}).items()}
        judge_reasons[key] = {str(k): str(v) for k, v in payload.get("reasons", {}).items()}

    rows: list[dict[str, Any]] = []
    for cid, c in claims.items():
        row = {
            "claim_id": cid,
            "pilot_kind": c["pilot_kind"],
            "slice": c["slice"],
            "expected_label": c["expected_label"],
            "distortion_type": c.get("distortion_type", ""),
            "rebuilt_from": c.get("rebuilt_from", ""),
            "claim_text": c["claim_text"],
            "evidence_text": c["evidence_text"],
            "summary_span": c.get("summary_span", ""),
        }
        for j in JUDGE_FILES:
            row[f"{j}_label"] = judge_labels[j].get(cid, "MISSING")
            row[f"{j}_reason"] = judge_reasons[j].get(cid, "")
        row["agree"] = row["A_v6_label"] == row["A_v2_label"]
        rows.append(row)

    def subset(kind: str) -> list[dict[str, Any]]:
        return [r for r in rows if r["pilot_kind"] == kind]

    v = subset("v_control")
    rebuilt = subset("rebuilt")
    bclass = subset("bclass")

    def dist(row: list[dict[str, Any]], judge: str, expected: str) -> dict[str, int]:
        out = {lab: 0 for lab in LABELS}
        for r in row:
            out[r[f"{judge}_label"]] = out.get(r[f"{judge}_label"], 0) + 1
        return out

    summary: dict[str, Any] = {
        "pilot_only": True, "not_gold": True, "effective": False,
        "n_total": len(rows),
        "by_kind": {k: len(v) for k, v in (("v_control", v), ("rebuilt", rebuilt), ("bclass", bclass))},
    }

    # V control: short-circuit must be 100/100 supported on both judges.
    summary["v_control"] = {}
    for j in JUDGE_FILES:
        supported = sum(1 for r in v if r[f"{j}_label"] == "supported")
        summary["v_control"][j] = {"supported": supported, "n": len(v), "rate": supported / len(v)}

    # Rebuilt: expected supported.
    summary["rebuilt"] = {}
    for j in JUDGE_FILES:
        hit = sum(1 for r in rebuilt if r[f"{j}_label"] == "supported")
        summary["rebuilt"][j] = {
            "supported": hit, "n": len(rebuilt), "hit_rate": hit / len(rebuilt),
            "dist": dist(rebuilt, j, "supported"),
        }

    # B class: expected unsupported.
    summary["bclass"] = {}
    for j in JUDGE_FILES:
        caught = sum(1 for r in bclass if r[f"{j}_label"] == "unsupported")
        summary["bclass"][j] = {
            "unsupported": caught, "n": len(bclass), "capture_rate": caught / len(bclass),
            "dist": dist(bclass, j, "unsupported"),
        }
    # B breakdown by subtype.
    by_subtype: dict[str, dict[str, Any]] = {}
    for r in bclass:
        st = r["distortion_type"]
        by_subtype.setdefault(st, []).append(r)
    subtype_report: dict[str, Any] = {}
    for st, rs in sorted(by_subtype.items()):
        subtype_report[st] = {"n": len(rs)}
        for j in JUDGE_FILES:
            subtype_report[st][j] = {lab: sum(1 for r in rs if r[f"{j}_label"] == lab) for lab in LABELS}
    summary["bclass_by_subtype"] = subtype_report

    # Agreement over all 130 and over N layer (30).
    def agree_rate(rs: list[dict[str, Any]]) -> dict[str, Any]:
        agree = sum(1 for r in rs if r["agree"])
        return {"agree": agree, "n": len(rs), "rate": agree / len(rs)}

    summary["agreement"] = {"all": agree_rate(rows), "n_layer": agree_rate(rebuilt + bclass)}

    # N-layer disagreement / off-expected table.
    n_rows = rebuilt + bclass
    off_expected: list[dict[str, Any]] = []
    for r in n_rows:
        judges_off = [j for j in JUDGE_FILES if r[f"{j}_label"] != r["expected_label"]]
        if judges_off or not r["agree"]:
            off_expected.append({
                "claim_id": r["claim_id"], "pilot_kind": r["pilot_kind"],
                "distortion_type": r["distortion_type"], "expected": r["expected_label"],
                "A_v6": r["A_v6_label"], "A_v2": r["A_v2_label"],
                "agree": r["agree"], "off_judges": judges_off,
                "A_v6_reason": r["A_v6_reason"], "A_v2_reason": r["A_v2_reason"],
                "claim_text": r["claim_text"], "evidence_text": r["evidence_text"],
                "summary_span": r["summary_span"],
            })
    summary["n_layer_off_expected"] = off_expected

    OUT.write_text(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

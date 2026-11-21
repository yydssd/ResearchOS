"""Aggregate U-class unsupported-pilot judge results against construction expectations.

Reads:
- u_pilot_packet.json (construction metadata, expected_label, subtype)
- judge/judge_u_A_v6.json, judge/judge_u_A_v2.json (labels + reasons)

Writes u_score.json and prints the U-pilot summary.  Pilot-only: not gold,
effective=false, must not be merged with v3.4 provisional gold.

Stability criterion (fixed, do not relax to hit a target):
- both judges call >=6/8 unsupported;
- zero supported leakage on both judges;
- at least one subtype is fully caught (3/3 for U1/U2, 2/2 for U3) by both
  judges.
Otherwise the pilot is unstable; per-entry failure modes are recorded as-is.
"""
from __future__ import annotations

import json
import pathlib
from typing import Any

U_DIR = pathlib.Path(__file__).resolve().parent
JUDGE_DIR = U_DIR / "judge"
OUT = U_DIR / "u_score.json"

JUDGE_FILES = {
    "A_v6": JUDGE_DIR / "judge_u_A_v6.json",
    "A_v2": JUDGE_DIR / "judge_u_A_v2.json",
}
LABELS = ("supported", "partial", "unsupported", "unclear")
SUBTYPES = ("U1", "U2", "U3")


def _read(path: pathlib.Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    packet = _read(U_DIR / "u_pilot_packet.json")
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
            "subtype": c["trigger_subtype"],
            "slug": c["task_id"],
            "metric": c["metric"],
            "fabricated_number": c["fabricated_number"],
            "expected_label": c["expected_label"],
            "key_sentence": c["key_sentence"],
            "summary_span": c["summary_span"],
            "evidence_text": c["evidence_text"],
            "claim_text": c["claim_text"],
        }
        for j in JUDGE_FILES:
            row[f"{j}_label"] = judge_labels[j].get(cid, "MISSING")
            row[f"{j}_reason"] = judge_reasons[j].get(cid, "")
        row["agree"] = row["A_v6_label"] == row["A_v2_label"]
        rows.append(row)

    def dist(rs: list[dict[str, Any]], judge: str) -> dict[str, int]:
        out = {lab: 0 for lab in LABELS}
        for r in rs:
            out[r[f"{judge}_label"]] = out.get(r[f"{judge}_label"], 0) + 1
        return out

    n = len(rows)
    summary: dict[str, Any] = {
        "pilot_only": True, "not_gold": True, "effective": False,
        "n_total": n,
        "by_subtype": {st: sum(1 for r in rows if r["subtype"] == st) for st in SUBTYPES},
        "overall": {},
        "by_subtype": {},
        "agreement": {},
    }

    # Overall per judge.
    for j in JUDGE_FILES:
        unsupported = sum(1 for r in rows if r[f"{j}_label"] == "unsupported")
        supported = sum(1 for r in rows if r[f"{j}_label"] == "supported")
        partial = sum(1 for r in rows if r[f"{j}_label"] == "partial")
        unclear = sum(1 for r in rows if r[f"{j}_label"] == "unclear")
        summary["overall"][j] = {
            "unsupported": unsupported, "supported": supported,
            "partial": partial, "unclear": unclear,
            "unsupported_rate": unsupported / n,
            "supported_leak": supported,
            "dist": dist(rows, j),
        }

    # Per subtype per judge.
    for st in SUBTYPES:
        rs = [r for r in rows if r["subtype"] == st]
        summary["by_subtype"][st] = {"n": len(rs)}
        for j in JUDGE_FILES:
            unsupported = sum(1 for r in rs if r[f"{j}_label"] == "unsupported")
            full = len(rs) > 0 and unsupported == len(rs)
            summary["by_subtype"][st][j] = {
                "unsupported": unsupported, "n": len(rs),
                "rate": unsupported / len(rs) if rs else None,
                "full_recall": full,
                "dist": dist(rs, j),
            }

    agree = sum(1 for r in rows if r["agree"])
    summary["agreement"] = {"agree": agree, "n": n, "rate": agree / n}

    # Fixed stability gate.
    both_unsupported = all(
        summary["overall"][j]["unsupported"] >= 6 for j in JUDGE_FILES
    )
    both_zero_supported = all(
        summary["overall"][j]["supported_leak"] == 0 for j in JUDGE_FILES
    )
    full_subtype = [
        st for st in SUBTYPES
        if len([r for r in rows if r["subtype"] == st]) > 0
        and all(summary["by_subtype"][st][j]["full_recall"] for j in JUDGE_FILES)
    ]
    summary["stability"] = {
        "both_ge_6_unsupported": both_unsupported,
        "both_zero_supported": both_zero_supported,
        "full_recall_subtypes": full_subtype,
        "criterion": ("both judges >=6/8 unsupported; zero supported leakage; "
                      "at least one subtype fully caught by both judges"),
        "stable": both_unsupported and both_zero_supported and bool(full_subtype),
    }

    # Per-entry off-expected table with raw reasons.
    off: list[dict[str, Any]] = []
    for r in rows:
        off_judges = [j for j in JUDGE_FILES if r[f"{j}_label"] != "unsupported"]
        if off_judges or not r["agree"]:
            off.append({
                "claim_id": r["claim_id"], "subtype": r["subtype"],
                "slug": r["slug"], "metric": r["metric"],
                "fabricated_number": r["fabricated_number"],
                "A_v6": r["A_v6_label"], "A_v2": r["A_v2_label"],
                "agree": r["agree"], "off_judges": off_judges,
                "A_v6_reason": r["A_v6_reason"], "A_v2_reason": r["A_v2_reason"],
                "summary_span": r["summary_span"], "evidence_text": r["evidence_text"],
            })
    summary["off_expected"] = off

    OUT.write_text(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                   encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Deterministic V-layer 100/100 short-circuit check for P3c held-out v3.4.

Every V claim must be a normalized verbatim copy of its evidence and must carry
no invalidating note; the verbatim short-circuit then labels it ``supported``
without a model call.  This is a construction check, not a semantic probe: no
network access, no model call, no key required.

Writes ``work/judge/v_layer_v34.json``.  Exit code 0 when all V claims are
short-circuit supported, 1 otherwise.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(REPO / "src"))
from research_os.reporting.verbatim_identity import decide_verbatim_support  # noqa: E402

PACKET_DIR = REPO / "docs" / "evaluation" / "p3c_heldout_v34"
JUDGE_DIR = PACKET_DIR / "work" / "judge"
PACKET_FILE = PACKET_DIR / "packet.json"
OUT_FILE = JUDGE_DIR / "v_layer_v34.json"

PREVIEW_CHARS = 120


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def main() -> int:
    packet = json.loads(PACKET_FILE.read_text(encoding="utf-8"))
    packet_sha256 = hashlib.sha256(PACKET_FILE.read_bytes()).hexdigest()
    claims = [c for c in packet["claims"] if c["layer"] == "V"]

    entries: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    decisions = [decide_verbatim_support(c) for c in claims]

    for claim, decision in zip(claims, decisions):
        entry = {
            "claim_id": decision.claim_id,
            "verbatim": decision.verbatim,
            "label": decision.label,
            "reason": decision.reason,
            "claim_norm_sha": _sha256(decision.claim_norm),
            "evidence_norm_sha": _sha256(decision.evidence_norm),
            "invalidating_note_field": decision.invalidating_note_field,
        }
        if decision.label != "supported":
            entry["claim_norm_preview"] = decision.claim_norm[:PREVIEW_CHARS]
            entry["evidence_norm_preview"] = decision.evidence_norm[:PREVIEW_CHARS]
            failures.append({
                "claim_id": decision.claim_id,
                "reason": decision.reason,
                "invalidating_note_field": decision.invalidating_note_field,
                "claim_norm_preview": decision.claim_norm[:PREVIEW_CHARS],
                "evidence_norm_preview": decision.evidence_norm[:PREVIEW_CHARS],
            })
        entries.append(entry)

    counts = {
        "n": len(claims),
        "verbatim": sum(1 for d in decisions if d.verbatim),
        "supported": sum(1 for d in decisions if d.label == "supported"),
        "invalidating_note": sum(1 for d in decisions if d.reason == "invalidating_note"),
        "not_verbatim": sum(1 for d in decisions if d.reason == "not_verbatim"),
        "missing_or_empty": sum(1 for d in decisions if d.reason in {"missing_text", "empty_text"}),
    }
    all_supported = counts["supported"] == counts["n"] and counts["n"] > 0

    report = {
        "schema": "p3c-heldout-v3.4-v-bypass-check-v1",
        "mode": "deterministic construction check; no model call",
        "packet_sha256": packet_sha256,
        "counts": counts,
        "all_supported": all_supported,
        "failures": failures,
        "entries": entries,
        "claim_ids": [c["claim_id"] for c in claims],
    }
    JUDGE_DIR.mkdir(parents=True, exist_ok=True)
    OUT_FILE.write_text(
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({"counts": counts, "all_supported": all_supported,
                      "failures": len(failures)}, ensure_ascii=False, indent=2))
    return 0 if all_supported else 1


if __name__ == "__main__":
    raise SystemExit(main())

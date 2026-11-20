"""Deterministic V-layer check for P3c held-out v3.2.

Every V claim must be a normalized verbatim copy of its evidence and must have
no invalidating note; then the verbatim short-circuit labels it ``supported``
without a model call. This is a construction check, not a semantic probe.

Writes ``probe_v32/v_layer_v32.json``.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / "src"))
from research_os.reporting.verbatim_identity import decide_verbatim_support  # noqa: E402

PACKET_DIR = REPO / "docs" / "evaluation" / "p3c_heldout_v3"
PROBE_DIR = PACKET_DIR / "probe_v32"


def main() -> int:
    packet = json.loads((PACKET_DIR / "packet.json").read_text(encoding="utf-8"))
    claims = [c for c in packet["claims"] if c["layer"] == "V"]
    decisions = [decide_verbatim_support(c) for c in claims]
    counts = {
        "n": len(claims),
        "verbatim": sum(1 for d in decisions if d.verbatim),
        "supported": sum(1 for d in decisions if d.label == "supported"),
        "invalidating_note": sum(1 for d in decisions if d.reason == "invalidating_note"),
        "not_verbatim": sum(1 for d in decisions if d.reason == "not_verbatim"),
        "missing_or_empty": sum(1 for d in decisions if d.reason in {"missing_text", "empty_text"}),
    }
    failures = [
        {"claim_id": d.claim_id, "reason": d.reason, "note_field": d.invalidating_note_field}
        for d in decisions if d.label != "supported"
    ]
    report = {
        "schema": "p3c-heldout-v3.2-v-bypass-check-v1",
        "mode": "deterministic construction check; no model call",
        "counts": counts,
        "all_supported": counts["supported"] == counts["n"] and counts["n"] > 0,
        "failures": failures,
        "claim_ids": [c["claim_id"] for c in claims],
    }
    (PROBE_DIR / "v_layer_v32.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"counts": counts, "all_supported": report["all_supported"]},
                     ensure_ascii=False, indent=2))
    return 0 if report["all_supported"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

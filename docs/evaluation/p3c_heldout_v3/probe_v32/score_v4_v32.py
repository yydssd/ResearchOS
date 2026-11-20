"""Score the post-hoc A v4 probe against current and candidate-corrected gold.

POST_HOC: A v4's three new rules were written after inspecting the same 53
labels. This score is diagnostic only and must never be reported as a gate pass.
"""
from __future__ import annotations

import json
from pathlib import Path
import sys

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_gold_v32 as audit  # noqa: E402

PROBE_DIR = REPO / "docs" / "evaluation" / "p3c_heldout_v3" / "probe_v32"


def main() -> int:
    packet = json.loads((PROBE_DIR.parent / "packet.json").read_text(encoding="utf-8"))
    n_claims = [c for c in packet["claims"] if c["layer"] == "N"]
    rows = {r["claim_id"]: r for r in __import__("csv").DictReader(
        (PROBE_DIR.parent / "annotation_sheet_n_v3.csv").open(encoding="utf-8-sig"))}
    current = {cid: r["label"].strip().lower() for cid, r in rows.items()
               if r["label"].strip().lower() in audit.LABELS}
    corrected = dict(current)
    for cand in audit.CANDIDATES:
        corrected[cand["claim_id"]] = cand["proposed"]
    ids = [c["claim_id"] for c in n_claims if c["claim_id"] in current]
    jmap = {str(k): str(v) for k, v in json.loads(
        (PROBE_DIR / "judge_A_v4_v32.json").read_text(encoding="utf-8"))["labels"].items()}

    result = {
        "schema": "p3c-heldout-v3.2-a-v4-posthoc-score-v1",
        "mode": "POST_HOC / NOT_A_GATE",
        "profile": "strict-a-v4",
        "n": len(ids),
        "current_gold": audit._score(current, jmap, ids),
        "candidate_corrected_gold": audit._score(corrected, jmap, ids),
        "note": ("A v4 adds universal-scope, absent-number and caption-only rules "
                 "identified from this same batch. It can guide a fresh packet, "
                 "but cannot be used as held-out evidence."),
    }
    (PROBE_DIR / "score_v4_v32.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    lines = [
        "# A v4 — Post-hoc Score (NOT A GATE)",
        "",
        "A v4 adds three evidence-only rules identified from the v3.2 audit. It is "
        "evaluated on the same 60 labels, so this is **post-hoc**, not held-out.",
        "",
        "| Gold | Agree | Supported | Partial | Unsupported | Specificity | Balanced |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for name, block in (("current", result["current_gold"]),
                        ("candidate-corrected", result["candidate_corrected_gold"])):
        lines.append(
            f"| {name} | {block['agreement']['count']}/{block['n']} "
            f"({block['agreement']['ratio']:.4f}) | "
            f"{block['recalls']['supported']['correct']}/{block['recalls']['supported']['total']} | "
            f"{block['recalls']['partial']['correct']}/{block['recalls']['partial']['total']} | "
            f"{block['recalls']['unsupported']['correct']}/{block['recalls']['unsupported']['total']} | "
            f"{block['supported_specificity']['correct']}/{block['supported_specificity']['total']} | "
            f"{block['balanced_accuracy']} |")
    lines.append("")
    (PROBE_DIR / "score_v4_v32.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

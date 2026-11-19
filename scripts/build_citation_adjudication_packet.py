"""Build the 16-item adjudication packet for citation calibration disagreements.

The packet shows both the original judge A label and the independent subagent
label.  A third adjudicator must choose one label from the same four-class
scheme, with a short reason.  No API calls.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

DEFAULT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PACKET = DEFAULT_ROOT / "docs" / "evaluation" / "citation-calibration-50" / "packet.json"
DEFAULT_COMPARISON = DEFAULT_ROOT / "reports" / "p8-closeout-p8-real" / "calibration_comparison.json"
DEFAULT_SUBAGENT = DEFAULT_ROOT / "docs" / "evaluation" / "citation-calibration-50" / "labels_subagent.json"
DEFAULT_OUT = DEFAULT_ROOT / "docs" / "evaluation" / "citation-calibration-50" / "adjudication_packet.json"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packet", type=Path, default=DEFAULT_PACKET)
    parser.add_argument("--comparison", type=Path, default=DEFAULT_COMPARISON)
    parser.add_argument("--subagent", type=Path, default=DEFAULT_SUBAGENT)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    packet = json.loads(args.packet.read_text(encoding="utf-8"))
    by_id = {item["item_id"]: item for item in packet["items"]}
    comparison = json.loads(args.comparison.read_text(encoding="utf-8"))
    subagent = {
        row["item_id"]: row
        for row in json.loads(args.subagent.read_text(encoding="utf-8"))["labels"]
    }

    items = []
    for row in comparison["disagreements"]:
        item_id = row["item_id"]
        source = by_id[item_id]
        items.append(
            {
                "item_id": item_id,
                "task_id": source["task_id"],
                "claim_text": source["claim_text"],
                "evidence_text": source["evidence_text"],
                "evidence_meta": source["evidence_meta"],
                "claim_scope": source["claim_scope"],
                "claim_conditions": source["claim_conditions"],
                "judge_a_label": row["judge_a_label"],
                "subagent_label": row["subagent_label"],
                "subagent_reason": subagent[item_id].get("reason", ""),
            }
        )

    if len(items) != len(comparison["disagreements"]):
        raise SystemExit("internal error: adjudication item count mismatch")

    args.out.write_text(
        json.dumps(
            {
                "packet_id": "citation-adjudication-16-v1",
                "source": "P1 calibration disagreements",
                "items": items,
                "label_definitions": packet["label_definitions"],
                "instructions": (
                    "For each item, read the claim and evidence. Two prior labels are "
                    "shown: judge A and the independent subagent. Decide which label "
                    "(supported / partial / unclear / unsupported) is best under the "
                    "packet label definitions. Do not average the two; adjudicate from "
                    "the claim-evidence relation. Return exactly one label and a short "
                    "reason per item."
                ),
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"wrote {args.out} ({len(items)} items)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

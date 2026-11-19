"""Compare a third-pass adjudication with judge A and the independent subagent.

Offline only.  The adjudicator is not assumed to be ground truth; the goal is
to identify whether the 16 disagreements are boundary-definition problems or
claim-construction problems.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any

DEFAULT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PACKET = DEFAULT_ROOT / "docs" / "evaluation" / "citation-calibration-50" / "adjudication_packet.json"
DEFAULT_LABELS = DEFAULT_ROOT / "docs" / "evaluation" / "citation-calibration-50" / "adjudication_labels.json"
DEFAULT_OUT = DEFAULT_ROOT / "reports" / "p8-closeout-p8-real" / "adjudication_comparison.json"
LABELS = ("supported", "partial", "unclear", "unsupported")


def _kappa(pairs: list[tuple[str, str]]) -> float:
    n = len(pairs)
    if n == 0:
        return 0.0
    observed = sum(1 for a, b in pairs if a == b) / n
    gold = Counter(a for a, _ in pairs)
    pred = Counter(b for _, b in pairs)
    expected = sum((gold[label] / n) * (pred[label] / n) for label in LABELS)
    if expected == 1.0:
        return 1.0 if observed == 1.0 else 0.0
    return (observed - expected) / (1 - expected)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packet", type=Path, default=DEFAULT_PACKET)
    parser.add_argument("--labels", type=Path, default=DEFAULT_LABELS)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    packet = json.loads(args.packet.read_text(encoding="utf-8"))
    by_id = {item["item_id"]: item for item in packet["items"]}
    labels = {
        row["item_id"]: row["label"]
        for row in json.loads(args.labels.read_text(encoding="utf-8"))["labels"]
    }
    if set(labels) != set(by_id):
        raise SystemExit("adjudication labels do not match packet ids")

    judge_pairs = []
    subagent_pairs = []
    rows: list[dict[str, Any]] = []
    for item_id in sorted(by_id):
        item = by_id[item_id]
        third = labels[item_id]
        judge_pairs.append((item["judge_a_label"], third))
        subagent_pairs.append((item["subagent_label"], third))
        rows.append(
            {
                "item_id": item_id,
                "judge_a_label": item["judge_a_label"],
                "subagent_label": item["subagent_label"],
                "third_label": third,
                "judge_agrees": item["judge_a_label"] == third,
                "subagent_agrees": item["subagent_label"] == third,
            }
        )

    n = len(rows)
    judge_agreement = sum(1 for row in rows if row["judge_agrees"]) / n
    subagent_agreement = sum(1 for row in rows if row["subagent_agrees"]) / n
    payload = {
        "n": n,
        "adjudicator": json.loads(args.labels.read_text(encoding="utf-8")).get("adjudicator"),
        "note": "third-pass labels are diagnostic, not ground truth",
        "judge_vs_third": {
            "agreement": judge_agreement,
            "cohen_kappa": _kappa(judge_pairs),
            "confusion": {
                "judge_" + gold: {third: sum(1 for g, t in judge_pairs if g == gold and t == third) for third in LABELS}
                for gold in LABELS
            },
        },
        "subagent_vs_third": {
            "agreement": subagent_agreement,
            "cohen_kappa": _kappa(subagent_pairs),
            "confusion": {
                "subagent_" + gold: {third: sum(1 for g, t in subagent_pairs if g == gold and t == third) for third in LABELS}
                for gold in LABELS
            },
        },
        "third_counts": dict(Counter(labels.values())),
        "rows": rows,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: payload[k] for k in ("n", "third_counts", "judge_vs_third", "subagent_vs_third")}, ensure_ascii=False, indent=2))
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

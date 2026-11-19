"""Compare the blinded 50-item subagent labels with the original judge A labels.

Computes agreement, Cohen's kappa (4 classes), confusion counts, and a list of
disagreements.  This is an offline calibration check; it does not call an API
and does not modify the packet.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any

DEFAULT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_LABELS = DEFAULT_ROOT / "docs" / "evaluation" / "citation-calibration-50" / "labels_subagent.json"
DEFAULT_GOLD = DEFAULT_ROOT / "reports" / "p8-closeout-p8-real" / "calibration_private_gold.json"
DEFAULT_OUT = DEFAULT_ROOT / "reports" / "p8-closeout-p8-real" / "calibration_comparison.json"
LABELS = ("supported", "partial", "unclear", "unsupported")


def _load_labels(path: Path) -> dict[str, dict[str, Any]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = data.get("labels", [])
    by_id = {row["item_id"]: row for row in rows}
    if len(by_id) != len(rows):
        raise SystemExit("duplicate item_id in labels file")
    return by_id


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
    parser.add_argument("--labels", type=Path, default=DEFAULT_LABELS)
    parser.add_argument("--gold", type=Path, default=DEFAULT_GOLD)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    labels = _load_labels(args.labels)
    gold_payload = json.loads(args.gold.read_text(encoding="utf-8"))
    gold = {row["item_id"]: row["judge_a_label"] for row in gold_payload["items"]}
    if set(labels) != set(gold):
        missing = sorted(set(gold) - set(labels))
        extra = sorted(set(labels) - set(gold))
        raise SystemExit(f"item_id mismatch; missing={missing[:5]} extra={extra[:5]}")

    pairs: list[tuple[str, str]] = []
    disagreements: list[dict[str, Any]] = []
    for item_id in sorted(gold):
        pred = labels[item_id]["label"]
        if pred not in LABELS:
            raise SystemExit(f"invalid label {pred!r} for {item_id}")
        pairs.append((gold[item_id], pred))
        if gold[item_id] != pred:
            disagreements.append(
                {
                    "item_id": item_id,
                    "judge_a_label": gold[item_id],
                    "subagent_label": pred,
                    "subagent_reason": labels[item_id].get("reason", ""),
                }
            )

    n = len(pairs)
    agreement = sum(1 for a, b in pairs if a == b) / n
    kappa = _kappa(pairs)
    confusion: dict[str, dict[str, int]] = {g: {p: 0 for p in LABELS} for g in LABELS}
    for g, p in pairs:
        confusion[g][p] += 1

    result = {
        "n": n,
        "judge_a_counts": dict(Counter(g for g, _ in pairs)),
        "subagent_counts": dict(Counter(p for _, p in pairs)),
        "agreement": agreement,
        "cohen_kappa": kappa,
        "confusion": confusion,
        "disagreements": disagreements,
        "gate": (
            "kappa >= 0.70: model judge may be used as a primary label; "
            "0.60 <= kappa < 0.70: screening only; "
            "kappa < 0.60: do not treat judge labels as a primary metric"
        ),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("n", "agreement", "cohen_kappa", "disagreements")}, ensure_ascii=False, indent=2))
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

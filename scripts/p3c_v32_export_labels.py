"""Export the canonical 60-row v3.2 N CSV to a compact labels JSON."""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", type=Path, required=True)
    parser.add_argument("--json", type=Path, required=True)
    args = parser.parse_args()
    rows = list(csv.DictReader(args.csv.open(encoding="utf-8-sig")))
    labels = {r["claim_id"]: r["label"].strip().lower() for r in rows}
    counts = dict(sorted(Counter(labels.values()).items()))
    payload = {
        "schema": "p3c-heldout-v3.2-labels-user-all60",
        "source": str(args.csv),
        "n": len(rows),
        "label_counts": counts,
        "labels": labels,
        "notes": {r["claim_id"]: r.get("notes", "") for r in rows if r.get("notes")},
    }
    args.json.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print({"n": len(rows), "counts": counts})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

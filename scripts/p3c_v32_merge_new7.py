"""Merge the filled 7-row v3.2 hardcase markdown into the canonical N CSV.

Accepts both ``- label:`` (current markdown) and ``- **label**:`` (older review
format). Does not overwrite other rows.
"""
from __future__ import annotations

import argparse
import csv
import re
from pathlib import Path

BLOCK = re.compile(r"^## (w3b:n:[^\n]+)\n", re.M)
LABEL = re.compile(r'- (?:\*\*)?label(?:\*\*)?:[ \t]*"?([A-Za-z]+)"?')
NOTES = re.compile(r'- (?:\*\*)?notes(?:\*\*)?:[ \t]*(.*)')


def parse(path: Path) -> dict[str, dict[str, str]]:
    text = path.read_text(encoding="utf-8")
    matches = list(BLOCK.finditer(text))
    out: dict[str, dict[str, str]] = {}
    for index, match in enumerate(matches):
        body = text[match.end(): matches[index + 1].start() if index + 1 < len(matches) else len(text)]
        label = LABEL.search(body)
        notes = NOTES.search(body)
        out[match.group(1).strip()] = {
            "label": label.group(1).strip().lower() if label else "",
            "notes": notes.group(1).strip().strip('"').strip() if notes else "",
        }
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--markdown", type=Path, required=True)
    parser.add_argument("--csv", type=Path, required=True)
    args = parser.parse_args()
    labels = parse(args.markdown)
    rows = list(csv.DictReader(args.csv.open(encoding="utf-8-sig")))
    changed = 0
    for row in rows:
        if row["claim_id"] in labels:
            row["label"] = labels[row["claim_id"]]["label"]
            row["notes"] = labels[row["claim_id"]]["notes"]
            changed += 1
    with args.csv.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print({"parsed": len(labels), "merged": changed,
           "labels": {k: v["label"] for k, v in labels.items()}})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

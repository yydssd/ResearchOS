"""Parse the filled v3 N annotation Markdown into a CSV/JSON label file.

The Markdown format is the one produced by the annotation review; this parser
accepts the user's filled file with `- **label**: "supported"` and notes.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter
from pathlib import Path

BLOCK = re.compile(r"^## (w3b:n:[^\n]+)\n", re.M)
LABEL = re.compile(r'- \*\*label\*\*:\s*"?([A-Za-z]+)"?')
NOTES = re.compile(r'- \*\*notes\*\*:\s*(.*)')


def parse(path: Path) -> list[dict[str, str]]:
    text = path.read_text(encoding="utf-8")
    matches = list(BLOCK.finditer(text))
    rows: list[dict[str, str]] = []
    for index, match in enumerate(matches):
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        block = text[start:end]
        label_match = LABEL.search(block)
        notes_match = NOTES.search(block)
        label = label_match.group(1).strip().lower() if label_match else ""
        notes = notes_match.group(1).strip() if notes_match else ""
        notes = notes.strip().strip('"').strip()
        rows.append({"claim_id": match.group(1).strip(), "label": label, "notes": notes})
    return rows


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("markdown", type=Path)
    parser.add_argument("--out-csv", type=Path, required=True)
    parser.add_argument("--out-json", type=Path, required=True)
    args = parser.parse_args()
    rows = parse(args.markdown)
    with args.out_csv.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=["claim_id", "label", "notes"], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    payload = {
        "schema": "p3c-heldout-v3-labels-user",
        "source": str(args.markdown),
        "n": len(rows),
        "label_counts": dict(sorted(Counter(row["label"] for row in rows).items())),
        "labels": {row["claim_id"]: {"label": row["label"], "notes": row["notes"]} for row in rows},
    }
    args.out_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"n": len(rows), "label_counts": payload["label_counts"]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

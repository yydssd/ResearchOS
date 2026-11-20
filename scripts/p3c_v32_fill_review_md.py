"""Fill labels/notes in a v3.2 review markdown from the canonical CSV.

Only rows whose claim_id is present in the CSV are updated; all other text is
left untouched. Useful for bringing `annotation_review_v3.md` in sync after the
7 fresh labels were added.
"""
from __future__ import annotations

import argparse
import csv
import re
from pathlib import Path

BLOCK = re.compile(r"^## (w3b:n:[^\n]+)\n", re.M)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--markdown", type=Path, required=True)
    parser.add_argument("--csv", type=Path, required=True)
    args = parser.parse_args()
    labels = {r["claim_id"]: (r["label"].strip(), r.get("notes", "").strip())
              for r in csv.DictReader(args.csv.open(encoding="utf-8-sig"))}
    text = args.markdown.read_text(encoding="utf-8")
    matches = list(BLOCK.finditer(text))
    pieces: list[str] = []
    cursor = 0
    updated = 0
    for index, match in enumerate(matches):
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        cid = match.group(1).strip()
        body = text[start:end]
        if cid in labels:
            label, notes = labels[cid]
            body = re.sub(r"- label:\s*.*", f"- label: {label}", body, count=1)
            body = re.sub(r"- notes:\s*.*", f"- notes: {notes}", body, count=1)
            updated += 1
        pieces.append(text[cursor:start] + body)
        cursor = end
    pieces.append(text[cursor:])
    args.markdown.write_text("".join(pieces), encoding="utf-8")
    print({"updated": updated})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

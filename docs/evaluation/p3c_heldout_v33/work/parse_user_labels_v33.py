"""Parse the user's annotated v3.3 markdown sheet (read-only)."""

import json
import re
from collections import Counter
from pathlib import Path

SHEET = Path(__file__).resolve().parents[1] / "annotation_sheet_n_v33.md"
OUT = Path(__file__).resolve().parent / "user_labels_parsed_v33.json"

SECTION = re.compile(r"^## (v33:[^\n]+)\n", re.M)
LABEL = re.compile(r"\*\*label\*\*:(.*)")
NOTES = re.compile(r"\*\*notes\*\*:(.*)")

text = SHEET.read_text(encoding="utf-8")
heads = list(SECTION.finditer(text))

rows = []
for i, m in enumerate(heads):
    cid = m.group(1).strip()
    body = text[m.end(): heads[i + 1].start() if i + 1 < len(heads) else len(text)]
    label_line = ""
    notes_line = ""
    for line in body.splitlines():
        if LABEL.search(line):
            label_line = LABEL.search(line).group(1)
        if NOTES.search(line):
            notes_line = NOTES.search(line).group(1)
    # strip surrounding quotes / punctuation the sheet adds
    raw = label_line.strip()
    norm = re.sub(r'[^A-Za-z]', '', raw).lower()
    if norm in {"supported"}:
        label = "supported"
    elif norm in {"partial"}:
        label = "partial"
    elif norm in {"unsupported"}:
        label = "unsupported"
    else:
        label = None
    notes = notes_line.strip().strip('"').strip()
    rows.append(
        {
            "claim_id": cid,
            "label_raw": raw,
            "label": label,
            "label_token": norm,
            "notes": notes,
        }
    )

counts = Counter(r["label"] for r in rows)
print("sections:", len(rows), "unique:", len({r["claim_id"] for r in rows}))
print("labels:", dict(counts))
print("token variants:", Counter(r["label_token"] for r in rows if r["label"] is None and r["label_token"]))
for r in rows:
    if r["label"] is None:
        print("UNRESOLVED:", r["claim_id"], repr(r["label_raw"]), "| notes:", r["notes"][:80])
print("--- with notes")
for r in rows:
    if r["notes"]:
        print(r["claim_id"], r["label"], "|", r["notes"][:160])

OUT.write_text(json.dumps({"schema": "p3c-v33-user-labels-parsed", "rows": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
print("written", OUT)

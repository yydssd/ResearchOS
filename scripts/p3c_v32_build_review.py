"""Build the full 60-row v3.2 review markdown from packet + canonical labels."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--packet", type=Path, required=True)
    parser.add_argument("--csv", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    packet = json.loads(args.packet.read_text(encoding="utf-8"))
    claims = [c for c in packet["claims"] if c["layer"] == "N"]
    rows = {r["claim_id"]: r for r in csv.DictReader(args.csv.open(encoding="utf-8-sig"))}
    lines = [
        "# P3c v3.2 N 层复核表（60 条，含 7 条新增 hardcase）",
        "",
        "标签：`supported` / `partial` / `unsupported` / `unclear`",
        "",
    ]
    for claim in claims:
        row = rows[claim["claim_id"]]
        lines += [
            f"## {claim['claim_id']}",
            "",
            f"- source: {claim.get('source_title', '')}",
            f"- claim: {claim['claim_text']}",
            f"- evidence: {claim['evidence_text']}",
            f"- label: {row['label'].strip()}",
            f"- notes: {row.get('notes', '').strip()}",
            "",
            "---",
            "",
        ]
    args.out.write_text("\n".join(lines), encoding="utf-8")
    print({"rows": len(claims), "out": str(args.out)})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Verify that every evidence object in a run database is locatable.

The MVP's core promise is "from a result you can cut back to the original
sentence". This checks the mechanical half of that promise: for each evidence
row, the stored character offsets into its chunk reproduce the evidence text
verbatim. It does NOT check that the quote semantically supports a claim - that
is the citation-support judge's job, and remains NOT_MEASURED unless run.

    python scripts/verify_run_traceability.py --db reports/mvp-fresh/check7.db

Exit code 1 if any evidence fails to cut back, so it can gate a regression.
"""

from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path


def check_traceability(con: sqlite3.Connection) -> tuple[dict[str, int], list[tuple]]:
    """Counts and failures for every evidence row in the connection."""
    con.row_factory = sqlite3.Row
    rows = con.execute(
        "select e.id, e.text, e.char_start, e.char_end, e.chunk_id, c.text as ctext "
        "from evidence e left join chunks c on e.chunk_id = c.id"
    ).fetchall()

    counts = {"total": len(rows), "offset_ok": 0, "mismatch": 0, "no_chunk": 0, "no_offsets": 0}
    failures: list[tuple] = []
    for r in rows:
        if r["ctext"] is None:
            counts["no_chunk"] += 1
            failures.append((r["id"], "no chunk"))
            continue
        start, end = r["char_start"], r["char_end"]
        if start is None or end is None:
            counts["no_offsets"] += 1
            failures.append((r["id"], "no offsets"))
            continue
        cut = r["ctext"][start:end]
        if cut.strip() == r["text"].strip():
            counts["offset_ok"] += 1
        else:
            counts["mismatch"] += 1
            failures.append((r["id"], repr(cut[:60]), repr(r["text"][:60])))
    return counts, failures


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", type=Path, required=True)
    parser.add_argument("--show", type=int, default=10, help="max mismatches to print")
    args = parser.parse_args()

    con = sqlite3.connect(args.db)
    counts, failures = check_traceability(con)

    print(f"evidence total      {counts['total']}")
    print(f"offset_ok           {counts['offset_ok']}")
    print(f"mismatch            {counts['mismatch']}")
    print(f"no_chunk            {counts['no_chunk']}")
    print(f"no_offsets          {counts['no_offsets']}")
    for item in failures[: args.show]:
        print("  FAIL", item)

    bad = counts["mismatch"] + counts["no_chunk"] + counts["no_offsets"]
    if bad:
        print(f"\n{bad} evidence object(s) not locatable.")
        return 1
    print("\nAll evidence objects cut back to their chunk text verbatim.")
    print("Locatability only; semantic citation support is NOT_MEASURED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
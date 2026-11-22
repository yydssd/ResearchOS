# -*- coding: utf-8 -*-
"""Compact candidate index listing for curation.

Usage: python list_candidates_v35.py <slug> [n_result n_mech n_trade n_scope n_own]
Prints: bucket [idx] first 110 chars.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CAND = ROOT / "work" / "candidates_v35"
BUCKETS = ["result_sentences", "mechanism_or_caption", "tradeoff_or_condition",
           "scope_statements", "own_name_sentences"]


def main():
    slug = sys.argv[1]
    caps = [int(x) for x in sys.argv[2:7]] if len(sys.argv) > 2 else [20, 12, 10, 12, 10]
    lines = (CAND / (slug + ".txt")).read_text(encoding="utf-8").splitlines()
    cur, n = None, 0
    for line in lines:
        if line.startswith("## "):
            cur = line[3:].split(" ")[0]
            n = 0
            print("\n##", cur)
            continue
        if not line.startswith("[") or cur is None:
            continue
        n += 1
        if n > caps[BUCKETS.index(cur)]:
            continue
        m = re.match(r"\[\s*(\d+)\] (p\.\S+) .*? \| (.*)$", line)
        if not m:
            continue
        idx, page, text = m.group(1), m.group(2), m.group(3)
        print("%3s %-5s %s" % (idx, page, text[:110]))


if __name__ == "__main__":
    main()

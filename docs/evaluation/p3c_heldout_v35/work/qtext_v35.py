# -*- coding: utf-8 -*-
"""Query helper: print sentences of one paper matching a regex.

Usage: python qtext_v35.py <slug> <regex> [max]
Zero model API. Read-only.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TXT = ROOT / "text"
SENT_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9“(\[])")


def main():
    slug, pat = sys.argv[1], sys.argv[2]
    cap = int(sys.argv[3]) if len(sys.argv) > 3 else 40
    text = (TXT / (slug + ".txt")).read_text(encoding="utf-8")
    pos, n = 0, 0
    for p in SENT_SPLIT.split(text):
        i = text.find(p, pos)
        if i < 0:
            i = pos
        pos = i + len(p)
        if re.search(pat, p, re.I):
            marks = len(re.findall(r"\[\[PAGE", text[:i]))
            page = marks if marks else 1
            print("[p.%d %d-%d] %s" % (page, i, i + len(p), p[:600]))
            n += 1
            if n >= cap:
                break


if __name__ == "__main__":
    main()

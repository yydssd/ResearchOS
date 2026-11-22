# -*- coding: utf-8 -*-
"""Machine assist for the manual sister-paper review.

Compares v3.5 titles against the 22 hard-excluded papers and the 12 v3.4 seeds.
Reports token Jaccard and method-abbrev containment; a human still signs off in
SISTER_REVIEW_V35.md.
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REPO = ROOT.parents[2]

STOP = set("""a an the of for with and or to on in by from via using towards toward
is are be as at into over under this that these those we our its their""".split())


def tokens(t):
    words = re.findall(r"[a-z0-9]+", t.lower())
    return {w for w in words if w not in STOP and len(w) > 1}


def jac(a, b):
    A, B = tokens(a), tokens(b)
    return len(A & B) / max(1, len(A | B))


def main():
    v35 = json.loads((ROOT / "seeds_v35.json").read_text(encoding="utf-8"))["seeds"]
    v34 = json.loads((REPO / "docs/evaluation/p3c_heldout_v34/seeds_v34.json")
                     .read_text(encoding="utf-8"))["seeds"]
    excl = json.loads((REPO / "docs/evaluation/p3c_heldout_v34/work/exclusion_pool_v34.json")
                      .read_text(encoding="utf-8"))
    hard = [{"slug": h["slug"], "title": h["title"], "abbrev": ""} for h in excl["hard"]]
    prior = [{"slug": "v34:" + s["slug"], "title": s["title"],
              "abbrev": s.get("method_abbrev", "")} for s in v34]

    records = []
    for s in v35:
        neighbours = []
        for p in hard + prior:
            j = jac(s["title"], p["title"])
            ab = bool(p["abbrev"]) and (p["abbrev"].lower() in s["title"].lower()
                                        or s["method_abbrev"].lower() in p["title"].lower())
            if j >= 0.25 or ab:
                neighbours.append({"against": p["slug"], "title": p["title"],
                                   "jaccard": round(j, 3), "abbrev_overlap": ab})
        neighbours.sort(key=lambda x: -x["jaccard"])
        records.append({"slug": s["slug"], "title": s["title"],
                        "method_abbrev": s["method_abbrev"],
                        "neighbours": neighbours[:5],
                        "max_jaccard": neighbours[0]["jaccard"] if neighbours else 0.0})

    out = {"schema": "p3c-v35-sister-assist", "records": records}
    (HERE / "sister_review_v35.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    for r in records:
        print("%-20s maxJ=%.2f  %s" % (r["slug"], r["max_jaccard"],
              "; ".join("%s(%.2f%s)" % (n["against"], n["jaccard"], ",AB" if n["abbrev_overlap"] else "")
                        for n in r["neighbours"][:3])))


if __name__ == "__main__":
    main()

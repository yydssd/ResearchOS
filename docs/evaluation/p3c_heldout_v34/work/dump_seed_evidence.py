# -*- coding: utf-8 -*-
import json, os

base = r"D:\ResearchOS\docs\evaluation\p3c_heldout_v34"
d = json.load(open(os.path.join(base, "seeds_v34.json"), encoding="utf-8"))
out = []
for s in d["seeds"]:
    out.append("=" * 100)
    out.append("SLUG: %s | ABBREV: %s | title_contains: %s | domain: %s | task: %s" % (
        s["slug"], s["method_abbrev"], s["title_contains_abbrev"], s["domain"], s["task"]))
    out.append("TITLE: %s" % s["title"])
    for bucket in ["result_sentences", "mechanism_or_caption", "tradeoff_or_condition",
                   "scope_statements", "own_name_sentences"]:
        for i, x in enumerate(s[bucket], 1):
            out.append("[%s|%02d|%s|%d-%d] %s" % (
                bucket, i, x["locator"], x["char_start"], x["char_end"], x["text"]))
open(os.path.join(base, "work", "seed_evidence_dump.txt"), "w", encoding="utf-8").write("\n".join(out))
print("written", len(out), "lines")

# -*- coding: utf-8 -*-
import json, os, re, sys
from collections import Counter

base = r"D:\ResearchOS\docs\evaluation\p3c_heldout_v34"
sys.path.insert(0, os.path.join(base, "work"))
import plan_v34 as P

seeds = {s["slug"]: s for s in json.load(open(os.path.join(base, "seeds_v34.json"), encoding="utf-8"))["seeds"]}

v_count = Counter(); n_count = Counter(); htype = Counter(); per = {}
errors = []
for slug, refs in P.V_PLAN.items():
    s = seeds[slug]
    v_count[slug] = len(refs)
    for bucket, idx in refs:
        if idx > len(s[bucket]):
            errors.append(f"{slug} V ref out of range {bucket}#{idx}")
for slug, items in P.N_PLAN.items():
    s = seeds[slug]
    n_count[slug] = len(items)
    for kind, ht, ref, text in items:
        bucket, idx = ref
        if idx > len(s[bucket]):
            errors.append(f"{slug} N ref out of range {bucket}#{idx}")
        if kind == "hardcase":
            htype[ht] += 1
        if len(text.split()) < 12:
            errors.append(f"{slug} {kind} claim <12 words: {text[:50]}")
        if ht == "alias_swap" and not s["title_contains_abbrev"]:
            errors.append(f"{slug} alias_swap on plain-title seed")
        if ht == "alias_control" and s["title_contains_abbrev"]:
            errors.append(f"{slug} alias_control on abbrev-title seed")
    per[slug] = len(items)

print("V total:", sum(v_count.values()))
print("N total:", sum(n_count.values()))
print("hardcase:", dict(htype), "sum:", sum(htype.values()))
nat = sum(1 for items in P.N_PLAN.values() for k, *_ in items if k == "natural")
print("natural:", nat)
for slug in seeds:
    print(f"  {slug}: V={v_count[slug]} N={n_count[slug]} total={v_count[slug]+n_count[slug]}")
print("errors:", errors if errors else "none")

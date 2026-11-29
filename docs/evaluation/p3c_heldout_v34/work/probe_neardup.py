# -*- coding: utf-8 -*-
import json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
seeds = json.load(open(os.path.join(ROOT, "seeds_v34.json"), encoding="utf-8"))["seeds"]
pool = json.load(open(os.path.join(HERE, "exclusion_pool_v34.json"), encoding="utf-8"))

def norm(s):
    return re.sub(r"[^a-z0-9]+", "", (s or "").lower())

excl = [(h["source"], h["title"], h["title_key"], h["arxiv_id"]) for h in pool["hard"]]
for a in pool["advisory"]:
    if a["title_key"]:
        excl.append((a["source"], a["title"], a["title_key"], a["arxiv_id"]))

# arxiv id set
excl_ids = {h["arxiv_id"] for h in pool["hard"] if h["arxiv_id"]}
adv_ids = {a["arxiv_id"] for a in pool["advisory"] if a["arxiv_id"]}

issues = []
for s in seeds:
    k = norm(s["title"])
    aid = re.search(r"(\d{4}\.\d{4,5})", s["source_url"]).group(1)
    if aid in excl_ids:
        issues.append(("HARD-ID", s["slug"], aid))
    if aid in adv_ids:
        issues.append(("ADV-ID", s["slug"], aid))
    for src, t, ek, eid in excl:
        if not ek:
            continue
        if k == ek:
            issues.append(("EXACT-TITLE", s["slug"], src, t))
        elif len(k) >= 12 and len(ek) >= 12 and (k in ek or ek in k):
            issues.append(("SUBSTR-TITLE", s["slug"], src, t))

print("near-dup issues:", len(issues))
for i in issues:
    print(" ", i)

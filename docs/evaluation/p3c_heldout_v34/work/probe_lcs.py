# -*- coding: utf-8 -*-
import json, os, re, string, difflib

REPO = r"D:\ResearchOS"
ROOT = os.path.join(REPO, "docs", "evaluation", "p3c_heldout_v34")
_PUNCT = str.maketrans("", "", string.punctuation + "，。、；：！？“”‘’（）【】《》…—·")

def normalize(t):
    return re.sub(r"\s+", " ", str(t).lower().translate(_PUNCT)).strip()

old = {}
for name, rel in [("dev83", "p3c_expand/packet.json"), ("v2", "p3c_heldout_v2/packet.json"),
                  ("v32", "p3c_heldout_v3/packet.json"), ("v33", "p3c_heldout_v33/packet.json")]:
    old[name] = json.load(open(os.path.join(REPO, "docs", "evaluation", rel), encoding="utf-8"))["claims"]

old_corpus = {"claim": [], "ev": []}
for claims in old.values():
    for c in claims:
        if c.get("claim_text"):
            old_corpus["claim"].append(normalize(c["claim_text"]))
        if c.get("evidence_text"):
            old_corpus["ev"].append(normalize(c["evidence_text"]))

new = json.load(open(os.path.join(ROOT, "packet.json"), encoding="utf-8"))["claims"]

def lcs(a, b):
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    m = sm.find_longest_match(0, len(a), 0, len(b))
    return m.size, a[m.a:m.a+m.size]

rows = []
for c in new:
    for kind, key in [("claim", "claim_text"), ("ev", "evidence_text")]:
        n = normalize(c[key])
        best = (0, "", "")
        for o in old_corpus[kind]:
            size, frag = lcs(n, o)
            if size > best[0]:
                best = (size, frag, o[:60])
        if best[0] >= 20:
            rows.append((best[0], c["claim_id"], kind, best[1][:70], best[2]))

rows.sort(reverse=True)
print("records with LCS >=20:", len(rows))
for r in rows[:30]:
    print(f"  {r[0]:3d} {r[1]} [{r[2]}] {r[3]}")

# -*- coding: utf-8 -*-
import json, os, re, string, sys
from collections import Counter, defaultdict

REPO = r"D:\ResearchOS"
ROOT = os.path.join(REPO, "docs", "evaluation", "p3c_heldout_v34")
_PUNCT = str.maketrans("", "", string.punctuation + "，。、；：！？“”‘’（）【】《》…—·")

def normalize(t):
    return re.sub(r"\s+", " ", str(t).lower().translate(_PUNCT)).strip()

def grams(norm, n=20):
    if len(norm) < n:
        return {norm} if norm else set()
    return {norm[i:i+n] for i in range(len(norm)-n+1)}

old = {}
for name, rel in [("dev83", "p3c_expand/packet.json"), ("v2", "p3c_heldout_v2/packet.json"),
                  ("v32", "p3c_heldout_v3/packet.json"), ("v33", "p3c_heldout_v33/packet.json")]:
    p = os.path.join(REPO, "docs", "evaluation", rel)
    old[name] = json.load(open(p, encoding="utf-8"))["claims"]

old_claim_g = {k: set() for k in old}
old_ev_g = {k: set() for k in old}
old_claim_exact = {k: set() for k in old}
old_ev_exact = {k: set() for k in old}
for name, claims in old.items():
    for c in claims:
        if c.get("claim_text"):
            old_claim_exact[name].add(normalize(c["claim_text"]))
            old_claim_g[name] |= grams(normalize(c["claim_text"]))
        if c.get("evidence_text"):
            old_ev_exact[name].add(normalize(c["evidence_text"]))
            old_ev_g[name] |= grams(normalize(c["evidence_text"]))

new = json.load(open(os.path.join(ROOT, "packet.json"), encoding="utf-8"))["claims"]
exact_c = exact_e = 0
gram_examples = defaultdict(list)
for c in new:
    nc, ne = normalize(c["claim_text"]), normalize(c["evidence_text"])
    gc, ge = grams(nc), grams(ne)
    for name in old:
        if nc in old_claim_exact[name]:
            exact_c += 1
        if ne in old_ev_exact[name]:
            exact_e += 1
        hit = gc & old_claim_g[name]
        if hit:
            gram_examples[("claim", name, c["claim_id"])].append(sorted(hit)[:2])
        hit = ge & old_ev_g[name]
        if hit:
            gram_examples[("ev", name, c["claim_id"])].append(sorted(hit)[:2])

print("exact claim overlaps:", exact_c, "exact evidence overlaps:", exact_e)
print("gram-collided records:", len(gram_examples))
for k, v in list(gram_examples.items())[:25]:
    print(k[0], k[1], k[2])
    for g in v[0]:
        print("   >>", g[:80])

# frequency of collided grams across old corpus
freq = Counter()
for name in old:
    for g in old_claim_g[name] | old_ev_g[name]:
        freq[g] += 1
common = [g for g, n in freq.items() if n >= 3]
print("\ngrams appearing in >=3 old packets:", len(common))
for g in common[:10]:
    print("  ", g[:70])

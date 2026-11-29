# -*- coding: utf-8 -*-
"""Collect audit numbers for PACKET_AUDIT_V34.md (read-only probe)."""
import json
import os
import re
from collections import Counter, defaultdict

REPO = r"D:\ResearchOS"
ROOT = os.path.join(REPO, "docs", "evaluation", "p3c_heldout_v34")

packet = json.load(open(os.path.join(ROOT, "packet.json"), encoding="utf-8"))
claims = packet["claims"]
fig = packet["figure_table"]

digits = re.compile(r"\d+(?:\.\d+)?%?")

out = {}
out["n_claims"] = len(claims)
out["n_figure"] = len(fig)
out["layers"] = dict(Counter(c["layer"] for c in claims))
out["slices"] = dict(Counter(c["slice"] for c in claims if c["layer"] == "N"))
out["hardcase"] = dict(Counter(c["hardcase_type"] for c in claims if c["slice"] == "hardcase"))

per = defaultdict(lambda: {"all": 0, "V": 0, "N": 0})
for c in claims:
    per[c["task_id"]]["all"] += 1
    per[c["task_id"]][c["layer"]] += 1
out["per_slug"] = dict(per)

# excerpt containment
miss_excerpt = [c["claim_id"] for c in claims if c["evidence_text"] not in c["source_excerpt"]]
out["excerpt_missing_evidence"] = miss_excerpt

# number swaps: digit sets claim vs evidence
swaps = []
for c in claims:
    if c["hardcase_type"] == "number_swap":
        cd = digits.findall(c["claim_text"])
        ed = digits.findall(c["evidence_text"])
        swaps.append({"claim_id": c["claim_id"], "claim_digits": cd, "evidence_digits": ed,
                      "derived": c["derived_from_claim_id"]})
out["number_swaps"] = swaps

# alias swaps / controls
out["alias_swap"] = [{"claim_id": c["claim_id"], "derived": c["derived_from_claim_id"],
                      "claim_text": c["claim_text"]} for c in claims if c["hardcase_type"] == "alias_swap"]
out["alias_control"] = [{"claim_id": c["claim_id"], "derived": c["derived_from_claim_id"],
                         "claim_text": c["claim_text"]} for c in claims if c["hardcase_type"] == "alias_control"]

# verbatim layer
out["v_verbatim"] = sum(1 for c in claims if c["layer"] == "V" and c["verbatim"] and c["identity_reason"] == "verbatim_identity")
out["n_not_verbatim"] = sum(1 for c in claims if c["layer"] == "N" and not c["verbatim"] and c["identity_reason"] == "not_verbatim")

# context
out["context_before_missing"] = sum(1 for c in claims if not c["context_before"])
out["context_after_missing"] = sum(1 for c in claims if not c["context_after"])

# opener diversity
openers = Counter(re.sub(r"[^\w ]", "", c["claim_text"].lower()).split(" ")[0] for c in claims if c["claim_text"])
out["distinct_openers"] = len(openers)
out["top_openers"] = openers.most_common(8)

# figure inventory
out["figures"] = [{"claim_id": f["claim_id"], "page": f["page"], "screenshot": f["screenshot"],
                   "caption": f["evidence_text"][:80]} for f in fig]

print(json.dumps(out, ensure_ascii=False, indent=1))

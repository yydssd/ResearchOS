# -*- coding: utf-8 -*-
import json, os, csv, collections

base = r"D:\ResearchOS\docs\evaluation\p3c_heldout_v35"
packet = json.load(open(os.path.join(base, "work", "llm_tri_agent", "packet", "judge_A.json"), encoding="utf-8"))
out = json.load(open(os.path.join(base, "llm_tri_agent", "agent_C_labels.json"), encoding="utf-8"))

pkt_ids = [c["claim_id"] for c in packet["claims"]]
lab_ids = list(out["labels"].keys())
rsn_ids = list(out["reasons"].keys())

print("packet rows:", len(pkt_ids))
print("label rows:", len(lab_ids), "reason rows:", len(rsn_ids))
print("label id set == packet:", set(lab_ids) == set(pkt_ids))
print("reason id set == packet:", set(rsn_ids) == set(pkt_ids))
print("no duplicate labels:", len(lab_ids) == len(set(lab_ids)))
print("no duplicate reasons:", len(rsn_ids) == set(rsn_ids) if False else len(rsn_ids) == len(set(rsn_ids)))

legal = {"supported", "partial", "unsupported"}
bad = [k for k, v in out["labels"].items() if v not in legal]
print("illegal labels:", bad)

empty = [k for k, v in out["reasons"].items() if not v.strip()]
print("empty reasons:", empty)

over = [(k, len(v)) for k, v in out["reasons"].items() if len(v) > 80]
print("reasons >80 chars:", over)

c = collections.Counter(out["labels"].values())
print("counts:", dict(c), "sum:", sum(c.values()))
print("counts field:", out["counts"])
print("unclear_flagged:", out["unclear_flagged"])
print("annotated_rows:", out["annotated_rows"])
print("self_check:", out["self_check"])

# csv row count
with open(os.path.join(base, "human_blind_sheet_v35.csv"), encoding="utf-8") as f:
    rows = list(csv.reader(f))
print("csv data rows:", len(rows) - 1)

# unclear entries must carry prefix
for k in out["unclear_flagged"]:
    print("unclear reason prefix ok:", out["reasons"][k].startswith("unclear:"))

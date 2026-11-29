# -*- coding: utf-8 -*-
import json, io, csv, hashlib

PACKET = r"D:\ResearchOS\docs\evaluation\p3c_heldout_v35\work\llm_tri_agent\packet\judge_A.json"
SHEET = r"D:\ResearchOS\docs\evaluation\p3c_heldout_v35\human_blind_sheet_v35.csv"
OUT = r"D:\ResearchOS\docs\evaluation\p3c_heldout_v35\llm_tri_agent\agent_B_labels.json"

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(65536), b""):
            h.update(c)
    return h.hexdigest()

pkt = json.load(io.open(PACKET, encoding="utf-8"))
out = json.load(io.open(OUT, encoding="utf-8"))
pkt_ids = [c["claim_id"] for c in pkt["claims"]]

with io.open(SHEET, encoding="utf-8", newline="") as f:
    rows = list(csv.reader(f))
sheet_data_rows = len(rows) - 1

legal = {"supported", "partial", "unsupported"}
print("packet rows:", len(pkt_ids))
print("sheet data rows:", sheet_data_rows)
print("sheet sha256:", sha(SHEET))
print("packet sha256:", sha(PACKET))
print("label ids == packet ids (set):", set(out["labels"]) == set(pkt_ids))
print("reason ids == packet ids (set):", set(out["reasons"]) == set(pkt_ids))
print("no duplicate ids:", len(set(pkt_ids)) == len(pkt_ids))
print("labels legal:", all(v in legal for v in out["labels"].values()))
print("reasons nonempty:", all(r.strip() for r in out["reasons"].values()))
print("label/reason key match:", set(out["labels"]) == set(out["reasons"]))
print("counts:", out["counts"])
print("counts sum:", sum(out["counts"].values()))
print("annotated_rows:", out["annotated_rows"])
print("unclear:", out["unclear_flagged"])
print("schema:", out["schema"], "annotator:", out["annotator"])
# order check: output labels follow packet order
print("order matches packet:", list(out["labels"].keys()) == pkt_ids)

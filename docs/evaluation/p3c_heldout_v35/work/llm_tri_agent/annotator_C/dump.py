import json, os
base = r"D:\ResearchOS\docs\evaluation\p3c_heldout_v35"
packet = os.path.join(base, "work", "llm_tri_agent", "packet", "judge_A.json")
d = json.load(open(packet, encoding="utf-8"))
cs = d["claims"]
out = []
for c in cs:
    out.append("="*100)
    out.append(f"[{c['claim_id']}] task={c['task_id']}")
    out.append(f"TITLE: {c['source_title']}")
    out.append(f"SECTION: {c['section']}")
    out.append(f"CLAIM: {c['claim_text']}")
    out.append(f"EVIDENCE: {c['evidence_text']}")
    out.append(f"EXCERPT: {c['source_excerpt']}")
with open(os.path.join(os.path.dirname(__file__), "review_dump.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(out))
print("rows:", len(cs))
print("ids:", [c["claim_id"] for c in cs][:5], "...", [c["claim_id"] for c in cs][-3:])

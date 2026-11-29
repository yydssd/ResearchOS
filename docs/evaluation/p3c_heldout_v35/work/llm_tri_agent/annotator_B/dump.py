import json, io, os

p1 = r"D:\ResearchOS\docs\evaluation\p3c_heldout_v35\work\llm_tri_agent\packet\judge_A.json"
out = r"D:\ResearchOS\docs\evaluation\p3c_heldout_v35\work\llm_tri_agent\annotator_B"
os.makedirs(out, exist_ok=True)

d = json.load(io.open(p1, encoding="utf-8"))
cs = d["claims"]
batches = [cs[i:i+22] for i in range(0, len(cs), 22)]
for j, b in enumerate(batches):
    lines = []
    for c in b:
        lines.append("### " + c["claim_id"])
        lines.append("TITLE: " + str(c["source_title"]))
        lines.append("SECTION: " + str(c["section"]))
        lines.append("CLAIM: " + str(c["claim_text"]))
        lines.append("EVIDENCE: " + str(c["evidence_text"]))
        lines.append("")
    with io.open(os.path.join(out, "batch_%d.txt" % (j+1)), "w", encoding="utf-8") as f:
        f.write("\n\n".join(lines))
print("n=", len(cs), "batches=", len(batches))

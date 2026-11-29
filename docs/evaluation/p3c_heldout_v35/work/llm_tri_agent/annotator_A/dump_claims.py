import json, io, sys

PACKET = r"D:\ResearchOS\docs\evaluation\p3c_heldout_v35\work\llm_tri_agent\packet\judge_A.json"
OUT = r"D:\ResearchOS\docs\evaluation\p3c_heldout_v35\work\llm_tri_agent\annotator_A\claims_dump.txt"

with io.open(PACKET, encoding="utf-8") as f:
    j = json.load(f)

claims = j["claims"]
with io.open(OUT, "w", encoding="utf-8") as f:
    f.write(f"TOTAL={len(claims)}\n")
    for c in claims:
        f.write("=" * 100 + "\n")
        f.write(f"ID: {c['claim_id']}\n")
        f.write(f"TITLE: {c.get('source_title','')}\n")
        f.write(f"SECTION: {c.get('section','')}\n")
        f.write(f"CLAIM: {c['claim_text']}\n")
        f.write(f"EVIDENCE: {c['evidence_text']}\n")
        f.write(f"EXCERPT: {c.get('source_excerpt','')}\n")
print("wrote", OUT, len(claims))

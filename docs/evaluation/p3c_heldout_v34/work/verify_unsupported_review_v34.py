import json
from pathlib import Path

ROOT = Path(r"D:\ResearchOS\docs\evaluation\p3c_heldout_v34")
gold = json.loads((ROOT / "labels_ai_consensus_v34.json").read_text(encoding="utf-8"))
packet = json.loads((ROOT / "packet.json").read_text(encoding="utf-8"))
by = {c["claim_id"]: c for c in packet["claims"]}
rows = [r for r in gold["items"] if r["label"] == "unsupported"]
fields = ["claim_text", "evidence_text", "context_before", "context_sentence",
          "context_after", "source_title", "evidence_id", "section"]
nulls = [(r["claim_id"], k) for r in rows for k in fields if by[r["claim_id"]].get(k) in (None, "")]
md = (ROOT / "UNSUPPORTED_REVIEW_V34_FULL.md").read_text(encoding="utf-8")
print("rows", len(rows), "null fields", nulls)
print("h2 sections", md.count("\n## "), "unsupported labels", md.count("- **label**：`unsupported`"))
print("partial label present", "- **label**：`partial`" in md)
print("claim blocks", md.count("**claim_text（完整原文）**"),
      "evidence blocks", md.count("**evidence_text（完整原文）**"))
print("first 40 lines:")
print("\n".join(md.splitlines()[:30]))

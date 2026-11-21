"""Quick QC: claim sentences that end mid-sentence or have unbalanced brackets."""

import json
from pathlib import Path

P = Path(__file__).resolve().parents[1] / "packet.json"
claims = json.loads(P.read_text(encoding="utf-8"))["claims"]

bad = []
for c in claims:
    t = str(c["claim_text"]).strip()
    ends_ok = t.endswith((".", "!", "?", '."', ".)", "。"))
    balanced = t.count("(") == t.count(")") and t.count("[") == t.count("]")
    if not ends_ok or not balanced:
        bad.append((c["claim_id"], c["hardcase_type"], t[-100:]))

print("unterminated/unbalanced:", len(bad))
for cid, htype, tail in bad:
    print(f"{cid} | {htype} | ...{tail}")

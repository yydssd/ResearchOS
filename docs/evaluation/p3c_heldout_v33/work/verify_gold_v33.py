"""Independent recompute of v3.3 gold distributions (mention-fixed vs proposed).

Reads only the label files and packet; prints a matrix and verifies that the
proposed changes are internally consistent. Does not modify anything.
"""

import json
from collections import Counter
from pathlib import Path

V33 = Path(__file__).resolve().parents[1]
packet = json.loads((V33 / "packet.json").read_text(encoding="utf-8"))
by_id = {c["claim_id"]: c for c in packet["claims"] if c["layer"] == "N"}


def labels_of(doc: dict) -> dict[str, str]:
    return {r["claim_id"]: r["label"] for r in doc["rows"]}


def dist(labels: dict[str, str]) -> dict:
    counts = Counter(labels.values())
    matrix = {}
    for cid, c in by_id.items():
        htype = c.get("hardcase_type") or "natural"
        matrix.setdefault(htype, Counter())[labels[cid]] += 1
    return {
        "counts": {k: counts.get(k, 0) for k in ("supported", "partial", "unsupported")},
        "minority": len(labels) - counts.get("supported", 0),
        "matrix": {k: dict(v) for k, v in sorted(matrix.items())},
    }


mf = json.loads((V33 / "labels_gold_v33_mention_fixed.json").read_text(encoding="utf-8"))
pro = json.loads((V33 / "labels_gold_v33_proposed.json").read_text(encoding="utf-8"))

mf_labels = labels_of(mf)
pro_labels = labels_of(pro)

mf_dist = dist(mf_labels)
pro_dist = dist(pro_labels)

print("mention-fixed:", mf_dist["counts"], "minority", mf_dist["minority"])
print("proposed     :", pro_dist["counts"], "minority", pro_dist["minority"])
print("declared proposed:", pro.get("distribution", {}).get("counts"))
print("matrix proposed:", json.dumps(pro_dist["matrix"], ensure_ascii=False))

diffs = {cid: (mf_labels[cid], pro_labels[cid]) for cid in mf_labels if mf_labels[cid] != pro_labels[cid]}
print("label diffs vs mention-fixed:", len(diffs))
for cid, (a, b) in diffs.items():
    print(f"  {cid}: {a} -> {b}")

declared = pro.get("changes") or []
declared_ids = {c["claim_id"] for c in declared}
print("declared changes:", len(declared), "match recompute:", declared_ids == set(diffs))
missing = set(diffs) - declared_ids
extra = declared_ids - set(diffs)
if missing:
    print("  missing from changes[]:", sorted(missing))
if extra:
    print("  declared but no label change:", sorted(extra))

# invariant: alias_control must stay supported (they are the control pairs)
bad = [cid for cid, c in by_id.items() if c.get("hardcase_type") == "alias_control" and pro_labels[cid] != "supported"]
print("alias_control not supported:", bad)

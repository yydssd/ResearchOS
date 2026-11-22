import json
from pathlib import Path

here = Path(__file__).resolve().parent
a = json.loads((here / "labels_a.json").read_text(encoding="utf-8"))
b = json.loads((here / "labels_b.json").read_text(encoding="utf-8"))
packet = json.loads((here.parent.parent / "packet.json").read_text(encoding="utf-8"))
diffs = [cid for cid in a["labels"] if a["labels"][cid] != b["labels"][cid]]
claims = [c for c in packet["claims"] if c["claim_id"] in diffs]
d = here / "run_c"
d.mkdir(exist_ok=True)
(d / "judge_A.json").write_text(
    json.dumps({"schema": "p3c-v35-label-input", "claims": claims}, ensure_ascii=False, indent=1),
    encoding="utf-8")
(d / "judge_split.json").write_text(
    json.dumps({"double": diffs, "single": []}, ensure_ascii=False, indent=1), encoding="utf-8")
(d / "contrast_pairs.json").write_text('{"pairs":[]}', encoding="utf-8")
print(len(diffs), "diffs ->", d)

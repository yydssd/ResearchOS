# -*- coding: utf-8 -*-
"""Build the N-only labeling inputs for P3 (two independent runs).

Creates:
  work/labeling/run_a/judge_A.json + judge_split.json   (packet order, group 20)
  work/labeling/run_b/judge_A.json + judge_split.json   (shuffled order, group 40)
  work/labeling/id_map.json
"""
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACKET = ROOT / "packet.json"
OUT = ROOT / "work" / "labeling"


def main():
    packet = json.loads(PACKET.read_text(encoding="utf-8"))
    n_claims = [c for c in packet["claims"] if c["layer"] == "N"]
    assert len(n_claims) == 80
    ids = [c["claim_id"] for c in n_claims]

    for name, order in (("run_a", list(range(80))),
                        ("run_b", random.Random(20261122).sample(range(80), 80))):
        d = OUT / name
        d.mkdir(parents=True, exist_ok=True)
        claims = [n_claims[i] for i in order]
        (d / "judge_A.json").write_text(
            json.dumps({"schema": "p3c-v35-label-input",
                        "claims": claims}, ensure_ascii=False, indent=1),
            encoding="utf-8")
        (d / "judge_split.json").write_text(
            json.dumps({"double": ids, "single": []}, ensure_ascii=False, indent=1),
            encoding="utf-8")
        (d / "order.json").write_text(
            json.dumps({"order": [n_claims[i]["claim_id"] for i in order]},
                       ensure_ascii=False, indent=1), encoding="utf-8")

    id_map = {c["claim_id"]: {"task_id": c["task_id"], "slice": c["slice"],
                              "hardcase_type": c["hardcase_type"], "u_type": c["u_type"]}
              for c in n_claims}
    (OUT / "id_map.json").write_text(
        json.dumps(id_map, ensure_ascii=False, indent=1), encoding="utf-8")
    print("wrote", OUT)


if __name__ == "__main__":
    main()

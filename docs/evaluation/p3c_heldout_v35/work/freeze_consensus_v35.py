"""Freeze the v3.5 provisional AI gold from blind A/B labeling + C adjudication.

Inputs are the three label files produced by scripts/run_citation_judge_api.py.
The output is N-only (80 items), matching the v3.4 consensus shape, with the
v3.5 contract fields required by GATE_POLICY_V35.json.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
V35 = ROOT / "docs" / "evaluation" / "p3c_heldout_v35"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--packet", type=Path, default=V35 / "packet.json")
    parser.add_argument("--labels-a", type=Path, default=V35 / "work/labeling/labels_a.json")
    parser.add_argument("--labels-b", type=Path, default=V35 / "work/labeling/labels_b.json")
    parser.add_argument("--labels-c", type=Path, default=V35 / "work/labeling/labels_c.json")
    parser.add_argument("--id-map", type=Path, default=V35 / "work/labeling/id_map.json")
    parser.add_argument("--out", type=Path, default=V35 / "labels_ai_consensus_v35.json")
    args = parser.parse_args()

    packet = load(args.packet)
    a = load(args.labels_a)["labels"]
    b = load(args.labels_b)["labels"]
    c = load(args.labels_c)["labels"]
    id_map = load(args.id_map)

    n_claims = [x["claim_id"] for x in packet["claims"] if not x["claim_id"].startswith("v35:v:")]
    if len(n_claims) != 80:
        raise SystemExit(f"expected 80 N claims, got {len(n_claims)}")
    if set(a) != set(n_claims) or set(b) != set(n_claims):
        raise SystemExit("A/B labels do not cover exactly the 80 N claims")

    items = []
    for claim_id in n_claims:
        av, bv = a[claim_id], b[claim_id]
        if av == bv:
            label, source, reason = av, "ab_agree", None
        else:
            if claim_id not in c:
                raise SystemExit(f"disagreement without C label: {claim_id}")
            votes = collections.Counter([av, bv, c[claim_id]])
            label, count = votes.most_common(1)[0]
            if count < 2:
                raise SystemExit(f"no majority for {claim_id}: {av}/{bv}/{c[claim_id]}")
            source, reason = "adjudicated_c", load(args.labels_c)["reasons"].get(claim_id)
        meta = id_map[claim_id]
        provenance = "ab_agree" if source == "ab_agree" else "adjudicated"
        items.append(
            {
                "claim_id": claim_id,
                "task_id": meta["task_id"],
                "slice": meta["slice"],
                "hardcase_type": meta["hardcase_type"],
                "u_type": meta["u_type"],
                "a_label": av,
                "b_label": bv,
                "c_label": c.get(claim_id),
                "label": label,
                "provenance": provenance,
                "source": source,
                "labeler_ids": ["A", "B"] if provenance == "ab_agree" else ["A", "B", "C"],
                "labeled_at": str(date.today()),
                "adjudicator_reason": reason,
            }
        )

    counts = collections.Counter(x["label"] for x in items)
    hardcase = [x for x in items if x["slice"] == "hardcase"]
    hardcase_supported = sum(1 for x in hardcase if x["label"] == "supported")
    agree = sum(1 for x in items if x["source"] == "ab_agree")
    adjudicated = len(items) - agree

    out = {
        "schema": "p3c-v35-labels-ai-consensus",
        "labeler": "independent_agents",
        "human_confirmed": False,
        "status": "AI_CONSENSUS_PROVISIONAL_V6_BOUNDARY",
        "effective": False,
        "evidence_class": "PROVISIONAL_AI_GOLD",
        "label_mode": "V6_SINGLE_PROFILE",
        "profile": "strict-a-v6",
        "prompt_sha256": "0a99be2280d534a19ef779b835fe87f631022b9630d4ca94e7637d93c60db46c",
        "generated_at": str(date.today()),
        "derived_from": {
            "packet": "docs/evaluation/p3c_heldout_v35/packet.json",
            "packet_sha256": sha256(args.packet),
            "input_a": "docs/evaluation/p3c_heldout_v35/work/labeling/run_a",
            "input_b": "docs/evaluation/p3c_heldout_v35/work/labeling/run_b",
            "input_c": "docs/evaluation/p3c_heldout_v35/work/labeling/run_c",
            "a": "docs/evaluation/p3c_heldout_v35/work/labeling/labels_a.json",
            "b": "docs/evaluation/p3c_heldout_v35/work/labeling/labels_b.json",
            "c": "docs/evaluation/p3c_heldout_v35/work/labeling/labels_c.json",
            "id_map": "docs/evaluation/p3c_heldout_v35/work/labeling/id_map.json",
        },
        "agreement": {
            "n": len(items),
            "agree": agree,
            "rate": round(agree / len(items), 4),
            "adjudicated": adjudicated,
        },
        "counts": {
            "supported": counts.get("supported", 0),
            "partial": counts.get("partial", 0),
            "unsupported": counts.get("unsupported", 0),
        },
        "minority_count": counts.get("partial", 0) + counts.get("unsupported", 0),
        "hardcase_supported": {
            "count": hardcase_supported,
            "total": len(hardcase),
            "proportion": round(hardcase_supported / len(hardcase), 4),
        },
        "notes": [
            "两路独立 AI 标注（A/B）+ 第三路盲标裁决（C），模型均为 deepseek-flash，temperature=0，strict-a-v6 frozen prompt。",
            "本 gold 与 A_v6 同边界，属 rule-aligned independent labeling；PASS 只证明实现一致，不证明 v6 边界有效性。",
            "human_confirmed=false、effective=false；在用户一次性确认前不得升级为 effective。",
            "A_v2 profile 只作诊断，不参与本 gold 或门禁。",
        ],
        "items": items,
    }

    args.out.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {args.out}")
    print(
        f"counts={dict(counts)} agree={agree}/{len(items)} adjudicated={adjudicated} "
        f"hardcase_supported={hardcase_supported}/{len(hardcase)} sha={sha256(args.out)}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

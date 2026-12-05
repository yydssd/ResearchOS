"""Record the user's post-review adjudication of the 30-item citation review.

The user reviewed the nine human/AI disagreements and preferred the AI label.
This script makes that decision explicit and auditable. It does **not** turn the
result into a blind human calibration: the reviewer saw the AI labels, so the
adjudicated set is not usable for `citation_support=MEASURED`.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

LABELS = ("supported", "partial", "unsupported", "unclear")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--labels", type=Path, required=True)
    parser.add_argument("--key", type=Path, required=True)
    parser.add_argument("--prior-anchors", type=Path, default=None)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)

    labels = json.loads(args.labels.read_text(encoding="utf-8"))
    key = json.loads(args.key.read_text(encoding="utf-8"))
    if set(labels) != set(key):
        raise SystemExit(f"label/key mismatch: {sorted(set(labels) ^ set(key))}")

    final = {item: key[item]["ai_label"] for item in sorted(key)}
    disagreements = []
    for item in sorted(key):
        if labels[item] != key[item]["ai_label"]:
            disagreements.append(
                {
                    "review_id": item,
                    "item_id": key[item]["item_id"],
                    "system": key[item]["system"],
                    "task": key[item]["task"],
                    "human_label": labels[item],
                    "ai_label": key[item]["ai_label"],
                    "adjudicated_label": key[item]["ai_label"],
                }
            )

    anchors = {}
    if args.prior_anchors and args.prior_anchors.exists():
        doc = json.loads(args.prior_anchors.read_text(encoding="utf-8"))
        anchors = {row["item_id"]: row["label"] for row in doc.get("anchors", [])}
    anchor_conflicts = []
    for item, row in key.items():
        prior = anchors.get(row["item_id"])
        if prior and final[item] != prior:
            anchor_conflicts.append(
                {
                    "review_id": item,
                    "item_id": row["item_id"],
                    "final_label": final[item],
                    "prior_label": prior,
                }
            )

    payload = {
        "schema": "current-citation-user-adjudication-v1",
        "status": "USER_ADJUDICATED_AI_PREFERRED",
        "n": len(final),
        "decision": "The user reviewed all nine human/AI disagreements and preferred the AI label.",
        "blind_to_ai": False,
        "usable_for_calibration": False,
        "human_counts": dict(Counter(labels.values())),
        "ai_counts": dict(Counter(key[item]["ai_label"] for item in key)),
        "final_counts": dict(Counter(final.values())),
        "disagreements": disagreements,
        "prior_anchor_conflicts": anchor_conflicts,
        "boundary": (
            "The reviewer saw the AI labels before adjudicating, so this is a "
            "user-accepted reference set, not a blind human gold. It cannot "
            "upgrade citation_support or estimate AI accuracy."
        ),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.with_suffix(".json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    lines = [
        "# 30 条 citation-support 用户复审裁决",
        "",
        "- 状态：**USER_ADJUDICATED_AI_PREFERRED**",
        f"- n：{payload['n']}",
        f"- 人工原标签：{payload['human_counts']}",
        f"- AI 标签：{payload['ai_counts']}",
        f"- 用户裁决后：{payload['final_counts']}",
        f"- 分歧：{len(disagreements)} 条，全部按 AI 标签裁决",
        "",
        "## 边界",
        "",
        "用户在看过 AI 标签后复审，因此这不是盲标人工金标，不能用来升级",
        "`citation_support`，也不能估计 AI 正确率；它只记录项目所有者接受了",
        "这一版 AI 判定。",
        "",
        "## 分歧明细",
        "",
        "| review_id | item_id | 系统 | 人工 | AI/裁决 |",
        "|---|---|---|---|---|",
    ]
    for row in disagreements:
        lines.append(
            f"| {row['review_id']} | `{row['item_id']}` | {row['system']} | "
            f"{row['human_label']} | {row['adjudicated_label']} |"
        )
    if anchor_conflicts:
        lines.extend(["", "## 与旧人工锚点仍冲突", ""])
        for row in anchor_conflicts:
            lines.append(
                f"- `{row['item_id']}`：本次裁决 `{row['final_label']}`，旧裁决 "
                f"`{row['prior_label']}`"
            )
    args.out.with_suffix(".md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "status": payload["status"],
                "n": payload["n"],
                "disagreements": len(disagreements),
                "final_counts": payload["final_counts"],
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

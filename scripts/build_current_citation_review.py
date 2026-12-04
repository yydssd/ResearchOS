"""Build a blinded 30-item review pack from the current 180 claim packets.

The pack is boundary-enriched (all AI non-supported items plus supported fills),
10 per system, and hides system name and AI label. It is for agreement / kappa
calibration, not for estimating prevalence. The private key stays under reports/
and must not be shown to the reviewer.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SEED = "2026-12-05-current-citation-review"
PACKETS = {
    "ROS": REPO / "reports" / "mvp5-support" / "ros-packet" / "judge_A.json",
    "BA": REPO / "reports" / "mvp5-support" / "baseline_a" / "judge_A.json",
    "BB": REPO / "reports" / "mvp5-support" / "baseline_b" / "judge_A.json",
}
LABELS = REPO / "reports" / "mvp5-support" / "fulltext-v2" / "labels_a_v6.json"
OUT = REPO / "reports" / "mvp5-support" / "citation-review"


def _key(item_id: str) -> str:
    return hashlib.sha256((SEED + item_id).encode("utf-8")).hexdigest()


def _pick(prefix: str, ids: list[str], labels: dict[str, str], n: int = 10) -> list[str]:
    boundary = sorted(
        (item for item in ids if labels.get(f"{prefix}:{item}") != "supported"),
        key=_key,
    )
    chosen = boundary[:n]
    if len(chosen) < n:
        by_task: dict[str, list[str]] = defaultdict(list)
        for item in ids:
            if item not in chosen:
                by_task[item.split(":")[1]].append(item)
        for task in sorted(by_task):
            by_task[task].sort(key=_key)
        while len(chosen) < n:
            for task in sorted(by_task):
                if len(chosen) >= n:
                    break
                if by_task[task]:
                    chosen.append(by_task[task].pop(0))
    return sorted(chosen, key=_key)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=OUT)
    args = parser.parse_args(argv)

    labels = json.loads(LABELS.read_text(encoding="utf-8"))["labels"]
    rows: list[dict] = []
    for prefix, path in PACKETS.items():
        packet = json.loads(path.read_text(encoding="utf-8"))
        claims = packet["claims"]
        ids = [c["claim_id"] for c in claims]
        picked = _pick(prefix, ids, {f"{prefix}:{c['claim_id']}": labels.get(f"{prefix}:{c['claim_id']}", "") for c in claims})
        by_id = {c["claim_id"]: c for c in claims}
        for item_id in picked:
            claim = by_id[item_id]
            rows.append(
                {
                    "system": prefix,
                    "item_id": f"{prefix}:{item_id}",
                    "task": item_id.split(":")[1],
                    "ai_label": labels.get(f"{prefix}:{item_id}"),
                    "claim_text": claim.get("claim_text", ""),
                    "evidence_text": claim.get("evidence_text", ""),
                    "source_title": claim.get("source_title", ""),
                    "source_excerpt": claim.get("source_excerpt", ""),
                }
            )

    rows.sort(key=lambda row: _key(row["item_id"]))
    for index, row in enumerate(rows, start=1):
        row["review_id"] = f"CAL-{index:02d}"

    args.out_dir.mkdir(parents=True, exist_ok=True)
    key = {
        row["review_id"]: {
            "system": row["system"],
            "item_id": row["item_id"],
            "task": row["task"],
            "ai_label": row["ai_label"],
        }
        for row in rows
    }
    (args.out_dir / "private_key.json").write_text(
        json.dumps(key, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    template = {row["review_id"]: None for row in rows}
    (args.out_dir / "labels_template.json").write_text(
        json.dumps(template, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    lines = [
        "# 当前 citation-support 盲审包（30 条）",
        "",
        "按 claim + evidence + 同篇上下文独立判定，不要看系统名或任何模型标签。",
        "标签：`supported` / `partial` / `unsupported` / `unclear`。",
        "`unclear` 只用于证据本身残缺、截断、无法读懂；不要用来回避判断。",
        "",
        "回填 `labels_template.json`，或按 `CAL-01: supported` 的格式回复。",
        "本包是 boundary-enriched（所有非 supported 候选都纳入），不能用于估计总体比例。",
        "",
    ]
    for row in rows:
        lines.extend(
            [
                f"## {row['review_id']}",
                "",
                f"**Claim**: {row['claim_text']}",
                "",
                f"**Evidence**: {row['evidence_text']}",
                "",
                f"**Source**: {row['source_title']}",
                "",
                f"**Context**: {row['source_excerpt']}",
                "",
                f"**Label**: ______",
                "",
            ]
        )
    (args.out_dir / "review_pack.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {len(rows)} items to {args.out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

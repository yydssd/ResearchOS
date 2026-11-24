"""Re-run A_v6 on the two corrected audit claims only.

This is intentionally outside the 175-claim denominator:

* ``C02-FIX`` replaces the truncated C02 fragment with the complete sentence
  after the ``Fig.`` sentence-boundary fix.
* ``C08A`` / ``C08B`` split the original C08 sentence into a numeric claim and
  a comparison claim, so the DeepUPE-23.04 caveat cannot contaminate the
  MIRNet-23.73 fact.

It reuses the full-text packet's source bodies and the frozen A_v6 prompt, but
does not rewrite ``labels_a_v6.json`` or the 175-claim score.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "scripts"))

from judge_p1_support_fulltext import (  # noqa: E402
    OUT_ROOT,
    _call_group,
    _read_api_key_file,
    build_groups,
)

OUT = OUT_ROOT / "spotcheck-changes" / "fix"

SPEC = [
    {
        "fix_id": "C02-FIX",
        "origin": "C02",
        "origin_item_id": "ROS:report:aioir_004:11",
        "claim_text": (
            "Further evidence is provided by the SVD and cumulative variance curves in "
            "Fig. 11, which demonstrate the complementary nature of the two modules."
        ),
        "evidence_text": (
            "Further evidence is provided by the SVD and cumulative variance curves in "
            "Fig. 11, which demonstrate the complementary nature of the two modules."
        ),
        "section": "5 Discussion",
        "why": "恢复被 Fig. 缩写误切的完整句；subject/verb/Fig. 11 都在。",
    },
    {
        "fix_id": "C08A",
        "origin": "C08",
        "origin_item_id": "BA:baseline:aioir_004:r2:06",
        "claim_text": (
            "On the MIT-Adobe FiveK real image enhancement dataset, MIRNet attains "
            "23.73 dB PSNR."
        ),
        "evidence_text": (
            "deepupe [100] mirnet (ours) psnr 21.96 18.57 20.97 22.15 23.04 23.73"
        ),
        "section": "4.5 Image enhancement",
        "why": "只保留 MIRNet 数值；Table 6 可直接核到 23.73 dB。",
    },
    {
        "fix_id": "C08B",
        "origin": "C08",
        "origin_item_id": "BA:baseline:aioir_004:r2:06",
        "claim_text": (
            "MIRNet improves over DeepUPE's 23.04 dB PSNR on the MIT-Adobe FiveK "
            "real image enhancement dataset."
        ),
        "evidence_text": (
            "deepupe [100] mirnet (ours) psnr 21.96 18.57 20.97 22.15 23.04 23.73"
        ),
        "section": "4.5 Image enhancement",
        "why": "只保留比较断言；脚注 5 称 [100] 的 23.04 incorrect，比较前提不可用。",
    },
]


def _write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    tmp.replace(path)


def build_fix_groups() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    groups = build_groups()
    base_by_item = {
        claim["item_id"]: group
        for group in groups
        for claim in group["claims"]
    }
    merged: dict[str, dict[str, Any]] = {}
    items: list[dict[str, Any]] = []
    for spec in SPEC:
        base = base_by_item[spec["origin_item_id"]]
        key = base["group_id"]
        if key not in merged:
            merged[key] = {
                "group_id": f"FIX::{key}",
                "task_id": base["task_id"],
                "source_title": base["source_title"],
                "source_text": base["source_text"],
                "source_chars": base["source_chars"],
                "source_sha256": base["source_sha256"],
                "claims": [],
            }
        item = {
            "fix_id": spec["fix_id"],
            "origin": spec["origin"],
            "origin_item_id": spec["origin_item_id"],
            "item_id": spec["fix_id"],
            "claim_id": spec["fix_id"],
            "task_id": base["task_id"],
            "claim_text": spec["claim_text"],
            "evidence_text": spec["evidence_text"],
            "section": spec["section"],
            "source_title": base["source_title"],
            "source_chars": base["source_chars"],
            "source_sha256": base["source_sha256"],
            "why": spec["why"],
        }
        items.append(item)
        merged[key]["claims"].append(
            {
                "item_id": item["fix_id"],
                "claim_id": item["fix_id"],
                "task_id": item["task_id"],
                "claim_text": item["claim_text"],
                "evidence_text": item["evidence_text"],
                "section": item["section"],
            }
        )
    groups_out = list(merged.values())
    return groups_out, items


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=("a_v6", "a_v2"), default="a_v6")
    parser.add_argument("--model", default="deepseek-flash")
    parser.add_argument("--base-url", default="https://api.deepseek.com")
    parser.add_argument("--api-key-file", type=Path, default=Path("D:/whale.txt"))
    parser.add_argument("--timeout", type=float, default=180.0)
    args = parser.parse_args(argv)

    groups, items = build_fix_groups()
    _write_json(
        OUT / "fix_items.json",
        {
            "schema": "p1-support-fix-items-v1",
            "scope": "corrected C02/C08 only; not part of the 175-claim denominator",
            "items": items,
        },
    )
    _write_json(
        OUT / "fix_groups_manifest.json",
        {
            "schema": "p1-support-fix-groups-v1",
            "groups": [
                {
                    "group_id": g["group_id"],
                    "task_id": g["task_id"],
                    "source_title": g["source_title"],
                    "source_chars": g["source_chars"],
                    "source_sha256": g["source_sha256"],
                    "claim_ids": [c["item_id"] for c in g["claims"]],
                }
                for g in groups
            ],
        },
    )

    key = _read_api_key_file(args.api_key_file)
    labels: dict[str, str] = {}
    reasons: dict[str, str] = {}
    usage = {"prompt_tokens": 0, "completion_tokens": 0}
    raw_path = OUT / f"raw_{args.profile}.jsonl"
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    with raw_path.open("w", encoding="utf-8") as handle:
        for group in groups:
            expected = [c["item_id"] for c in group["claims"]]
            print(f"[{args.profile}] {group['group_id']} claims={expected}")
            group_labels, group_reasons, content, group_usage = _call_group(
                group,
                profile=args.profile,
                key=key,
                base_url=args.base_url,
                model=args.model,
                timeout=args.timeout,
            )
            labels.update(group_labels)
            reasons.update(group_reasons)
            for name in usage:
                usage[name] += int(group_usage.get(name, 0) or 0)
            handle.write(
                json.dumps(
                    {
                        "profile": args.profile,
                        "group_id": group["group_id"],
                        "task_id": group["task_id"],
                        "source_title": group["source_title"],
                        "source_chars": group["source_chars"],
                        "source_sha256": group["source_sha256"],
                        "claim_ids": expected,
                        "response_content": content,
                        "usage": group_usage,
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )

    _write_json(
        OUT / f"labels_{args.profile}.json",
        {
            "schema": "p1-support-fix-labels-v1",
            "profile": args.profile,
            "model": args.model,
            "scope": "corrected C02/C08 only; not in 175-claim denominator",
            "labels": labels,
            "reasons": reasons,
            "usage": usage,
        },
    )
    for item in items:
        print(
            f"{item['fix_id']}: {labels.get(item['fix_id'], 'MISSING')} | "
            f"{reasons.get(item['fix_id'], '')}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

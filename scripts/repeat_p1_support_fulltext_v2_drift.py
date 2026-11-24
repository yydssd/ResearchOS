"""Repeat the v2 judge on the three groups that contain v1->v2 drift.

Only 3 groups / 2 profiles are called.  Outputs go to a separate
``repeat_drift`` directory so the v2 labels are not overwritten.

Purpose: separate packet-fix effects from run-to-run judge noise.  The five
drifted claims in unchanged groups are:
* BA:baseline:aioir_002:r1:01
* ROS:report:aioir_001:02
* ROS:report:aioir_001:09
* ROS:report:aioir_001:10
* ROS:report:aioir_005:11
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "scripts"))

from judge_p1_support_fulltext import (  # noqa: E402
    _read_api_key_file,
    _write_json,
    run_profile,
)
from score_p1_support_fulltext import _score  # noqa: E402

V2 = REPO / "reports" / "full-paper-test-llm" / "p1-support-fulltext-v2"
OUT = V2 / "repeat_drift"
GROUPS = V2 / "groups_v2.json"

TARGET_GROUPS = [
    "aioir_002::all in one weather degraded image restoration via adaptive degradation aware self prompting model",
    "aioir_001::sasformer stage aware selective attention transformer for all in one blind image restoration",
    "aioir_005::transweather transformer based restoration of images degraded by adverse weather conditions",
]

TARGET_CLAIMS = [
    "BA:baseline:aioir_002:r1:01",
    "ROS:report:aioir_001:02",
    "ROS:report:aioir_001:09",
    "ROS:report:aioir_001:10",
    "ROS:report:aioir_005:11",
]


def _labels(path: Path) -> dict[str, str]:
    return {
        str(k): str(v)
        for k, v in json.loads(path.read_text(encoding="utf-8"))["labels"].items()
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=("a_v6", "a_v2", "both"), default="both")
    parser.add_argument("--model", default="deepseek-flash")
    parser.add_argument("--base-url", default="https://api.deepseek.com")
    parser.add_argument("--api-key-file", type=Path, default=Path("D:/whale.txt"))
    parser.add_argument("--timeout", type=float, default=300.0)
    args = parser.parse_args()

    payload = json.loads(GROUPS.read_text(encoding="utf-8"))
    groups = [g for g in payload["groups"] if g["group_id"] in TARGET_GROUPS]
    if len(groups) != len(TARGET_GROUPS):
        found = {g["group_id"] for g in groups}
        missing = [gid for gid in TARGET_GROUPS if gid not in found]
        raise ValueError(f"missing target groups: {missing}")

    print(f"selected groups={len(groups)} claims={sum(len(g['claims']) for g in groups)}")
    for group in groups:
        print(f"  {group['group_id']}: claims={len(group['claims'])}")

    key = _read_api_key_file(args.api_key_file)
    profiles = ["a_v6", "a_v2"] if args.profile == "both" else [args.profile]
    OUT.mkdir(parents=True, exist_ok=True)
    for profile in profiles:
        summary = run_profile(
            groups,
            profile=profile,
            key=key,
            base_url=args.base_url,
            model=args.model,
            timeout=args.timeout,
            out_dir=OUT,
        )
        print(json.dumps(summary, ensure_ascii=False, indent=2))

    v2_a = _labels(V2 / "labels_a_v6.json")
    v2_b = _labels(V2 / "labels_a_v2.json")
    repeat_a = _labels(OUT / "labels_a_v6.json")
    repeat_b = _labels(OUT / "labels_a_v2.json")
    targets = []
    for cid in TARGET_CLAIMS:
        targets.append(
            {
                "item_id": cid,
                "A_v6": {
                    "v1": None,
                    "v2": v2_a[cid],
                    "repeat": repeat_a[cid],
                },
                "A_v2": {
                    "v1": None,
                    "v2": v2_b[cid],
                    "repeat": repeat_b[cid],
                },
            }
        )
    # Fill v1 values from the v1 labels.
    v1_a = _labels(REPO / "reports/full-paper-test-llm/p1-support-fulltext/labels_a_v6.json")
    v1_b = _labels(REPO / "reports/full-paper-test-llm/p1-support-fulltext/labels_a_v2.json")
    for item in targets:
        item["A_v6"]["v1"] = v1_a[item["item_id"]]
        item["A_v2"]["v1"] = v1_b[item["item_id"]]

    all_claim_ids = [c["item_id"] for g in groups for c in g["claims"]]
    changed_a = [cid for cid in all_claim_ids if v2_a[cid] != repeat_a[cid]]
    changed_b = [cid for cid in all_claim_ids if v2_b[cid] != repeat_b[cid]]

    corrected_a = dict(v2_a)
    corrected_b = dict(v2_b)
    for cid in all_claim_ids:
        corrected_a[cid] = repeat_a[cid]
        corrected_b[cid] = repeat_b[cid]
    all_176 = [
        c["item_id"]
        for g in json.loads(GROUPS.read_text(encoding="utf-8"))["groups"]
        for c in g["claims"]
    ]
    repeat_corrected = _score(all_176, corrected_a, corrected_b)
    v2_score = _score(
        all_176,
        _labels(V2 / "labels_a_v6.json"),
        _labels(V2 / "labels_a_v2.json"),
    )

    summary = {
        "schema": "p1-support-fulltext-v2-repeat-drift-v1",
        "groups": [g["group_id"] for g in groups],
        "n_claims": len(all_claim_ids),
        "targets": targets,
        "v2_vs_repeat": {
            "A_v6_changed": len(changed_a),
            "A_v6_changed_ids": changed_a,
            "A_v2_changed": len(changed_b),
            "A_v2_changed_ids": changed_b,
        },
        "repeat_corrected": {
            "n": repeat_corrected["n"],
            "strict": repeat_corrected["strict"],
            "label_distribution": repeat_corrected["label_distribution"],
            "v2_actual": {
                "strict": v2_score["strict"],
                "label_distribution": v2_score["label_distribution"],
            },
        },
    }
    _write_json(OUT / "repeat_comparison.json", summary)

    lines = [
        "# v2 重跑稳定性检查（3 个 group）",
        "",
        "只重跑包含 v1→v2 漂移 claim 的 3 个未改 group；不重跑全部 176 条。",
        "",
        f"- groups：**{len(groups)}**；claims：**{len(all_claim_ids)}**。",
        f"- v2 vs repeat：A_v6 变化 **{len(changed_a)}** 条；A_v2 变化 **{len(changed_b)}** 条。",
        f"- repeat 校正后 v2：A_v6 **{repeat_corrected['strict']['A_v6']:.1%}**"
        f"（{repeat_corrected['label_distribution']['A_v6']['supported']}/"
        f"{repeat_corrected['n']}），A_v2 **{repeat_corrected['strict']['A_v2']:.1%}**"
        f"（{repeat_corrected['label_distribution']['A_v2']['supported']}/"
        f"{repeat_corrected['n']}）。",
        "",
        "A_v6 两条变化：" + "、".join(f"`{cid}`" for cid in changed_a)
        if changed_a
        else "A_v6 无变化。",
        "",
        "A_v2 无变化。" if not changed_b else "A_v2 变化：" + "、".join(changed_b),
        "",
        "",
        "## 5 条漂移 claim 的三次标签",
        "",
        "| claim | A_v6 v1 | A_v6 v2 | A_v6 repeat | A_v2 v1 | A_v2 v2 | A_v2 repeat |",
        "|---|---|---|---|---|---|---|",
    ]
    for item in targets:
        lines.append(
            f"| `{item['item_id']}` | {item['A_v6']['v1']} | {item['A_v6']['v2']} | "
            f"{item['A_v6']['repeat']} | {item['A_v2']['v1']} | {item['A_v2']['v2']} | "
            f"{item['A_v2']['repeat']} |"
        )
    lines += [
        "",
        "## 解释",
        "",
        "- 如果 repeat 与 v2 再次不同，说明同一输入下判官标签有运行间噪声，不能把 v2 的差值当作修复效应。",
        "- 如果 repeat 回到 v1，说明 v2 的偏移是一次性运行噪声；仍不能把 v2 当作稳定修复效应。",
        "- 若要减少噪声，应固定 seed/重试策略或多跑取共识；这不是再改分母能解决的问题。",
        "",
        "## 边界",
        "",
        "- 本检查只覆盖 3 个 group，不是全量 176 条重跑。",
        "- 不替换 v2 或 v1 分数；`report_citation_support` 仍是 `NOT_MEASURED`。",
        "",
    ]
    (OUT / "repeat_comparison.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {OUT / 'repeat_comparison.json'}")
    print(f"wrote {OUT / 'repeat_comparison.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

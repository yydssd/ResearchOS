"""Score the corrected 176-claim P1 full-text v2 packet.

v2 keeps the v1 source texts and 173 copied claims, replaces C02 with the full
sentence, and splits C08 into C08A/C08B.  The score is reported separately;
the v1 official score is not overwritten.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "scripts"))

from score_p1_support_fulltext import SYSTEMS, _score  # noqa: E402
from score_p1_support import wilson_ci  # noqa: E402

ROOT = REPO / "reports" / "full-paper-test-llm" / "p1-support-fulltext-v2"
V1 = REPO / "reports" / "full-paper-test-llm" / "p1-support-fulltext"
C02 = "ROS:report:aioir_004:11"
C08 = "BA:baseline:aioir_004:r2:06"


def _read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _labels(path: Path) -> dict[str, str]:
    payload = _read(path)
    return {str(k): str(v) for k, v in payload["labels"].items()}


def _pct(value: float) -> str:
    return f"{value * 100:.1f}%"


def _ci(value: dict) -> str:
    return f"{value['low'] * 100:.1f}–{value['high'] * 100:.1f}%"


def build() -> dict:
    groups_payload = _read(ROOT / "groups_v2.json")
    groups = groups_payload["groups"]
    group_by_claim = {
        claim["item_id"]: group["group_id"]
        for group in groups
        for claim in group["claims"]
    }
    changed_groups = {change["group_id"] for change in groups_payload["changes"]}
    a = _labels(ROOT / "labels_a_v6.json")
    b = _labels(ROOT / "labels_a_v2.json")
    v1_a = _labels(V1 / "labels_a_v6.json")
    v1_b = _labels(V1 / "labels_a_v2.json")

    systems = {}
    all_ids: list[str] = []
    for prefix, (name, _folder) in SYSTEMS.items():
        ids = [
            claim["item_id"]
            for group in groups
            for claim in group["claims"]
            if claim["item_id"].startswith(prefix + ":")
        ]
        all_ids.extend(ids)
        score = _score(ids, a, b)
        systems[prefix] = {"name": name, **score}

    overall = _score(all_ids, a, b)

    # Hybrid/fix-only view: keep v1 labels for all unchanged claims, but apply
    # the actual v2 labels for C02 and the C08 split.  This isolates the packet
    # correction from model drift on otherwise-identical inputs.
    hybrid_a = dict(v1_a)
    hybrid_b = dict(v1_b)
    hybrid_a[C02] = a[C02]
    hybrid_b[C02] = b[C02]
    for cid in (C08 + "A", C08 + "B"):
        hybrid_a[cid] = a[cid]
        hybrid_b[cid] = b[cid]
    fix_only = _score(all_ids, hybrid_a, hybrid_b)
    v1_score = _score(sorted(v1_a), v1_a, v1_b)

    common = sorted(set(all_ids) & set(v1_a) & set(v1_b))
    drifted = [
        {
            "item_id": cid,
            "group_id": group_by_claim[cid],
            "packet_changed": group_by_claim[cid] in changed_groups,
            "v1_A_v6": v1_a[cid],
            "v2_A_v6": a[cid],
            "v1_A_v2": v1_b[cid],
            "v2_A_v2": b[cid],
        }
        for cid in common
        if v1_a[cid] != a[cid] or v1_b[cid] != b[cid]
    ]

    c08_ids = [C08 + "A", C08 + "B"]
    repeat_path = ROOT / "repeat_drift" / "repeat_comparison.json"
    repeat_check = None
    if repeat_path.exists():
        repeat_payload = _read(repeat_path)
        repeat_check = {
            "groups": repeat_payload["groups"],
            "claims": repeat_payload["n_claims"],
            "A_v6_changed": repeat_payload["v2_vs_repeat"]["A_v6_changed"],
            "A_v2_changed": repeat_payload["v2_vs_repeat"]["A_v2_changed"],
            "repeat_corrected": repeat_payload["repeat_corrected"],
        }
    payload = {
        "schema": "p1-support-fulltext-score-v2",
        "scope": "corrected 176-claim v2 packet; C02 full sentence + C08 split",
        "official": False,
        "n_claims": overall["n"],
        "system_claim_counts": {prefix: row["n"] for prefix, row in systems.items()},
        "systems": systems,
        "overall": overall,
        "repeat_check": repeat_check,
        "v1": {
            "n": v1_score["n"],
            "strict": v1_score["strict"],
            "label_distribution": v1_score["label_distribution"],
            "wilson_ci": v1_score["wilson_ci"],
        },
        "fix_only": {
            "n": fix_only["n"],
            "strict": fix_only["strict"],
            "label_distribution": fix_only["label_distribution"],
            "wilson_ci": fix_only["wilson_ci"],
        },
        "attribution": {
            "actual_minus_fix_only_A_v6_supported": round(
                (overall["strict"]["A_v6"] - fix_only["strict"]["A_v6"]) * overall["n"]
            ),
            "actual_minus_fix_only_A_v2_supported": round(
                (overall["strict"]["A_v2"] - fix_only["strict"]["A_v2"]) * overall["n"]
            ),
        },
        "v1_vs_v2": {
            "common_claim_count": len(common),
            "drifted_claim_count": len(drifted),
            "drift_in_unchanged_groups": sum(
                1 for item in drifted if not item["packet_changed"]
            ),
            "drifted": drifted,
            "c08_split": {
                "C08A": {"A_v6": a[C08 + "A"], "A_v2": b[C08 + "A"]},
                "C08B": {"A_v6": a[C08 + "B"], "A_v2": b[C08 + "B"]},
            },
        },
        "usage": {
            "A_v6": _read(ROOT / "labels_a_v6.json").get("usage", {}),
            "A_v2": _read(ROOT / "labels_a_v2.json").get("usage", {}),
        },
    }
    return payload


def render(score: dict) -> str:
    lines = [
        "# P1 全文支持 · v2 修正 packet（176 条）",
        "",
        "> v2 是单独 packet：C02 换成完整句，C08 拆成 C08A/C08B；其余 173 条原样复制。"
        "不是 v1 官方分数的替换。",
        "",
        "## 分系统",
        "",
        "| 系统 | n | A_v6 strict | A_v6 CI | A_v2 strict | A_v2 CI | A_v6 分布 |",
        "|---|---:|---:|---|---:|---|---|",
    ]
    for prefix, row in score["systems"].items():
        lines.append(
            f"| {row['name']} | {row['n']} | {_pct(row['strict']['A_v6'])} | "
            f"{_ci(row['wilson_ci']['A_v6'])} | {_pct(row['strict']['A_v2'])} | "
            f"{_ci(row['wilson_ci']['A_v2'])} | "
            f"`{row['label_distribution']['A_v6']}` |"
        )
    o = score["overall"]
    lines += [
        "",
        "## 总体（176 条）",
        "",
        f"- A_v6 strict：**{_pct(o['strict']['A_v6'])}**"
        f"（{o['label_distribution']['A_v6']['supported']}/{o['n']}）；"
        f"Wilson 95% CI {_ci(o['wilson_ci']['A_v6'])}。",
        f"- A_v2 strict：**{_pct(o['strict']['A_v2'])}**"
        f"（{o['label_distribution']['A_v2']['supported']}/{o['n']}）；"
        f"Wilson 95% CI {_ci(o['wilson_ci']['A_v2'])}。",
        f"- A_v6 分布：`{o['label_distribution']['A_v6']}`；"
        f"A_v2 分布：`{o['label_distribution']['A_v2']}`。",
        "",
        "## 归因：修复 vs 模型漂移",
        "",
        "| 口径 | n | A_v6 strict | A_v2 strict |",
        "|---|---:|---:|---:|",
        f"| v1 原 packet | {score['v1']['n']} | "
        f"{_pct(score['v1']['strict']['A_v6'])} | {_pct(score['v1']['strict']['A_v2'])} |",
        f"| 修复-only（v1 其他标签 + C02/C08 修正） | {score['fix_only']['n']} | "
        f"{_pct(score['fix_only']['strict']['A_v6'])} | "
        f"{_pct(score['fix_only']['strict']['A_v2'])} |",
        f"| v2 实际重跑 | {o['n']} | {_pct(o['strict']['A_v6'])} | "
        f"{_pct(o['strict']['A_v2'])} |",
        "",
        f"- v2 实际相对修复-only：A_v6 **{score['attribution']['actual_minus_fix_only_A_v6_supported']:+d}** 条，"
        f"A_v2 **{score['attribution']['actual_minus_fix_only_A_v2_supported']:+d}** 条；"
        "这部分来自未改动 claim 的重跑漂移，不是 C02/C08 修复本身。",
        "",
    ]
    repeat_check = score.get("repeat_check")
    if repeat_check:
        repeat = repeat_check["repeat_corrected"]
        lines += [
            "## 稳定性检查（3 个未改 group / 48 claims）",
            "",
            f"- v2 与 repeat：A_v6 变化 **{repeat_check['A_v6_changed']}** 条，"
            f"A_v2 变化 **{repeat_check['A_v2_changed']}** 条。",
            f"- repeat 校正后 v2：A_v6 **{_pct(repeat['strict']['A_v6'])}**"
            f"（{repeat['label_distribution']['A_v6']['supported']}/{repeat['n']}），"
            f"A_v2 **{_pct(repeat['strict']['A_v2'])}**"
            f"（{repeat['label_distribution']['A_v2']['supported']}/{repeat['n']}）。",
            "- A_v6 的 96.0% 不稳定：目标 BA 漂移 claim 在 repeat 回到 `partial`，"
            "v2 的 A_v6 增益有一部分是运行噪声。",
            "- A_v2 的 96.0% 在 repeat 稳定，但相对 v1 的 4 条偏移是持续性的模型状态差，"
            "仍不能归因于 C02/C08 修复。",
            "",
        ]
        lines += [
            "## v1 到 v2 的漂移",
            "",
            f"- 两版共有 **{score['v1_vs_v2']['common_claim_count']}** 条 claim；"
            f"标签发生变化的 **{score['v1_vs_v2']['drifted_claim_count']}** 条；"
            f"其中 **{score['v1_vs_v2']['drift_in_unchanged_groups']}** 条所在 group 的 packet 没有改动，"
            "属于重跑漂移。",
        ]
    for item in score["v1_vs_v2"]["drifted"]:
        lines.append(
            f"  - `{item['item_id']}`：A_v6 {item['v1_A_v6']} → {item['v2_A_v6']}；"
            f"A_v2 {item['v1_A_v2']} → {item['v2_A_v2']}"
        )
    c08 = score["v1_vs_v2"]["c08_split"]
    lines += [
        f"- C08 拆分结果：C08A A_v6/A_v2 = `{c08['C08A']['A_v6']}` / "
        f"`{c08['C08A']['A_v2']}`；C08B = `{c08['C08B']['A_v6']}` / "
        f"`{c08['C08B']['A_v2']}`。",
        "",
        "## 后续 v2.1 规则修复",
        "",
        "- 只补 C08B 证据脚注仍不能改变 `partial`；后续新增任务级“原文明示数值 incorrect 时”的判定补丁，"
        "C08B 在 A_v6/A_v2 均改为 `unsupported`，复合句/多值表格仍按 `partial` 处理。",
        "- 详见 `../p1-support-fulltext-v2-1/support_score_v2_1.md`；该后续版本不回写本 v2 历史分数。",
        "",
        "## 边界",
        "",
        "- v2 的分母是 176，不能和 v1 的 175 直接做百分比差。",
        "- C08B 仍是 `partial`（A_v6/A_v2）；严格人工口径应为 `unsupported`，"
        "本表同时保留两种口径的差异。",
        "- 这仍是 AI-only 全文筛选；`report_citation_support` 仍是 `NOT_MEASURED`。",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    score = build()
    (ROOT / "support_score_v2.json").write_text(
        json.dumps(score, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (ROOT / "support_score_v2.md").write_text(render(score), encoding="utf-8")
    print(f"wrote {ROOT / 'support_score_v2.json'}")
    print(f"wrote {ROOT / 'support_score_v2.md'}")
    print(json.dumps(score["overall"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

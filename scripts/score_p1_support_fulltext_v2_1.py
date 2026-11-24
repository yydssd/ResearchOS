"""Score the refined v2.1 explicit-invalidation run.

Only the LERF group was rerun.  Other labels are copied from v2; the report
also isolates a C08B-only score so the intended fix is separable from the
additional table-claim correction.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "scripts"))

from score_p1_support_fulltext import _score  # noqa: E402

V2 = REPO / "reports" / "full-paper-test-llm" / "p1-support-fulltext-v2"
OUT = REPO / "reports" / "full-paper-test-llm" / "p1-support-fulltext-v2-1"
REFINED = OUT / "refined"
C08B = "BA:baseline:aioir_004:r2:06B"
ROS_TABLE = "ROS:report:aioir_004:09"


def read_labels(path: Path) -> dict[str, str]:
    return json.loads(path.read_text(encoding="utf-8"))["labels"]


def read_reasons(path: Path) -> dict[str, str]:
    return json.loads(path.read_text(encoding="utf-8"))["reasons"]


def pct(value: float) -> str:
    return f"{value:.1%}"


def main() -> int:
    groups = json.loads((OUT / "groups_v2_1.json").read_text(encoding="utf-8"))["groups"]
    ids = [c["item_id"] for g in groups for c in g["claims"]]
    v2_a = read_labels(V2 / "labels_a_v6.json")
    v2_b = read_labels(V2 / "labels_a_v2.json")
    new_a = read_labels(REFINED / "labels_a_v6.json")
    new_b = read_labels(REFINED / "labels_a_v2.json")
    reasons_a = read_reasons(REFINED / "labels_a_v6.json")
    reasons_b = read_reasons(REFINED / "labels_a_v2.json")

    merged_a = dict(v2_a)
    merged_b = dict(v2_b)
    merged_a.update(new_a)
    merged_b.update(new_b)
    c08_only_a = dict(v2_a)
    c08_only_b = dict(v2_b)
    c08_only_a[C08B] = new_a[C08B]
    c08_only_b[C08B] = new_b[C08B]

    v2_score = _score(ids, v2_a, v2_b)
    c08_score = _score(ids, c08_only_a, c08_only_b)
    actual = _score(ids, merged_a, merged_b)
    changed = []
    for cid in ids:
        if merged_a[cid] != v2_a[cid] or merged_b[cid] != v2_b[cid]:
            changed.append(
                {
                    "item_id": cid,
                    "v2_A_v6": v2_a[cid],
                    "v2_1_A_v6": merged_a[cid],
                    "v2_A_v2": v2_b[cid],
                    "v2_1_A_v2": merged_b[cid],
                    "A_v6_reason": reasons_a.get(cid, ""),
                    "A_v2_reason": reasons_b.get(cid, ""),
                }
            )
    systems = {}
    for prefix, name in [("ROS", "ResearchOS"), ("BA", "Baseline A"), ("BB", "Baseline B")]:
        subset = [cid for cid in ids if cid.startswith(prefix + ":")]
        systems[prefix] = {
            "name": name,
            **_score(subset, merged_a, merged_b),
        }

    payload = {
        "schema": "p1-support-fulltext-score-v2-1",
        "scope": "refined explicit-invalidation rule; LERF group rerun only",
        "official": False,
        "n_claims": len(ids),
        "rerun_group": "aioir_004::learning enriched features for real image restoration and enhancement",
        "rerun_claims": len(new_a),
        "copied_claims": len(ids) - len(new_a),
        "v2": {
            "strict": v2_score["strict"],
            "lenient": v2_score["lenient"],
            "label_distribution": v2_score["label_distribution"],
        },
        "c08b_only": {
            "strict": c08_score["strict"],
            "lenient": c08_score["lenient"],
            "label_distribution": c08_score["label_distribution"],
        },
        "overall": actual,
        "systems": systems,
        "changed": changed,
        "compound_claims_unchanged": [
            "ROS:report:aioir_004:03",
            "BA:baseline:aioir_004:r1:04",
        ],
        "notes": [
            "Frozen A_v6/A_v2 base prompts were not edited.",
            "The first broad rule was rejected because it over-penalized compound claims.",
            "The refined rule keeps compound/table claims partial when only some components are invalidated.",
        ],
    }
    (OUT / "support_score_v2_1.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    def strict_cell(score: dict, profile: str) -> str:
        count = score["label_distribution"][profile]["supported"]
        return f"{count}/{len(ids)}（{pct(score['strict'][profile])}）"

    lines = [
        "# P1 citation_support · v2.1 明确否定规则复核",
        "",
        "v2.1 不重跑全部 176 条，只重跑包含 LERF 脚注 5 的 **1 个 group / 29 条**；其余 **147 条**沿用 v2 标签。冻结的 A_v6/A_v2 基础 prompt 未改，新增的是任务级全文补丁。",
        "",
        "## 分数",
        "",
        "| 口径 | A_v6 strict | A_v2 strict | A_v6 lenient | A_v2 lenient |",
        "|---|---:|---:|---:|---:|",
        f"| v2 | {strict_cell(v2_score, 'A_v6')} | {strict_cell(v2_score, 'A_v2')} | {pct(v2_score['lenient']['A_v6'])} | {pct(v2_score['lenient']['A_v2'])} |",
        f"| v2.1 仅 C08B 修正 | {strict_cell(c08_score, 'A_v6')} | {strict_cell(c08_score, 'A_v2')} | {pct(c08_score['lenient']['A_v6'])} | {pct(c08_score['lenient']['A_v2'])} |",
        f"| v2.1 refined（LERF 合并） | {strict_cell(actual, 'A_v6')} | {strict_cell(actual, 'A_v2')} | {pct(actual['lenient']['A_v6'])} | {pct(actual['lenient']['A_v2'])} |",
        "",
        "C08B 从 `partial` 改为 `unsupported` 不改变 strict 分子；它修正的是标签边界与 lenient 分数。A_v2 的 strict 在 refined 口径下降 1 条，是因为同组表格 claim `ROS:report:aioir_004:09` 也从 `supported` 改为 `partial`。",
        "",
        f"A/B 一致从 v2 的 **{v2_score['agreement']['agree']}/{len(ids)}（{pct(v2_score['agreement']['rate'])}）**"
        f" 提升到 **{actual['agreement']['agree']}/{len(ids)}（{pct(actual['agreement']['rate'])}）**，"
        f"κ 从 {v2_score['agreement']['kappa']:.3f} 变为 {actual['agreement']['kappa']:.3f}；"
        "新增的一致项是 `ROS:report:aioir_004:09` 两边都为 `partial`。",
        "",
        "## 规则命中",
        "",
        "| claim | v2 A_v6 / A_v2 | v2.1 A_v6 / A_v2 | 解释 |",
        "|---|---|---|---|",
    ]
    for item in changed:
        explanation = (
            "单一比较断言依赖被脚注否定的 23.04 dB，判 `unsupported`。"
            if item["item_id"] == C08B
            else "多值表格 claim 中只有 DeepUPE 数值被否定，其他独立数值仍保留，判 `partial`。"
        )
        lines.append(
            f"| `{item['item_id']}` | `{item['v2_A_v6']}` / `{item['v2_A_v2']}` | "
            f"`{item['v2_1_A_v6']}` / `{item['v2_1_A_v2']}` | {explanation} |"
        )
    lines += [
        "",
        "两条“KinD 3.27 dB 有效 + DeepUPE 0.69 dB 无效”的复合 claim 均保持 `partial`：`ROS:report:aioir_004:03`、`BA:baseline:aioir_004:r1:04`。",
        "",
        "## 规则迭代记录",
        "",
        "- 只补 C08B 的 `evidence_text` 脚注、但不修规则时，两个判官仍给 `partial`；证据缺失不是根因。",
        "- 初版规则把 4 条相关 claim 整体降为 `unsupported`，误伤复合句，已弃用，不进入最终分数。",
        "- refined 规则区分单一核心断言与复合/多值表格 claim，最终只改变上表两条。",
        "",
        "## 分系统（refined 合并口径）",
        "",
        "| 系统 | n | A_v6 strict | A_v2 strict |",
        "|---|---:|---:|---:|",
    ]
    for prefix, row in systems.items():
        n = row["n"]
        lines.append(
            f"| {row['name']} | {n} | "
            f"{row['label_distribution']['A_v6']['supported']}/{n}（{pct(row['strict']['A_v6'])}） | "
            f"{row['label_distribution']['A_v2']['supported']}/{n}（{pct(row['strict']['A_v2'])}） |"
        )
    lines += [
        "",
        "## 边界",
        "",
        "- 这是规则修复候选，不替换 v1 官方 175 条，也不把 v2 的漂移结果变成正式分数。",
        "- 只重跑 LERF group；其余标签沿用 v2，因此不能把本表解释为一次新的全量独立重跑。",
        "- `report_citation_support` 仍为 `NOT_MEASURED`。",
        "",
    ]
    (OUT / "support_score_v2_1.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {OUT / 'support_score_v2_1.json'}")
    print(f"wrote {OUT / 'support_score_v2_1.md'}")
    print(json.dumps({"strict": actual["strict"], "changed": changed}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

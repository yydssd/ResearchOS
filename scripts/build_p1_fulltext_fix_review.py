"""Summarise the C02/C08 fix rerun without touching the 175-claim score."""

from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
FIX = REPO / "reports" / "full-paper-test-llm" / "p1-support-fulltext" / "spotcheck-changes" / "fix"
ITEMS = FIX / "fix_items.json"
LABELS_A = FIX / "labels_a_v6.json"
LABELS_B = FIX / "labels_a_v2.json"
REVIEW_JSON = FIX / "fix_review.json"
REVIEW_MD = FIX / "fix_review.md"


def _read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    items = _read(ITEMS)["items"]
    a = _read(LABELS_A)
    b = _read(LABELS_B)
    labels_a = a["labels"]
    labels_b = b["labels"]
    reasons_a = a["reasons"]
    reasons_b = b["reasons"]

    assert len(items) == 3
    assert set(labels_a) == {item["item_id"] for item in items}
    assert set(labels_b) == {item["item_id"] for item in items}

    rows = []
    for item in items:
        rows.append(
            {
                "fix_id": item["item_id"],
                "origin": item["origin"],
                "claim_text": item["claim_text"],
                "a_v6": labels_a[item["item_id"]],
                "a_v6_reason": reasons_a[item["item_id"]],
                "a_v2": labels_b[item["item_id"]],
                "a_v2_reason": reasons_b[item["item_id"]],
                "why": item["why"],
            }
        )

    ab_agree = sum(1 for row in rows if row["a_v6"] == row["a_v2"])
    summary = {
        "schema": "p1-support-fix-review-v1",
        "reviewed_at": "2026-11-24",
        "scope": "corrected C02 and split C08 only; excluded from 175-claim denominator",
        "n_fix_claims": len(rows),
        "a_v6_a_v2_agreement": {"agree": ab_agree, "n": len(rows)},
        "items": rows,
        "c02": {
            "before_ai": "unclear",
            "before_user": "supported",
            "after_ai_v6": labels_a["C02-FIX"],
            "interpretation": "旧 unclear 是 Fig. 缩写导致的残句伪影；补全句子后支持。",
        },
        "c08": {
            "before_ai": "partial",
            "before_user": "unsupported",
            "after": {
                "C08A": labels_a["C08A"],
                "C08B": labels_a["C08B"],
            },
            "strict_human": {"C08A": "supported", "C08B": "unsupported"},
            "interpretation": (
                "原句把可核数值（MIRNet 23.73）和被脚注否定的比较（DeepUPE 23.04）"
                "绑在一起；拆分后 C08A 可支持，C08B 在严格口径下 unsupported。"
            ),
        },
        "code_fix": {
            "file": "src/research_os/research/evidence_extractor.py",
            "change": "sentence_spans ignores Fig./Table/Eq./Sec./e.g./i.e./et al. abbreviation periods",
            "test": "tests/unit/test_evidence_offsets.py::test_sentence_spans_do_not_split_scholarly_abbreviations",
        },
        "regression": {
            "targeted": "test_evidence_offsets.py + test_report_ledger_metrics.py: 21 passed",
            "p8_golden": "3 passed",
            "full_pytest": "exit 0",
        },
        "real_chunk_probe": {
            "db": "reports/bench-p8-round2/bench.db",
            "chunk_id": "chunk_0ddef155236d",
            "source_version_id": "sv_bfcdaff7f7c5",
            "char_start": 0,
            "char_end": 145,
            "verbatim": True,
            "numeric_comma_fragments": 0,
        },
        "impact_audit": {
            "path": "reports/full-paper-test-llm/p1-support-fulltext/fix_abbreviation_impact.md",
            "groups": 15,
            "claims": 175,
            "abbreviation_boundaries": 988,
            "abbreviation_numeric_fragments": 175,
            "repaired_fragments": 175,
            "affected_claim_evidence": 1,
        },
        "c02_sensitivity": {
            "path": "reports/full-paper-test-llm/p1-support-fulltext/sensitivity/support_score_c02_corrected.md",
            "denominator": 175,
            "a_v6_original": 0.9542857142857143,
            "a_v6_corrected": 0.96,
            "a_v6_delta_claims": 1,
            "ros_a_v6_original": 0.95,
            "ros_a_v6_corrected": 0.9666666666666667,
            "a_v2_original": 0.9371428571428572,
            "a_v2_corrected": 0.9371428571428572,
        },
        "v2_rerun": {
            "path": "reports/full-paper-test-llm/p1-support-fulltext-v2/support_score_v2.md",
            "n": 176,
            "a_v6_strict": 0.9602272727272727,
            "a_v2_strict": 0.9602272727272727,
            "fix_only_a_v6_strict": 0.9602272727272727,
            "fix_only_a_v2_strict": 0.9375,
            "common_claims": 174,
            "drifted_claims": 7,
            "drift_in_unchanged_groups": 5,
            "repeat_groups": 3,
            "repeat_claims": 48,
            "repeat_changed_a_v6": 2,
            "repeat_changed_a_v2": 0,
            "repeat_corrected_a_v6_strict": 0.9488636363636364,
            "repeat_corrected_a_v2_strict": 0.9602272727272727,
        },
        "v2_1_rule": {
            "path": "reports/full-paper-test-llm/p1-support-fulltext-v2-1/support_score_v2_1.md",
            "rerun_groups": 1,
            "rerun_claims": 29,
            "copied_claims": 147,
            "base_prompts_unmodified": True,
            "c08b_a_v6": "unsupported",
            "c08b_a_v2": "unsupported",
            "ros_table_a_v6": "partial",
            "ros_table_a_v2": "partial",
            "compound_claims_unchanged": [
                "ROS:report:aioir_004:03",
                "BA:baseline:aioir_004:r1:04",
            ],
            "c08b_only_a_v6_strict": 0.9602272727272727,
            "c08b_only_a_v2_strict": 0.9602272727272727,
            "refined_a_v6_strict": 0.9602272727272727,
            "refined_a_v2_strict": 0.9545454545454546,
            "agreement_v2": 0.9772727272727273,
            "agreement_v2_1": 0.9829545454545454,
            "kappa_v2": 0.7033291192583231,
            "kappa_v2_1": 0.7926972909305061,
        },
        "status": {
            "human_calibration": False,
            "report_citation_support": "NOT_MEASURED",
            "screening": "SCREENING_FULLTEXT_ONLY",
        },
    }
    REVIEW_JSON.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    lines = [
        "# P1 · C02 / C08 修复复核",
        "",
        "这两项修复**不进入 175 条分母**，只用来验证“修 claim 后标签会怎样”。原始 16 条审计记录保留，"
        "不覆盖历史分歧。",
        "",
        "## 修了什么",
        "",
        "1. **C02 的根因是句子切分，不是证据不足。** `sentence_spans` 原来在 `Fig.` 的句点后切句，"
        "把 “Further evidence … in Fig. 11, which demonstrate …” 切成以 “11, which…” 开头的残句。"
        "现在 `Fig.` / `Table` / `Eq.` / `Sec.` / `e.g.` / `i.e.` / `et al.` 等缩写不再触发断句；"
        "回归测试在 `tests/unit/test_evidence_offsets.py`。",
        "2. **C08 的根因是复合 claim。** 原句同时断言 “MIRNet 23.73 dB” 和 “优于 DeepUPE 23.04 dB”；"
        "前者有 Table 6，后者被脚注 5 否定（`[100]` 的 23.04 为 incorrect）。拆成 `C08A`（数值）与 "
        "`C08B`（比较）后分别判。",
        "",
        "## 修复后重跑（A_v6 / A_v2，均只看修正后的 claim）",
        "",
        "| 修复项 | claim | A_v6 | A_v2 | 说明 |",
        "|---|---|---|---|---|",
        f"| `C02-FIX` | 完整句：Further evidence … in Fig. 11, which demonstrate … | "
        f"`{labels_a['C02-FIX']}` | `{labels_b['C02-FIX']}` | 旧 `unclear` 是残句伪影，补全后支持 |",
        f"| `C08A` | MIRNet 在 FiveK 上 23.73 dB | `{labels_a['C08A']}` | "
        f"`{labels_b['C08A']}` | Table 6 可直接核到数值 |",
        f"| `C08B` | MIRNet 优于 DeepUPE 的 23.04 dB | `{labels_a['C08B']}` | "
        f"`{labels_b['C08B']}` | 脚注 5 否定比较基线；严格口径应为 `unsupported` |",
        "",
        f"- A_v6 与 A_v2 在这 3 条上 **{ab_agree}/{len(rows)} 一致**。",
        "- C02 修复后，`C02` 的 `unclear` 不再是模型分歧，而是 claim 构造错误；后续应把修复项作为"
        "该条的有效标签。",
        "- C08 拆分后，**数值部分 `supported`，比较部分 `partial`（A_v6/A_v2）**；用户原句判 "
        "`unsupported` 的严格口径应落到 `C08B`，不应再惩罚 `C08A`。A_v6 的 `partial` 仍偏宽。",
        "",
        "## 影响面（离线审计）",
        "",
        "15 个 source group、175 条 claim 上，旧切句会误断的缩写边界 **988** 处；其中紧跟缩写边界的"
        "数字逗号残句 **175** 条，全部被新切句合并回完整句。但 175 条 claim 的 evidence 只有 "
        "**1 条**（C02）以数字逗号开头，说明 bug 在全文抽取层影响面不小，真正漏到 claim 层的只有 C02。",
        "逐组明细与样例见 `../../fix_abbreviation_impact.md` / `.json`。",
        "",
        "## C02-only 敏感性（保留 175 分母）",
        "",
        "只把 C02 换成完整句并采用 `C02-FIX`：A_v6 strict 167/175（95.4%）→168/175（96.0%），"
        "ResearchOS 57/60（95.0%）→58/60（96.7%）；A_v2 原本已 supported，维持 164/175"
        "（93.7%）。C08 未拆、分母未改；这不是新的官方分数。详见 "
        "`../../sensitivity/support_score_c02_corrected.md` / `.json`。",
        "",
        "## v2 全量重跑（176 条）",
        "",
        "C02 换完整句、C08 一拆二后，v2 单独重跑 A_v6/A_v2：两者均 **169/176（96.0%）**。"
        "但 174 条共有 claim 中有 **7 条**标签漂移，其中 **5 条**所在 group 的 packet 没改，"
        "属于重跑噪声；A_v2 的 96.0% 里有 **+4 条**来自这种漂移。修复-only 口径为 "
        "A_v6 169/176（96.0%）、A_v2 165/176（93.8%）。v2 不替换 v1 官方分数；详见 "
        "`../../../p1-support-fulltext-v2/support_score_v2.md`。",
        "",
        "稳定性复查：3 个未改 group / 48 条重跑，v2 vs repeat 的 A_v6 变化 **2 条**、"
        "A_v2 **0 条**；repeat 校正后 A_v6 **167/176（94.9%）**、A_v2 **169/176（96.0%）**。"
        "A_v6 的 96.0% 不稳定；A_v2 的 96.0% 稳定，但相对 v1 的 4 条偏移是持续性模型状态差，"
        "仍不能归因于 C02/C08 修复。",
        "",
        "## v2.1 C08B 判定边界修复",
        "",
        "只把脚注 5 补进 C08B 的 `evidence_text` 后，两个判官仍给 `partial`，所以根因是规则而不是证据缺失。"
        "v2.1 新增任务级全文补丁：单一核心断言若依赖原文明示 `incorrect` 的数值，判 `unsupported`；"
        "复合句或多值表格中只有一部分被否定时仍判 `partial`。冻结的 A_v6/A_v2 基础 prompt 未改。",
        "",
        "只重跑 LERF **1 组 / 29 条**，其余 147 条沿用 v2。最终 C08B 在 A_v6/A_v2 均为 "
        "**`unsupported`**；`ROS:report:aioir_004:09` 在 A_v2 从 `supported` 降为 `partial`，"
        "A_v6 保持 `partial`；两条 KinD 有效、DeepUPE 无效的复合 claim 均保持 `partial`。",
        "",
        "仅 C08B 修正时 strict 不变（A_v6/A_v2 均 169/176，96.0%）；refined 合并口径为 "
        "A_v6 **169/176（96.0%）**、A_v2 **168/176（95.5%）**。初版过严规则曾把 4 条整体降为 "
        "`unsupported`，已弃用，不进入最终分数。详见 "
        "`../../../p1-support-fulltext-v2-1/support_score_v2_1.md`。",
        "",
        "A/B 一致从 **172/176（97.7%）** 提升到 **173/176（98.3%）**，κ 从 **0.703** 变为 **0.793**。",
        "",
        "## 产物",
        "",
        "- `fix_items.json`：3 条修复 claim 的原文与来源。",
        "- `labels_a_v6.json` / `labels_a_v2.json`：修复后重跑标签与理由。",
        "- `raw_a_v6.jsonl` / `raw_a_v2.jsonl`：两组原始响应与 token。",
        "- `fix_groups_manifest.json`：两个全文 source group。",
        "- `../../fix_abbreviation_impact.md` / `.json`：15 个 source group 的缩写断句影响面。",
        "- `../../sensitivity/support_score_c02_corrected.md` / `.json`：C02-only 敏感性。",
        "- `../../../p1-support-fulltext-v2/support_score_v2.md` / `.json`：176 条 v2 修正 packet 重跑。",
        "- `../../../p1-support-fulltext-v2-1/support_score_v2_1.md` / `.json`：C08B 明确否定规则与 LERF 重跑。",
        "",
        "## 边界",
        "",
        "这不是对 175 条的重跑，也不改变 `report_citation_support` 的 `NOT_MEASURED` 状态；"
        "它只证明 C02/C08 两条的 claim 构造问题可以被隔离。",
        "",
        "代码回归：`test_evidence_offsets.py` + `test_report_ledger_metrics.py` 共 21 passed；"
        "3 个 P8 golden 回归通过；全量 pytest exit 0。数字残句分类规则未改，避免把 "
        "“1, an image…” 这类正常句误判为 `TRUNCATED`。",
        "",
        "实际抽取验证：`reports/bench-p8-round2/bench.db` 的 `chunk_0ddef155236d` 经 "
        "`HeuristicEvidenceExtractor` 抽取，C02 目标句 chars 0–145，"
        "`chunk.text[start:end] == text`，同一 chunk 数字逗号残句 0 条。",
        "",
    ]
    REVIEW_MD.write_text("\n".join(lines), encoding="utf-8")

    print(f"wrote {REVIEW_MD}")
    print(f"wrote {REVIEW_JSON}")
    print(f"labels A: {labels_a}")
    print(f"labels B: {labels_b}")
    print(f"A/B agreement: {ab_agree}/{len(rows)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

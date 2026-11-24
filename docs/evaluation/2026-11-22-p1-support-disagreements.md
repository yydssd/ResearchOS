# P1 引用支持 · 23 条异议裁决表

## 状态

- 来源：A_v6 与 A_v2 两路 `deepseek-flash` 判官在 175 条 report claim 上不一致的 23 条。
- 当前状态：`SUPERSEDED_BY_FULLTEXT`（2026-11-23）。给足完整解析论文后，23 条 A_v6/A_v2 已 23/23 一致（22 supported、1 partial）；本表保留为历史问题现场，不再要求真人逐条盲标。
- 全文复核见 `docs/evaluation/2026-11-23-p1-fulltext-support.md`；`support_score.json` 仍是原 A_v6/A_v2 的 900 字窗口筛查值，未改。
- 配对分布（A_v6 vs A_v2）：**15 条 supported/partial、7 条 partial/supported、1 条 unsupported/partial**；A_v6 与 A_v2 的标签顺序在表内已按固定种子随机化为判官甲/乙。
- 这不是新的两人盲标，也不是人工校准；它只是把 23 条分歧抽出来做第三裁决。

## 表

- `support_disagreements_review.md`：**主审验表**，逐条展开完整 claim + evidence + 两路标签与理由；650–780 字原文长段不贴，只保留 ≤220 字短段；留 `☐ supported ☐ partial ☐ unsupported` 与备注行。
- `support_disagreements_blind.md`：纯盲判紧凑版，完整 claim + evidence，不含两路标签、理由、系统或模型；长原文不贴，需要时按 `ID` 单独展开；不要先看 `support_disagreements_review.md`。
- `support_disagreements.csv`：23 行，UTF-8 BOM；列为
  `blind_id, claim_text, evidence_text, source_title, section, source_excerpt, label_1, reason_1, label_2, reason_2, adjudicated_label, notes`。仅内部备选。
- `support_disagreements_blind.csv`：同一 23 行的纯盲判 CSV 备选；用户已明确不以 CSV 交付。
- `support_disagreements.json`：同内容结构化版本；系统、模型、原始 claim id 已移除。
- `p1_support_disagreements.html`：同一 23 条的裁决界面；选择自动保存在本机浏览器，可导出 `support_disagreements_adjudicated.csv`。
- `support_disagreements_mapping.json`：**私有映射**，记录 `blind_id` 对应的系统、任务、run、原始 claim id 与两路 profile；不得交给标注者。

## 裁决规则（三分类）

| 标签 | 判定 |
|---|---|
| `supported` | 实体、数值、范围与结论强度都被 evidence 完整支持；没有夸大、没有漏关键限定。 |
| `partial` | 主干对，但范围/条件/代价/结论强度有一处实质降级；数字只对一半、限定条件被省略也归这里。 |
| `unsupported` | 核心断言不被 evidence 支持：实体/方法被换、关键数值不符、把机制/图注说成结果、主语不是这篇论文的方法。 |

- 必须三选一；无法判断时写 `notes=cannot_determine`，不要新增第四类。
- 含数字的 claim 逐项对照数字、单位与差值。
- 若 claim 省略 evidence 明确写出的设定、代价或 trade-off，且没有把范围限定到对应设定 → `partial`。

## 回收

1. 标注者在 `support_disagreements_review.md` 或 `support_disagreements_blind.md` 的 `裁决` 行勾选 `☑`，或在行后写 `supported` / `partial` / `unsupported`；CSV 仅作内部备选，不作为交付格式。
2. 协调人用私有映射把 `blind_id` 合回 `system/task/run/claim_id`。
3. 裁决完成后重新跑 `scripts/score_p1_support.py` 之外的新评分（本轮尚未实现裁决合并；当前 `support_score.json` 仍是原 A_v6/A_v2 筛查值）。
4. 不得把 23 条裁决直接写成 `report_citation_support=MEASURED`；它仍只是 `SCREENING_ONLY` 的第三裁决样本。

## 边界

- 23 条全部来自 Baseline A/B（A 15、B 8），没有 ResearchOS 分歧；因此裁决结果只能修正 Baseline 的 `partial/supported` 边界，不能给 ResearchOS 增加独立支持证据。
- 两路标签与理由均可见；系统、模型、原始 id 不可见。判官甲/乙的 profile 顺序已按固定种子随机化。
- 23 条是分歧富集样本，不是 175 条的分层随机样本；任何比例都不能外推为总体支持率。

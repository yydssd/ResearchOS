# P2：report / ledger 指标规格

- **日期**：2026-11-18
- **状态**：已实现（2026-11-18；实现记录见 `2026-11-18-p8-p2-implementation.md`）
- **依据**：P0 artifact 审计、P1/P1b citation 校准、round4 scorecard、Baseline A/B 报告
- **目的**：把“证据账本”和“人类可读报告”分成两个 artifact、两套分母、两套指标，停止用 ledger 指标冒充 report quality。

## 0. 一句话结论

P8-v1 的核心交付物错位不是“指标算错了”，而是**同一个 `render_memo` 同时承担了 ledger 和 report 两种角色**：

- round4 的 memo 有 **1,004 claims / 915,012 字符 / 平均 183,002 字符每篇**，每 critical fact 对应 **60–81 claims**，结论只有 **2 句聚合计数散文**（P0 审计）；
- Baseline A/B 是 **3,400–4,400 字符、27–30 claims** 的短报告；
- 两者不能用同一套 `completeness / unsupported_claim_rate / citation_support` 横比。

因此 P2 必须先定义 **`ClaimLedger`（机器账本）** 与 **`ResearchReport`（人类报告）**，再把指标分层。`citation_support` 在 P1b 后仍只能作筛查，不得作为 report quality 的主指标。

## 1. 两个 artifact

### 1.1 `ClaimLedger`（证据账本）

用途：机器可读、全量、可审计；回答“系统从语料里抽出了哪些 claim、各自挂在哪条 evidence 上”。

建议 schema（最小字段）：

| 字段 | 类型 | 说明 |
|---|---|---|
`ledger_id` | str | 稳定 id，如 `ledger_<run_id>` |
`run_id` / `task_id` | str | 来源 |
`claims[]` | list | 见下 |
`claim_count` | int | 全量 claim 数 |
`source_version_count` | int | 覆盖的 source version 数 |
`generated_at` | str | ISO 时间 |

单条 `LedgerClaim`：

| 字段 | 类型 | 说明 |
|---|---|---|
`claim_id` | str | 稳定 id |
`claim_text` | str | 原文 claim（不得截断到无法判断） |
`claim_kind` | enum | `finding` / `background` / `method` / `quantitative` / `table_fragment` / `figure_caption` / `truncated` |
`claim_scope` | str | 任务/数据集/指标范围 |
`evidence_ids` | list[str] | 支持该 claim 的 evidence，按 `evidence.id` 升序 |
`primary_evidence_id` | str | **最小 `evidence.id`**，不得按长度/分数另选 |
`support_status` | enum | `SUPPORTED` / `UNSUPPORTED` |
`locatable` | bool | 现有 `check_citations` 结果 |
`verbatim_evidence` | bool | `claim_text == evidence_text`（strip 后） |
`provenance` | obj | section/page/char offsets |
`created_by` | str | 抽取器/模型版本 |

**硬规则**：

- `table_fragment` / `figure_caption` / `truncated` **不得进入 support 分母**，只作为 ledger 诊断项；
- `verbatim_evidence=true` 的 claim 单独分层，不混入“综合 claim 支持率”；
- ledger 可以保留全部 claim，但不能直接把 `ledger_claim_count` 当成“报告写了多少主张”。

### 1.2 `ResearchReport`（人类报告）

用途：给人读的叙事交付物；回答“这篇报告说了什么、每个关键结论是否有引文、是否覆盖 critical facts”。

建议 schema：

| 字段 | 类型 | 说明 |
|---|---|---|
`report_id` | str | 稳定 id |
`run_id` / `task_id` | str | 来源 |
`title` | str | 报告标题 |
`sections[]` | list | `{heading, paragraphs[], claim_ids[]}` |
`selected_claim_ids` | list[str] | 只放报告正文实际引用的 claim，通常 5–20 条 |
`report_char_count` | int | 正文（不含 ledger 附录） |
`critical_fact_coverage` | obj | 任务 critical facts 的覆盖状态 |
`citations[]` | list | 报告正文中每条引文的 evidence_id/source |
`render_mode` | enum | `report` / `ledger_appendix` |

**硬规则**：

- `ResearchReport` 必须从 `ClaimLedger` **选择** claim，不把 ledger 全量拼进正文；
- 报告正文里的每个数字/结论必须能追溯到 `claim_id` 或 `evidence_id`；
- 报告可以选择 `finding` / `quantitative` / `method`，但不得选择 `table_fragment` / `figure_caption` / `truncated` 作为正文主张；
- 若报告只覆盖部分 critical facts，必须显式写 `coverage_gaps`，不能靠 1,004 条 claim 的数量掩盖。

## 2. 指标分层

### A. Ledger diagnostics（只作诊断，不作质量结论）

| 指标 | 定义 | 用途 |
|---|---|---|
`ledger_claim_count` | 全量 claim 数 | 规模 |
`ledger_supported_rate` | `SUPPORTED / 全部 claims` | 账本完整性，不是报告质量 |
`ledger_unsupported_count` | `UNSUPPORTED` 数 | 粗筛 |
`ledger_verbatim_rate` | `verbatim_evidence=true / all claims` | 构造性上限，必须报 |
`ledger_duplicate_rate` | 去重后重复 claim 比例 | 防止刷量 |
`ledger_claims_per_fact` | claims / critical facts | 过度展开诊断 |
`ledger_char_count` | 账本字符数 | 体量 |

**不得**把 `ledger_supported_rate` 当作 `citation_support` 或“科学支撑率”；不得用 ledger 的 1,004 条 claim 与 baseline 的 27–30 条 claim 直接算 completeness。

### B. Report quality（唯一可与 Baseline A/B 横比的一层）

| 指标 | 定义 | 分母 | 说明 |
|---|---|---|---|
`report_claim_count` | 报告正文实际主张数 | report | 不含附录 ledger |
`report_citation_support` | 报告正文 claim 被 evidence 支持的比例 | report claims | **需独立 judge + 真人校准**；未校准前 `NOT_MEASURED` |
`report_unsupported_rate` | 报告正文 unsupported / report claims | report claims | 与 ledger 的 `unsupported_claim_rate` 分开 |
`report_citation_locatability` | 报告正文引文可定位比例 | report citations | 现有 locatability 的 report 版 |
`report_critical_fact_coverage` | critical facts 被报告正文覆盖的比例 | critical facts | 与 P8 的 `citation_completeness` 区分 |
`report_completeness` | critical facts 在报告正文有对应句子的比例 | critical facts | Baseline 可直接比 |
`report_concision` | report_char_count / report_claim_count | report | 防止用长度冒充深度 |
`report_source_coverage` | 报告引用的 distinct source / 任务要求 | task sources | 与 P6 检索层分开 |

**硬规则**：

- `report_citation_support` 只在 **report claim** 上计算，不能在 ledger 的 921 条上算完再贴到报告上；
- 报告 claim 必须先通过 `claim_kind` 过滤：表格/图注/截断句不得进入分母；
- 与 baseline 横比只用 B 层；跨模型比较必须标 `model_mismatch=true`，不得直接合并数字。

### C. Retrieval / method / token（各自独立，不混入 report quality）

| 指标 | 口径 | 备注 |
|---|---|---|
`fact_chunk_hit_rate` | 检索层：critical fact 的短语是否在 top-k chunk 中 | P6 已实现；不是 report score |
`source_coverage` | 任务要求的来源是否被检索/引用 | P6 为 3/3 |
`method_acquisition` | 种子 6 篇 × 4 层 | `PROVISIONAL`；L3 `CONFIG_GATED` |
`llm_input_tokens` / `llm_output_tokens` | provider usage | 三态：MEASURED / NOT_APPLICABLE / NOT_MEASURED |
`cost_usd` | 只有配了 `price_per_million` 才是金额 | 未配价目时 `None` + `NOT_APPLICABLE`，**不得写 0.0** |
`conclusion_claim_coverage` | 结论句是否对应 claim | 2 句聚合近退化，只作结构检查 |

## 3. 分母规则（必须写进代码与报告）

| 指标 | 正确分母 | 禁止 |
|---|---|---|
`ledger_supported_rate` | 全部 ledger claims（可按 `claim_kind` 分层） | 不得当 report quality |
`report_citation_support` | report claims，排除 table/figure/truncated | 不得用 1,004 / 921 直接代 |
`report_completeness` | task critical facts | 不得用 claim 数代 |
`unsupported_claim_rate`（旧主指标） | major claims，保持 **0/110** | 不得用 83/1004 替换 |
`citation_support`（旧全量） | 921 SUPPORTED round3 claims | 不得升级为科学支撑率；P1b 后仍 `SCREENING ONLY` |
`citation_locatability` | 有 citation 的 claims | 不得当 support |

## 4. 实施顺序（建议，不在本规格中写代码）

1. **models**：给 `Claim` 增 `claim_kind` / `is_report_eligible`；给 `Run`/scorecard 增 `artifact_kind`。
2. **renderer**：拆 `render_ledger()` 与 `render_report()`；`render_memo` 保留为兼容别名，默认输出 ledger；report 只选 5–20 条 eligible claims，附 `selected_claim_ids`。
3. **metrics**：`score_run()` 返回 `ledger_metrics` 与 `report_metrics` 两组；baseline 只读 `report_metrics`；旧字段保留但标 `legacy_ledger`。
4. **cost**：`cost_usd` 改为 `float | None` + `cost_status`；无价目时 `NOT_APPLICABLE`，不写 0.0。
5. **tests（先红后绿）**：
   - T1 ledger/report 分母分离；
   - T2 table/figure/truncated 不进 report 分母；
   - T3 空报告 → `report_* = NOT_MEASURED`，不是 0；
   - T4 baseline 只读 report metrics；
   - T5 同一 claim 只能在 report 出现一次；
   - T6 `cost_usd=None` 时不写 0.0；
   - T7 旧 `citation_support` 仍 `SCREENING ONLY`；
   - T8 `report_citation_support` 未过真人校准前 `NOT_MEASURED`。
6. **gate**：report-level citation judge 必须独立于旧 claim judge；先做 30–50 条真人校准，κ ≥ 0.60 才可作 B 层主指标。

## 5. 对 P8 当前数字的影响

- P0 的 **1,004 claims / 921 SUPPORTED / 915,012 字符** 保留为 **ledger diagnostics**，不再作为报告质量。
- `citation_support` 92.18% 保留为 **旧 claim-level 筛查**；P1b 后仍不能作主指标。
- `unsupported_claim_rate` 主口径 **0/110 major claims** 不变；83/1004 只作全 claim 边界。
- round4 的 `conclusion_claim_coverage=2/2` 保留为结构检查，不是报告结论质量。
- 与 Baseline A/B 的横比推迟到 B 层实现后；当前任何“ResearchOS vs baseline”的报告级结论都不成立。

## 6. 验收标准

- 同一 run 能同时产出 `ClaimLedger` 与 `ResearchReport`，且 `report.selected_claim_ids` 是 ledger 的子集；
- 报告级指标分母可手算复核，表格/图注/截断句为 0；
- 旧指标仍可复现，但被显式标为 `legacy_ledger` / `SCREENING ONLY`；
- `cost_usd` 未配价目时为 `None`，不是 0.0；
- 测试至少覆盖 T1–T8；全量 pytest 不引入新红；
- 报告明确写“ledger diagnostics ≠ report quality”，且 baseline 横比只用 B 层。

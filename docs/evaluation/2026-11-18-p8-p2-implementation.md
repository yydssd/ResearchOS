# P2 实现：ClaimLedger / ResearchReport 分离

- **日期**：2026-11-18
- **规格**：`docs/evaluation/2026-11-18-p8-p2-report-ledger-spec.md`
- **代码**：`src/research_os/reporting/artifacts.py`、`src/research_os/benchmark/metrics.py`、`src/research_os/benchmark/baselines.py`
- **脚本**：`scripts/render_p8_reports.py`
- **测试**：`tests/unit/test_report_ledger_metrics.py`（13 passed）
- **真实数据**：`reports/p8-closeout-p2/`（round4 5 个 run，0 API）

## 做了什么

1. 新增 `ClaimLedger`：全量 claims + `claim_kind` + `primary_evidence_id` + `verbatim_evidence`；ledger 只作诊断。
2. 新增 `ResearchReport`：从 ledger 里选 **最多 12 条** supported、report-eligible claim；表格/图注/截断句不进入报告；critical facts 优先选入。
3. `render_memo` **未改动**，round3/round4 的 memo 字节与旧行为保持兼容。
4. `score_run()` 现在同时返回 `ledger_*` 与 `report_*` 两组指标；旧指标保留，但都不再被解释成 report quality。
5. `report_citation_support` 固定 `NOT_MEASURED`，等待独立的 report-level judge + 真人校准。
6. `cost_usd` 增加 `cost_price_configured`：未配价目时 `value=None`、`status=NOT_APPLICABLE`，不再写 `0.0`。
7. `scripts/render_p8_reports.py` 可从 bench DB 重新生成 5 份 report 与 `summary.json`。

## round4 真实结果

| task | ledger claims | report claims | critical fact coverage | report verbatim | report locatability | concision chars/claim |
|---|---:|---:|---:|---:|---:|---:|
| aioir_001 | 217 | 12 | 0.667 | 1.0 | 1.0 | 355.5 |
| aioir_002 | 182 | 12 | 0.667 | 1.0 | 1.0 | 334.0 |
| aioir_003 | 243 | 12 | 1.0 | 1.0 | 1.0 | 341.3 |
| aioir_004 | 180 | 12 | 1.0 | 1.0 | 1.0 | 312.3 |
| aioir_005 | 182 | 12 | 0.667 | 1.0 | 1.0 | 333.5 |

`report_citation_support` 5/5 为 `NOT_MEASURED`；`cost_usd` 5/5 为 `NOT_APPLICABLE`；`report_source_coverage` 5/5 为 1.0（报告引用了任务要求的 3/3 sources，不是检索层指标）。

产物：`reports/p8-closeout-p2/aioir_001.md`…`aioir_005.md`、`summary.json`（report/ledger 指标）、`scorecard.json`（5 张卡、45 个 `report_*` 指标，`cost_usd` 5/5 `NOT_APPLICABLE`）。

## 关键发现

- **report 不是 ledger 的缩写版**：217/182/243/180/182 条 ledger claims 被压到 12 条报告 claim；报告不再声称自己“有 1,004 条 claim”。
- **report 仍然是“引文拼贴”**：5/5 `report_verbatim_rate=1.0`，所有被选中的报告 claim 都与 supporting evidence 原句相同。这不是综合/抽象，只是“挑出的引文”。
- **critical fact coverage 0.667–1.0**：任务事实优先选入后，4/5 仍缺一个 fact；不是检索不到，而是当前 claim 池里没有可报告的非片段 claim 覆盖它。报告末尾现在会显式列出未覆盖的 critical fact，不再用 ledger 数量掩盖。
- **locatability 1.0 不是 support**：`report_citation_locatability` 只证明 offset/引文可定位；`report_citation_support` 仍为 `NOT_MEASURED`。
- **cost 语义修正生效**：round4 的 `cost_usd` 从“0.0 占位”变为 `None / NOT_APPLICABLE`。

## 限制

- `claim_kind` 是启发式，不是语义分类器；它足以挡住明显的表格/图注/截断句，但会漏掉一些“看似句子、实为表头”的 claim。
- report 目前是**抽取式报告**（extractive），不是生成式综合；`report_verbatim_rate=1.0` 是 P2 的起点，不是终点。
- `report_citation_support` 还没有真实标签；不能把 `report_unsupported_rate=0.0` 读成“报告没有不支持主张”——它只是“报告只从 SUPPORTED 里选”的构造性结果。
- 与 Baseline A/B 的横比仍未成立：Baseline 旧结果是 `deepseek-v4-pro` 历史数据，P2 的 report 层还没有同模型 baseline。

## 复现

```powershell
$env:PYTHONPATH="D:\ResearchOS\src"
& "D:\Anaconda\envs\reOS\python.exe" "D:\ResearchOS\scripts\render_p8_reports.py"
```

脚本只读 round4 bench DB 与 tasks，不调用任何外部 API。

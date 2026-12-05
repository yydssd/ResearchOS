# MVP-1 规范题端到端复核（FReSH-IR，2026-12-05）

> 目的：用当前代码重跑外部审验（基线 `fd87b94`）指定的 §36 规范验收题，
> 确认“问题 → 阅读 → 表格事实 → 可追溯 memo”这条链在真实论文上成立。
> 这是机械可追溯性 + 表格事实正确性的复核，**不是**语义 citation_support
> 的测量（后者仍 `NOT_MEASURED`）。

## 1. 验收题与运行

- 问题：`Does FReSH-IR beat AdaIR on runtime and average PSNR-Y?`
- 来源：锁定版本 `https://arxiv.org/html/2609.02839v3` 的本地缓存
  `.holdout_cache/2609.02839.html`（gitignored，可重新下载）。
- run：`run_cb19f2ba4012`，DB `reports/mvp-fresh/check7.db`（gitignored）。
- 单命令、固定本地源、无联机检索、未调用付费模型。

## 2. Table Answer（brief 原文）

```text
- Table 1 · PSNR-Y（Average）：AdaIR† 31.58 dB vs FReSH-IR 31.11 dB；AdaIR† 更高 0.47 dB。
- Table 1 · Runtime：FReSH-IR 11.42 ms vs AdaIR† 58.64 ms；FReSH-IR 更低 47.22 ms。
- 结论：问题要求的联合比较不成立——AdaIR† 在 1 项领先, FReSH-IR 在 1 项领先。

Footnotes:
- AdaIR†：The values for † methods are collected from [18].
```

这正是审验要求的取舍答案：FReSH-IR 更快（11.42 vs 58.64 ms），但平均
PSNR-Y 更低（31.11 vs 31.58 dB），不能宣称“全面胜过 AdaIR”。AdaIR 带 †、
数值取自引用 [18] 的脚注被保留，没有把整张表说成作者同条件复跑。

## 3. 四个数字的结构化证据

`quantitative_evidence` 中（Table 1，section `4.2 Quantitative Results`）：

| method | metric | value | unit | dataset |
|---|---|---:|---|---|
| AdaIR† | Runtime | 58.64 | ms | — |
| AdaIR† | PSNR-Y | 31.58 | dB | Average |
| FReSH-IR | Runtime | 11.42 | ms | — |
| FReSH-IR | PSNR-Y | 31.11 | dB | Average |

两条 Table Answer 引用的证据 `e_dbd4b44c5804`（AdaIR† 行）、
`e_65d71cd33f95`（FReSH-IR 行）的字符偏移都能逐字切回原表格行文本。

## 4. 可追溯性复核

```powershell
$env:PYTHONPATH='src'
D:\Anaconda\python.exe scripts\verify_run_traceability.py --db reports\mvp-fresh\check7.db
```

输出：`evidence total 277 / offset_ok 277 / mismatch 0 / no_chunk 0 / no_offsets 0`。
全部 277 条证据的存储偏移都能切回其 chunk 原文。该脚本只证明“引文找得到”，
不证明“引文支持结论”。

## 5. 复现整条链

```powershell
$env:PYTHONPATH='src'
$env:RESEARCHOS_DATABASE_URL='sqlite:///D:/ResearchOS/reports/mvp-fresh/check7.db'
D:\Anaconda\python.exe -m research_os.cli run `
    --question "Does FReSH-IR beat AdaIR on runtime and average PSNR-Y?" `
    --source .holdout_cache\2609.02839.html
D:\Anaconda\python.exe -m research_os.cli report run_cb19f2ba4012
```

## 6. 边界与已知瑕疵

- 单一本地源、无联机检索；brief 明确写“author-reported and source-local”，
  不声称跨源排名或独立复现。
- L3 方法描述缺失（`missing layers: L3`），memo 不推断机制 prose。
- `citation_support` 仍 `NOT_MEASURED`；本复核不升级该主指标。
- Appendix C 的消融表 Table 7 用配置数（`Channels` 超参，行标签 `24`、`48`）
  作行标签。此前 quantitative ledger 把行标签 `24` 存成 `method='24'`，
  等于虚构了一个叫 24 的方法。已修：`table_facts` 识别纯数字行标签为配置索引，
  `method` 置空、配置仍保留在 `row`；`ResNet50`/`3D-UNet`/`AdaIR†` 这类含数字
  的真实方法名不受影响。本题 Table 1 答案不变（用的是 FReSH-IR 行）。
  回归：`tests/unit/test_table_evidence.py` 的
  `test_numeric_row_label_is_a_config_index_not_a_method`、
  `test_named_methods_with_digits_are_not_config_indices`。
- 本复核只覆盖这一道规范题；五题三方基准见
  `docs/evaluation/2026-12-04-mvp5-panel.md`。

## 7. memo 不再把“尝试过”说成“判定了”（2026-12-05 补）

外部审验 P1 指出：真实论文 memo 出现 `coverage 100%`，但唯一候选因缺数据集
被跳过、实际 0 个判定。根因在 `PairingStats.judged = evaluated - failed_pairs`
只减去 raised 的对，**把因缺数据集/指标而跳过的对仍算作 judged**；memo 头
`_stats_lines` 又用 `judged` 和 `coverage` 渲染成 “Assessed N of N (coverage
100%)”，于是 0 个真实判定也被说成 100% 覆盖。

修复（只改报告口径，不改配对/判定逻辑）：

- `PairingStats` 新增 `emitted`（= `emitted_by_type` 之和，真正产出关系的对数）
  与 `judgment_rate`（= `emitted / total_before_cap`）。`judged`/`coverage`
  语义保持不变（尝试且未 raised 的比例），基准与截断测试不受影响。
- supervisor 的 `CONTRADICTION_ASSESSED` 事件增记 `emitted`、`judgment_rate`。
- memo 头改为：`Attempted {evaluated} of {total} candidate pairs; {emitted}
  produced a judgment (judgment rate {rate:.0%}).` 不再出现含糊的
  “Assessed … coverage 100%”。跳过明细、`Not judged`（raised）、`Not written`
  （跨 run 拒绝）照旧。对旧事件 payload（无 `emitted` 键）回退到
  `assessments`/`by_type` 求和，向后兼容。

本题 run 的 memo 现显示：`Attempted 0 of 0 candidate pairs; 0 produced a
judgment (judgment rate 0%). Skipped: 1128 self pairs without a dataset or
metric. No comparable claim pair in this run.`——诚实说明“没有可比的 prose
对”，表格事实仍在 Table Answer / quantitative ledger，不冒充 prose 判定。

回归：`tests/unit/test_contradiction_assessor.py` 的
`test_emitted_and_judgment_rate_exclude_scope_skips`；
`tests/integration/test_contradiction_run.py` 的
`test_skipped_pair_is_not_reported_as_a_judgment`（缺数据集跳过 → 判定率 0%，
不得出现 `coverage 100%`）；`test_contradiction_memo.py` 与
`test_contradiction_run.py` 原有断言同步更新为新口径。
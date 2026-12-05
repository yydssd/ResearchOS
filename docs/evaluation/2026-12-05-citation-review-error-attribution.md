# 30 条 citation-support 分歧归因（AI 裁决版）

日期：2026-12-05。输入是用户复审后全部按 AI 标签裁决的 9 条人工/AI
分歧；标签见 `docs/evaluation/2026-12-05-citation-review-adjudication.md`。
这批是 boundary-enriched，只能做错误归因，不能估计总体比例。

## 1. 归因结果

| review_id | 系统 | item | 原人工 | AI/最终 | 归因 | 是否 ResearchOS 缺陷 |
|---|---|---|---|---|---|---|
| CAL-05 | ROS | `ROS:report:aioir_002:07` | partial | supported | 报告引用了同主题但不同的 evidence 句，claim 与 evidence 不是同一句 | 是：引用映射 |
| CAL-08 | BB | `BB:baseline:aioir_005:r1:04` | supported | unsupported | claim 写 WeatherPrompt，证据在讲 ADSM，实体归属错 | 否：Baseline B |
| CAL-10 | BA | `BA:baseline:aioir_001:r1:05` | supported | partial | 数值 claim 缺少 “respectively” 的逐项对应，AI 判部分支持 | 否：Baseline A |
| CAL-11 | BA | `BA:baseline:aioir_001:r1:01` | unsupported | supported | 84% 参数、80% FLOPs 与证据逐字一致，原人工过严 | 否：无缺陷 |
| CAL-14 | BB | `BB:baseline:aioir_003:r2:06` | supported | partial | 证据说“没有用 prompt”，claim 反写成“prompt learning 被使用”，泛化过头 | 否：Baseline B |
| CAL-17 | ROS | `ROS:report:aioir_005:01` | supported | partial | claim 以 “this” 开头，且省略 reducing diffusion steps 设定，指代和条件都不完整 | 是：claim 上下文 |
| CAL-21 | BB | `BB:baseline:aioir_005:r2:03` | supported | unsupported | 同一类 WeatherPrompt/ADSM 实体错位 | 否：Baseline B |
| CAL-23 | BB | `BB:baseline:aioir_003:r2:03` | partial | supported | “central challenge” 是论文原句，证据支持；原人工过严 | 否：无缺陷 |
| CAL-28 | ROS | `ROS:report:aioir_004:03` | supported | partial | 引用的 DeepUPE5 0.69 dB 被同页脚注声明 [100] 数值不正确 | 是：证据/脚注 |

计数：ResearchOS 3 条、Baseline A 2 条、Baseline B 4 条；其中 2 条是
原人工标签过严、无系统缺陷。基线错误不进入 ResearchOS 的修复范围。

## 2. 已修：CAL-05 的引用映射

`report:aioir_002:07` 的 claim 是 Waternet/Ucolor 那句，但报告原先引用
`e_58a7a6c0f1f9`（“While simpler methods such as WaterNet…”），不是
claim 的原句。原因是 `_evidence_ids()` 对合并 claim 的多个 support 按
evidence id 排序，取第一个；id 最小的那条恰好是同主题的另一句。

修复：`reporting/artifacts.py::_evidence_ids()` 改为按
“文本完全一致 → 词重合度 → id”排序。重新渲染 60 条 ResearchOS 报告后，
只有 1 条引用发生变化，正是 `aioir_002:07`：现在引用
`e_b5b822889728`，与 claim 文本逐字一致。未调用模型，未改变 claim 集合。

回归：`tests/unit/test_report_ledger_metrics.py::test_t8b...`。

## 3. CAL-17 已加上下文，CAL-28 已加检测

- **CAL-28（脚注否定）**：claim 引用 DeepUPE5 的 0.69 dB，同页脚注
  “Note that the quantitative results reported in [100] are incorrect.”
  使该数字失效。已在 `claim_builder.py` 增加
  `cited_value_disputed_by_source`：当 claim 含 `[N]`，同一 chunk 的后续
  句子出现 correction 词（incorrect / not correct / erratum 等）且再次引用
  `[N]` 时，给 claim 加该条件并把置信度降为 LOW。claim 不删除、原文不改写；
  `render_research_report` 会在该 finding 后打印
  `_(source note disputes the cited value)_`，memo 的条件行也会显示 flag。
  回归：`tests/unit/test_claim_markers.py`、
  `tests/unit/test_report_ledger_metrics.py`。该检测只对重新构建的 claim
  生效，冻结的 P8 SQLite 尚未回填，所以当前报告里 CAL-28 仍不会显示
  flag；下一次新 run 会带上。
- **CAL-17（指代/条件）**：claim 是 “However, this comes at the cost of
  slightly degraded performance, with PSNR dropping to 24.75 dB.”。证据原句
  也这样写，但 “this” 指前文的 reducing diffusion steps；claim 单独出现时
  指代不清。直接过滤开头为 this/it/these 的 claim 会删掉这条关键事实
  （`aioir_005` 覆盖从 0.667 降到 0.333），已放弃。现在 `ReportClaim`
  带上 `context`，`render_research_report` 对 anaphora 开头的 finding 打印
  前一句/两句作为 `_Context:`，claim 原文和 verbatim 定位不变。重渲染后
  `aioir_005` 的第一条 finding 已带 “reducing the number of diffusion
  steps” 的上下文。回归：
  `tests/unit/test_report_ledger_metrics.py`。

这两条都需要新的回归样本，且不能借这 30 条调 prompt 刷一致率。

## 4. 边界

- 本轮没有重跑 citation-support 模型，`report_citation_support` 仍是
  `NOT_MEASURED`；引用映射修复只证明“引用的句子对了”，不证明文意支持。
- 基线 4 条错误只作为对照，说明 baseline 的 claim 生成也会串实体/泛化；
  不能拿它们反推 ResearchOS 的语义正确率。
- 30 条是 boundary-enriched，不能报总体错误率。

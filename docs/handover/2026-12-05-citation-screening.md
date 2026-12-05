# 2026-12-05 — 五题面板的语义引用支持筛查

## 本轮目标

外部审验的剩余 P1 是“引文找得到 ≠ 引文支持结论”。此前五题面板的
`citation_support` 一直是 `NOT_MEASURED`，panel 只能报严格事实覆盖和
引用可定位。本轮补一层全文 AI 筛查，并单独标注，不升级主指标。

## 做了什么

1. **修 PDF 页眉残片**
   - `aioir_004` 的报告原先把 `Learning Enriched Features ... 17 47.`、
     `... 15 References 1.`、`... 9 Table 1: ...` 当作 finding。
   - `reporting/artifacts.py` 新增 `_looks_like_page_header()`：识别重复
     标题（title-case）+ 页码 + 空/表题/参考文献残片；同页眉后接真实贡献句
     时保留。
   - 回归：`tests/unit/test_report_selection.py`。

2. **当前 180 条 claim 的全文筛查**
   - ResearchOS 60 条：从 `bench-p8-researchos5b/bench.db` 重渲染，重算报告
     指标到 `reports/bench-p8-researchos5b-rescored/scorecard.json`。
   - Baseline A/B 各 60 条：从 `bench-p8-baseline5-flash-2r/run{1,2}` 建包。
   - 14 个 `(task, source)` 组，整篇解析正文，`a_v6` 冻结 prompt，
     `deepseek-flash`，temperature 0；14 calls，353,333 prompt +
     35,674 completion tokens。

3. **Panel 增加单独筛查行**
   - `build_mvp_panel.py --support-labels ...`。
   - 主指标 `语义引用支持` 仍是 `NOT_MEASURED`；新增
     `语义引用支持（AI 全文筛查，SCREENING_ONLY）`。
   - `scripts/rescore_p8_reports.py` 用于选择器变更后只重算报告指标，不重跑模型。

## 结果

| 系统 | n | supported | partial | unsupported/unclear | strict | Wilson 95% CI |
|---|---:|---:|---:|---:|---:|---|
| ResearchOS | 60 | 58 | 2 | 0 | 96.7% | 88.6%–99.1% |
| Baseline A | 60 | 59 | 1 | 0 | 98.3% | 91.1%–99.7% |
| Baseline B | 60 | 57 | 1 | 2 | 95.0% | 86.3%–98.3% |

修复页眉前 ResearchOS 是 54/60：4 条 `unclear` 全是 `aioir_004` 的页眉/
参考文献/表题残片；修复后 58/60，剩 2 条 `partial`：
`ROS:report:aioir_004:03`（脚注否定 DeepUPE 数值）与
`ROS:report:aioir_005:01`（claim 省略了 reducing diffusion steps 设定）。

旧 30 条真人盲标的原始文件不在当前工作区，且来自旧 175 条 claim，不能
直接并入当前 180 条。能精确对上的 2 条旧裁决曾作为锚点接入，但当前
30 条复核把这两条都判成 `supported`，与旧裁决冲突。为避免用有争议的
标签抬指标，panel 已撤掉锚点，只保留冲突记录。

当前 30 条复核结果：27 supported / 2 partial / 1 unsupported，
exact **21/30（70.0%）**，Cohen's κ **-0.1157**，PABAK **0.4**，
`HUMAN_REVIEW_30_FAILED_GATE`；主指标仍不升级。

用户随后复审了 9 条人工/AI 分歧，认为 AI 标签更有道理，决定全部按 AI
标签裁决。记录为 `USER_ADJUDICATED_AI_PREFERRED`：最终 24 supported /
4 partial / 2 unsupported；9 条分歧逐条可查。该裁决是非盲的（用户已看过
AI 标签），因此不能当人工校准，也不能估计 AI 正确率；`citation_support`
仍保持 `NOT_MEASURED`。裁决后 `ROS:report:aioir_005:01` 与旧裁决一致
（partial），`ROS:report:aioir_004:03` 仍与旧裁决冲突（partial vs
unsupported）。

按这版裁决做了分歧归因：ResearchOS 3 条（CAL-05 引用映射、CAL-17
指代/条件、CAL-28 脚注否定），Baseline 4 条，原人工过严 2 条。CAL-05
已修：`_evidence_ids()` 不再按 evidence id 取第一条，而按 claim 文本
匹配优先排序；重渲染 60 条报告后只有 `aioir_002:07` 的引用从
`e_58a7a6c0f1f9` 变为逐字一致的 `e_b5b822889728`。CAL-28 已加
`cited_value_disputed_by_source` 检测（新构建的 claim 生效，冻结 P8
DB 未回填）；CAL-17 已改为在短报告里附前一句 `_Context:`，不删 claim、
不改原文。归因明细见
`docs/evaluation/2026-12-05-citation-review-error-attribution.md`。

## 产物

- 面板：`reports/mvp5b2/panel.{md,json}`（gitignored）
- 标签：`reports/mvp5-support/fulltext-v2/labels_a_v6.json`
- 原始响应：`reports/mvp5-support/fulltext-v2/raw_a_v6.jsonl`
- 分组：`reports/mvp5-support/fulltext-v2/groups_manifest.json`
- 入库摘要：`docs/evaluation/2026-12-04-mvp5-panel.md`
- 旧人工锚点（冲突记录，不进 panel）：
  `docs/evaluation/2026-12-05-human-support-anchors.json`
- 当前 30 条复核：`reports/mvp5-support/citation-review/review_pack.md`、
  `labels_filled.json`、`score.{json,md}`；私钥 `private_key.json` 不展示给审阅者。
- 用户复审裁决：`reports/mvp5-support/citation-review/adjudication.{json,md}`；
  入库副本 `docs/evaluation/2026-12-05-citation-review-adjudication.{json,md}`。
- 分歧归因：`docs/evaluation/2026-12-05-citation-review-error-attribution.md`。
- 判定规则：`docs/evaluation/2026-12-05-citation-support-rubric.md`。

## 边界与下一步

- 这次是 30 条 boundary-enriched 单审阅者复核，κ 为负，未过门禁；
  `citation_support` 仍是 `NOT_MEASURED`，筛查值不能当正确率。用户复审
  接受 AI 标签，但这是非盲裁决，只作参考集，不作校准。
- 下一步不是在这 30 条上改 prompt 刷一致率；若要升级，仍需按 rubric 做
  新一轮独立复核（两名审阅者、含负例、κ≥0.60、分歧裁决）。
- API 已加 `RESEARCHOS_API_KEY` 与 `RESEARCHOS_SOURCE_ROOT`；仍无 TLS、
  速率限制和用户级授权，不要直接暴露公网。

# P3c 验收记录：判定有效性与 report-level 覆盖口径（离线）

- **日期**：2026-11-19（Asia/Shanghai）
- **验收人**：MainAgent
- **仓库**：`D:\ResearchOS`；HEAD `c3db117`（验收前未 commit）
- **工作树**：93 项未提交（23 M / 70 ??；P3b 时 76 项，P3c 新增 17 项）
- **结论**：**PASS（带边界）**。P3c 离线工具链可复核、可复算；**P8 仍 PARTIAL**，`report_citation_support` 仍 `SCREENING_ONLY`，没有被任何裁决或标注升级为 `MEASURED`。

---

## 1. 交付范围

| # | 项 | 产物 | 状态 |
|---|---|---|---|
| 1 | `loose_match` schema + 15 条 fact 规格 + 匹配 helper + 新指标 | `src/research_os/benchmark/{tasks,metrics}.py`、`src/research_os/reporting/synthesis.py`、`benchmarks/tasks/aioir_001..005.json` | PASS |
| 2 | 离线复算 exact / loose 覆盖 | `scripts/recompute_report_coverage.py`、`reports/p8-closeout-p3c/coverage.{json,md}` | PASS |
| 3 | 盲标包 + κ 计算器 + 一轮独立子 agent 标注 | `scripts/build_report_calibration_pack.py`、`scripts/score_annotator_labels.py`、`docs/evaluation/report-support-full/p3c/` | PASS |
| 4 | hard-negative 候选包 | `scripts/build_report_hard_negatives.py`、`p3c/hard_negatives.json` | PASS（候选，非真值） |
| 5 | 用户两条例裁决落档 | `docs/evaluation/report-support-full/user_adjudication.{json,md}` | PASS |
| 6 | 测试 | 5 个测试文件、新增 17 条用例 | PASS |

**未做（按范围）**：0 API；未重跑 judge/合成；未改 `render_memo`；未改 P3/P3b 既有产物；未补 `report_unsupported_rate` / USD / contradiction recall；未 commit。

---

## 2. 独立复核证据

### 2.1 全量测试

```text
707 tests / 2 skipped / 0 failures / 0 errors
248.173 s，退出码 0，junitxml 三方印证
基线 688 passed / 2 skipped → +17 条新用例
```

定向：基线四文件 + P3c 三新文件 **77 passed**；任务语料校验 `load_tasks(check_corpus=True)` 5/5 任务、15/15 fact 有 `loose_match`、语料锚词全部可查。

### 2.2 字节级不变

| 产物 | 复核 |
|---|---|
| `judge_A.json` / `judge_B.json` / `contrast_pairs.json` / `calibration_subset.json` / `packet_manifest.json` | 用 `judge_report_support.py` 重建到临时目录，**5/5 与现有文件 sha256 完全一致** |
| `reports/p8-closeout-p3/` 5 份 md + `summary.json` + `scorecard.json` | mtime 停在 **2026-11-18 23:48–23:52**，P3c 实施（11-19）后未变 |
| `calibration.json` / `score.json` / `judge_A_labels.json` / `judge_B_labels.json` / `labels_subagent.json` | sha256 与 `user_adjudication.json` 的 `upstream_sha256` 一致；新文件未回填旧文件 |

### 2.3 coverage 复算

| task | claims | exact | loose |
|---|---:|---:|---:|
| aioir_001 | 5 | 2/3 (0.6667) | 2/3 (0.6667) |
| aioir_002 | 7 | 2/3 (0.6667) | 2/3 (0.6667) |
| aioir_003 | 7 | 2/3 (0.6667) | 3/3 (1.0000) |
| aioir_004 | 8 | 3/3 (1.0000) | 3/3 (1.0000) |
| aioir_005 | 8 | 1/3 (0.3333) | 2/3 (0.6667) |
| **合计** | **35** | **10/15 = 0.6667** | **12/15 = 0.8000** |

差异只有两处，且都是语义改写：
- `aioir_003:cf2`：报告用 `outperforms state-of-the-art ... quantitative`，exact 的 `must_match` 短语未全命中；loose 以 `state-of-the-art` + `quantitative` 命中。
- `aioir_005:cf1`：报告写 `a PSNR drop to 24.75 dB`，exact 要求 `PSNR dropping to 24.75 dB`；loose 以 `24.75` + `PSNR` 命中，但**仍不改 exact 的 0.333**。

每 fact 均有 10 键 details（covered / matched_claim_ids / numbers_required·found·missing / any_of·found / source_matched / reason）；`tasks_missing_loose_spec = []`。

### 2.4 独立标注与 κ

| 项 | 结果 |
|---|---|
| 标注包 | 35 条；字段只有 claim/evidence/source；无 A/B/subagent 标签；CSV 的 label/reason 为空 |
| 独立标注 | 34 supported / 1 partial（`aioir_005:01`）；身份 `model-annotated`, `human_calibration=false` |
| vs judge A | agreement 0.9714；κ `null`（A 全 supported，prevalence 退化）；PABAK 0.9429 |
| vs judge B | agreement 1.0000；κ 1.0000；PABAK 1.0000 |
| vs 既有子 agent | agreement 0.9429；κ **−0.0294**；PABAK 0.8857 |
| consensus | 非 null κ 最小值 **−0.0294 < 0.60** → **SCREENING_ONLY** |

**实质发现**：两个模型标注者把两条争议**反向**判了——既有子 agent 判 `aioir_004:03` partial、`aioir_005:01` supported；本次独立标注正好相反。raw agreement 0.9429，κ 却为负。这说明当前 prevalence 下“再加一个模型标注者”无法收敛，**真人校准仍是唯一门禁路径**。

### 2.5 hard-negative 候选包

- n=**34**，`no_candidate`=**1**（`report:aioir_004:02`），35 条全部落位。
- 共享词 min **2** / max **11** / mean **4.65**；同源 33、跨源兜底 1；全部非被引 evidence。
- 每条 `expected="insufficient"`、`needs_adjudication=true`；**不是已证实负例**，不得直接算 precision/recall。

### 2.6 安全与边界

- 4 个新脚本无 `openai` / `httpx` / `requests` / provider / api_key 引用；hard-negative 只读 `mode=ro`。
- 仓库根无 `.env`；新产物 `sk-` 扫描 0 命中。
- 未调用任何 API；未改 `render_memo`；未 commit。

---

## 3. 代码审阅结论

**通过项**

1. `LooseMatch` 拒绝空 spec、拒绝带单位数字；`fact_matches_loose` 用数字 token 边界（`(?<![\d.])…(?![\d.])`），`124.75` 不会命中 `24.75`；`any_of` 走归一化子串；来源匹配复用 `source_matches`。
2. `loose_fact_details` 的 10 键 details 同时被 `metrics.py`、`synthesis.py` 与复算脚本复用，口径没有三套实现。
3. `report_critical_fact_coverage` / `report_completeness` 的 exact 值未变；新指标 `report_critical_fact_coverage_loose` 的 `MEASURED / NOT_MEASURED / NOT_APPLICABLE` 三态完整。
4. 复算脚本只读 packet、不读 DB、不联网；`coverage.md` 明写“不是语义支持判定”。
5. 标注包盲化干净；κ 计算器首轮对单侧分布返回 `null` 而非伪 0（第二轮已改为“单侧常数但 chance<1 时按公式计算”，judge A=0.0；见 §8）；n<30 不升级；非 human 一律不升级。
6. hard-negative 构造排除了被引 evidence，候选不足时不充数。

**非阻塞残留（记录，不在本轮回修）**

1. `score_annotator_labels.py` 的 `notes` 写“every comparator kappa is defined”，但实际 gate 用的是“非 null κ 的最小值”；当前 `--annotator-kind model` 恒 `SCREENING_ONLY`，不影响本轮结论。若未来用 `human` 模式，应把文案改成“每个有定义的 comparator”或要求 A/B/subagent 全定义，二者取一。（第二轮已改为 A/B 各需定义、consensus=min(κA,κB)，note 同步；见 §8）
2. `hard_negatives.json` 的 `by_task` 是嵌套计数，条目只在 `items`；与计划示例的扁平计数略有差异，属格式差异，不影响数据。
3. `coverage.json` 的 fact 条目比契约 10 键多 `exact_claim_ids` / `exact_reason` 两个诊断键；属增量信息，不是口径变更。
4. `consensus_kappa` 未持久化到 JSON 顶层，只出现在 gate/note；可从 `kappa` 复算，属可读性缺口。（第二轮已持久化 `consensus_kappa` 与 `consensus_basis`；见 §8）

**建议人工复核（不阻塞验收）**

- `aioir_005:01`：supported / partial 边界，用户已裁决 partial。
- `aioir_004:08`：证据里 σ 标记有乱码，判 supported 依赖还原。
- `aioir_003:02`：“优于 SOTA”属论文自述式断言，是否降 partial 可再议。

---

## 4. 状态结论

| 项 | 状态 | 说明 |
|---|---|---|
| `report_critical_fact_coverage` | **MEASURED（exact，不变）** | 10/15 = 0.6667；旧口径保留 |
| `report_critical_fact_coverage_loose` | **MEASURED（新诊断）** | 12/15 = 0.8000；paraphrase-robust 覆盖代理，**不是语义支持** |
| `report_citation_support` | **SCREENING_ONLY / 源码层 NOT_MEASURED** | 无真人校准；两条用户裁决只把 strict 从 35/35 改为 33/35，不构成 30–50 条 κ 门禁 |
| `report_unsupported_rate` | **NOT_MEASURED** | 本轮未补 |
| `contradiction_recall` | **NOT_ESTIMABLE** | 无正例分母，未变 |
| `cost_usd` | **NOT_APPLICABLE** | 未配价目，未变 |
| **P8** | **PARTIAL** | 不宣布 DONE |

**用户裁决落档**：`report:aioir_005:01` 与 `report:aioir_004:03` 均 `partial`；report-level strict **33/35 = 0.9429**、lenient **1.0**；标注为 `user-adjudicated (2 claims)`，**不是** 30–50 条真人校准。（第二轮复核后扩展为 4 claims，见 §8）

---

## 5. 验收判定

**PASS（带边界）**。P3c 的离线交付满足计划 §4 的全部可验证项：测试全绿、字节不变、负例可杀、标注盲化、κ 退化有诊断、P3 原件未动、0 API、0 key 泄漏。没有把任何筛查值升级为主指标，也没有把候选 hard-negative 冒充真值。

**未证明**：paraphrase-robust 覆盖不等于语义支持；独立子 agent 不等于真人；hard-negative 不是已裁决负例；P8 的 unsupported/contradiction/USD 仍未测。

---

## 6. 提交计划

验收通过后按用户授权 commit。工作树 93 项（23 M / 70 ??）。**采用单提交**，不按阶段拆：`src/research_os/benchmark/metrics.py`、`tasks.py`、`benchmarks/tasks/aioir_*.json`、`tests/unit/test_benchmark_tasks.py`、`test_report_synthesis.py` 同时含 P0–P3b 与 P3c 的 hunk，按文件拆会把 P3c 归到早期阶段，或把早期阶段归到 P3c；hunk 级拆分又会制造不可独立回滚的半提交。

- **提交信息**：`feat(p8): close out evaluation harness with P0-P3c metric validity work`
- **提交前清理**：仓库根 `.pytest_tmp_p3c*` 已移到 agent 工作区（内容保留，不入库）；`reports/`、`research_os.db` 仍被 `.gitignore` 覆盖，不提交。
- **不提交**：`reports/` 下的运行产物、`data/pdfs|html`、`.env`、临时 key。


---

## 7. 证据路径

- 计划：`docs/superpowers/plans/2026-11-19-p3c-metric-validity.md`
- 覆盖复算：`reports/p8-closeout-p3c/coverage.{json,md}`
- 标注包与评分：`docs/evaluation/report-support-full/p3c/{annotation_pack.json,annotation_sheet.csv,README.md,labels_independent.json,annotation_score.{json,md},red_state.md}`
- hard-negative：`docs/evaluation/report-support-full/p3c/hard_negatives.json`
- 用户裁决：`docs/evaluation/report-support-full/user_adjudication.{json,md}`
- 全量测试：`707 tests / 2 skipped / 0 failures / 0 errors`（2026-11-19，junitxml 在临时目录，未入仓库）
- 基线：`docs/evaluation/2026-11-19-p8-p3b-handoff.md`、`2026-11-19-p8-p3b-acceptance.md`

---

## 8. 复核后更新（2026-11-19 第二轮）

> 本节不修改 §1–§7 的首轮验收原文，只记录用户复核后的 4 条 claim 裁决、1 条口径裁决与第二轮修复。

- **4 条 claim 裁决落档**：`aioir_005:01` partial、`aioir_004:03` partial、`aioir_004:08` supported（σ 串为 PDF 抽取伪影，展示层清洗为 `σ=15, 25, 50`，原始串保留审计）、`aioir_003:02` supported（论文表格与基线指标对照；作者自报、非独立复现）。`user_adjudication` scope n=4；总量仍 **33 supported / 2 partial**，strict **33/35=0.9429**、lenient **1.0**。
- **展示层清洗**：新增 `src/research_os/reporting/display_clean.py`，只作用于 clean 标注视图；`annotation_pack.json` / judge packet / P3 原件未改。clean CSV：`p3c/annotation_sheet_clean.csv`（35 行、单行、无 `source_excerpt`、无 `\sigma`/`2525`/`5050`）。
- **hard-negative**：根因是 `MIN_TERM_LEN=4` 排除 3 字母全大写缩写（DND/SIDD/VDN）；修复后 n=**35**、`no_candidate=0`，`004:02` 命中 VDN 句 `e_1f17bc10356e`。仍是候选、非真值。
- **κ 语义**：单侧常数但 chance<1 时按公式算 κ，judge A=**0.0**（不是 null）；human gate 要求 A/B 均定义且 `min(κA,κB)>=0.60`，subagent 只作诊断。当前 consensus=0.0 → `SCREENING_ONLY`。
- **coverage 口径**：exact 主指标 10/15=0.6667；loose 副指标/诊断 12/15=0.8000，不替代 exact、不称语义支持、不升级 `report_citation_support`。
- **测试**：全量 **718 passed / 2 skipped / 720 collected，0 failed / 0 error**（318.5s，junitxml 权威计数）。
- **状态不变**：P8 仍 **PARTIAL**，`report_citation_support` 仍 `SCREENING_ONLY`；本轮 0 API、未改冻结 packet。
- **决策记录**：`docs/evaluation/2026-11-19-p8-p3c-review-decisions.md`。

---

## 9. 最终补记（2026-11-19，第三轮收口）

> 本节为收口补记，**不修改 §1–§8 的首轮 / 第二轮历史结论**；历史快照数字与冻结 packet 保持原样。完整收口见 `docs/evaluation/2026-11-19-p8-p3c-final.md`。

- **A V2 结果（`strict-a-v2`，35 条全量）**：33 supported / 2 partial，与真人标签 35/35 一致；agreement 1.0000、κA=1.0000、PABAK 1.0000、Wilson 95% CI [0.9011, 1.0000]。出处 `docs/evaluation/report-support-full/p3c/strict_v2_score/annotation_score.json`；标签 `judge_A_labels.strict-v2.json`；prompt 7,509 字符，sha256 `687e7af86dbeeddc417ffad9e1c248ae317848856ea84d4065595be40584b64b`（3 组调用 `prompt_sha256` 一致）。V2 holdout（`strict-a-v2-holdout`，5,790 字符）2/2 label check 通过，n=2 **不算 κ**、不并入全量指标。
- **B baseline 结果**：34 supported / 1 partial，唯一漏判 `004:03`；`p_o=34/35=0.971429`，`p_e=1124/1225=0.917551`，κB=0.653465≈**0.6535**，PABAK 0.9429，Wilson [0.8547, 0.9949]。
- **共识与门禁**：`consensus=min(κA,κB)=0.6535` ≥ 0.60，gate=**`MEASURED_CANDIDATE`**、`human_calibration=true`（同出 `strict_v2_score/annotation_score.json`）；subagent κ 仅诊断，不进 gate。0.6535 是被较弱判官 B 卡住的保守下界，余量仅 0.0535。
- **`b-strict-footnote` 失败记录（未推广）**：6 条 smoke（5 report + 1 跨源对照），`004:03` 抓到 partial ✓，`002:02`/`002:04`/`004:08` 三条 supported 零误杀 ✓，对照 `001:01` 仍 unsupported ✓；但 `005:01` 从 partial **回退为 supported** ✗。2 次调用、prompt 2,687 / completion 839 / 合计 3,526 tokens；按判据停止，**未跑全量 35 条**，未生成 `judge_B_labels.strict-footnote.json`，**保持 B lenient**。三条理由：① `005:01` 属单次采样偶然，加脚注段后未复现；② footnote-only 与稳定守住 `005:01` 结构上不可同时满足；③ 按 2 条 partial 继续调 B 属过拟合（33 条 supported 未逐条真人复核）。
- **独立性更正**：`p3c/labels_independent.json` 经逐条核验为 **B 标签副本**（35/35 相同、partial 集合同为 `{005:01}`、`annotator` 字段相同），不构成独立证据；真正独立的是 `labels_subagent.json`（`annotator="independent-subagent"`、`blind_to_judge=true`），与 B 差 2/35（`004:03`、`005:01` 方向对调、互补）。首轮 §2.4 把 independent 当独立来源的表述以本补记为准。
- **边界（不变）**：`MEASURED_CANDIDATE` **不等于** P8 DONE；P8 仍 **PARTIAL**。citation-level n=921 的 `citation_support` 仍是 SCREENING ONLY（50 条互盲校准 κ=0.3025 < 0.60）；`contradiction_recall` 仍 NOT_ESTIMABLE；n=35、少数类仅 2 条，κ 对单条翻转极敏感，report-level 候选口径不得脱离 SCREENING 约束升为主指标。
- **2026-11-20 补记**：本节记录的 `MEASURED_CANDIDATE` 结论已被 n=83 复测降级（consensus 0.3211、gate `SCREENING_ONLY`、`human_calibration=false`），以 `docs/evaluation/2026-11-20-p8-p3c-expand-retest.md` 为准；本节历史数字不改。

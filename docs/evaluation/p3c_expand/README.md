# P3c 扩样包（report-level，P2 设计建包，0 API）

## 用途

把 report-level 真人标注样本从冻结的 35 条扩到可标注包；本阶段只做**盘点、去重、建包与防泄漏自检**，
不设 API key、不读凭据、不调用 `_call_model`、不联网、不跑任何判官、不提交结果。
证据库 `reports/bench-p8-round4/bench.db` 以 `mode=ro` 只读打开。

## 样本构成

- 原始解析记录：**155** 条；证据命中：**155** 条；
按归一化 claim_text 去重后入选：**83** 条（归一化唯一句 83 个，
重复簇 42 个，跨源共享 evidence_id 59 个）。

| 来源目录 | report_mode | 原始 claim | 证据命中 | 入选（去重后） |
|---|---|---:|---:|---:|
| p8-closeout-p2 | ledger（台账逐字桥接） | 60 | 60 | 44 |
| p8-closeout-p3 | llm（冻结 35 条合成报告） | 35 | 35 | 35 |
| p8-closeout-p3-offline | offline（离线合成） | 60 | 60 | 4 |

### 过采样策略

优先纳入边界与易混条目（启发式标记见 `selection_manifest.json`，**标记不是标签**）：

- 脚注/引用编号条目：22 条；
- 表格/图引用条目：10 条；
- 近逐字条目：58 条；
- 弱化前缀条目：4 条；
- 台账残片/截断转写条目：2 条。

### 复用冻结 35 条的口径

- 复用原文、**不复用标签**：35 条来自冻结 35 条的 claim 仅保留原文与证据，旧人工/判官标签一律不写入；
其 `claim_id` 加 `x2:` 前缀（`x2:report:{task}:{index}`），与旧 packet 的 `report:` id 明确区分、不会撞号。
- 旧 `p3c/labels_user.json`（33 supported / 2 partial）只存在于既有冻结产物中，本包不读取、不复制。

## 口径边界：为什么不混入 citation-level 池

- `docs/evaluation/citation-support-full/`：921 条 **citation-level** claim（台账逐句引用判定）；
- `docs/evaluation/citation-calibration-50/`：50 条 **citation-level** 校准子集。

两者判定单位是台账 claim 句与单条引文；本包判定单位是**报告正文合成句与其所印引文**。句子形态、证据粒度、
判定口径均不同，混合会污染一致率与 κ 估计，因此禁止并入本 report-level 包。

## 盘点复算

```
python scripts/p3c_expand_build.py inventory
```

完整逐条盘点见 `inventory.json`（目录、任务、run_id、claim 数、证据命中、缺失 evidence_id、重复簇、排除目录）。
其余 `reports/*/` 子目录均为 verification / scorecard / audit 备忘，不含可解析的 Finding 行（计数见 `inventory.json` 的 `excluded_dirs`）。

## 评分计划（标注完成后，本阶段不执行）

1. **判官 A V2**：profile `strict-a-v2`；**判官 B**：`baseline` 检索基线。两者对同一批标注条目独立判定。
2. **汇总指标**：原始一致率 agreement、Cohen κ、PABAK、strict/lenient 占比的 Wilson 95% CI、四分类混淆矩阵；
   并按来源分片（ledger / llm / offline，按 task）分别报错与统计分歧 id。
3. **subagent 盲标**：仅作诊断性第二意见，不进入主一致性估计；`labels_independent.json` 是 B 判官标签的副本，
   **不能**当作独立标注证据。
4. 对照子集：`contrast_subset.json` 为跨源错误证据对，只用于检验“见 fluent 句子就判 supported”的失效模式，
   **不计入标注主样本**，其中不写 `expected`/标签字段。

## API 成本预估

实测单位成本（取自冻结 round4 report-level 运行的 raw jsonl）：边际 ≈
331 tokens/claim，固定 ≈1541 tokens/次调用，分组 ≈12 条/次。
单次判官 token ≈ 调用次数 × 固定成本 + 条目数 × 边际成本；A、B 两位判官合计再 ×2。

| 标注 n | 每判官调用次数 | 每判官 tokens | 两位判官合计 tokens |
|---:|---:|---:|---:|
| 60 | 5 | 27,565 | 55,130 |
| 83 | 7 | 38,260 | 76,520 |
| 100 | 9 | 46,969 | 93,938 |

## 缺口说明

- 当前去重后可行最大 n = **83**，已达到下限 60，未超过上限 100。
- 距上限 100 还差 17 条唯一 claim；本地三个报告目录的可解析记录已穷尽
（155 条原始记录全部命中证据，去重后 83 条）。
- 要补足更多唯一 claim，需要**新跑 N 篇报告**生成新的合成/台账句子；这需要 API 调用，属于下一阶段，本阶段不硬凑、不重复计同一句。

## 防泄漏自检

- 扫描规则：`packet.json` 不得出现标签类键名（`label`/`labels`/`labels_user`/`labels_subagent`/`labels_independent`
  /`reason`/`gold`/`expected`/`verdict`/`score`/`judge`/`annotation` 等），不得出现四类标签字面量，不得携带判官 id。
- 自检结果见 `leak_scan.json`：`clean: true`，`forbidden_hits: []`（0 命中）。
- `annotation_sheet.csv` 的 `label` 列全部留空；`notes` 列留空待填。

## 文件清单

| 文件 | 内容 |
|---|---|
| `packet.json` | 主标注包，83 条，字段与冻结 35 条 packet 一致，无标签 |
| `annotation_sheet.csv` | 单行制标注表，`label`/`notes` 留空，excerpt 仅 ≤400 字符预览 |
| `annotation_review.md` | 标签边界、四条易错类型、逐条预览、争议预判、复核步骤 |
| `README.md` | 本说明：构成、口径、评分计划、成本、缺口、防泄漏 |
| `inventory.json` | 可复算盘点表（目录/任务/命中/去重/排除目录） |
| `selection_manifest.json` | 逐条来源与启发式边界标记（非标签） |
| `contrast_subset.json` | 跨源错误证据对，诊断用，不计入主样本 |
| `leak_scan.json` | 防泄漏自检扫描结果 |

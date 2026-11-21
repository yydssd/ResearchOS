> **文档性质**：本文件为 2026-11-19 P3c 原始计划的逐字副本（只读存档）；正文不改写、不删节、不重排。
> **源路径**：`docs/superpowers/plans/2026-11-19-p3c-metric-validity.md`
> **源文件 sha256**：`d6f8fbc0dc0d8a7a4cad8c414be8b29339cbefbce6e43edda96f7589220ebd76`（交付前实算）
> **源文件行数**：317（实算；源文件为 LF 行尾）
> **复制日期**：2026-11-22（Asia/Shanghai）
> **校验**：剥离本说明块与下方 `---BODY---` 分隔行后，正文与源文件**逐字节相等**（脚本复核 equal=true；行尾未做转换，源文件本身为 LF）。
> **后续变更**：阶段状态映射见 `P3C_PLAN_UPDATED.md`；原始目标与设计以本文件为准，历史未被改写。

---BODY---

# P3c 计划：判定有效性与 report-level 覆盖口径（离线）

- **日期**：2026-11-19（Asia/Shanghai）
- **仓库**：`D:\ResearchOS`；HEAD `c3db117`；工作树 **76 项未提交（23 M / 53 ??）**
- **基线**：`pytest` **688 passed / 2 skipped / 1 warning / 220.91s**（2026-11-19 复跑，命令见 §3）
- **状态**：**PLANNED**；范围已经用户确认，待子 agent 实施
- **前置**：`docs/evaluation/2026-11-19-p8-p3b-handoff.md`、`docs/evaluation/2026-11-19-p8-p3b-acceptance.md`
- **用户已拍板**：① 本轮仅离线工具链；② 两条争议均确认 `partial`；③ 30–50 条标注交独立子 agent（只能记 `model-annotated`，不能升级 `MEASURED`）；④ 验收通过后授权 commit
- **分工红线**：编码 agent 只改 `src/`、`scripts/`、`benchmarks/tasks/`；测试 agent 只改 `tests/`；独立标注 agent 只读标注包、只写自己的标签；验证 agent 只读主仓库 + 副本变异；**MainAgent 只做审验、验收、文档与 commit**
- **API/凭据**：本轮 **0 API**；不读取 `.env`、不读取临时 key、不调用 `deepseek-pro`；不得打印/写入任何 key
- **commit**：验收前不 commit；验收通过后由 MainAgent 按清单提交

---

## 0. 一句话目标

在不调用任何 API 的前提下，把 report-level 的“critical fact 覆盖”从 exact-phrase 扩展为**可复核的 paraphrase-robust 口径**（exact 保留作对照），同时建立**独立标注包 + κ 计算器**与**hard-negative 候选包**；不改变 `report_citation_support` 的 `SCREENING_ONLY` 状态，不宣称 P8 DONE。

---

## 1. 范围与不做清单

### 1.1 做（5 项）

| # | 项 | 产出 |
|---|---|---|
| 1 | `loose_match` schema + 15 条 critical fact 规格 + 匹配 helper + 新指标 + 负例测试 | `src/research_os/benchmark/{tasks,metrics}.py`、`src/research_os/reporting/synthesis.py`、`benchmarks/tasks/aioir_00*.json`、`tests/unit/test_report_synthesis.py`、`tests/unit/test_benchmark_tasks.py` |
| 2 | 离线复算脚本：从 P3b packet 复算 exact/loose 覆盖 | `scripts/recompute_report_coverage.py`、`reports/p8-closeout-p3c/coverage.{json,md}` |
| 3 | 独立标注包 + κ 计算器 + 一轮独立子 agent 盲标 | `scripts/build_report_calibration_pack.py`、`scripts/score_annotator_labels.py`、`docs/evaluation/report-support-full/p3c/` |
| 4 | hard-negative 候选包（只构建，不判定） | `scripts/build_report_hard_negatives.py`、`docs/evaluation/report-support-full/p3c/hard_negatives.json` |
| 5 | 用户裁决落档 + 文档同步 + 验收记录 | `docs/evaluation/report-support-full/user_adjudication.{json,md}`、`docs/evaluation/2026-11-19-p8-p3c-acceptance.md`、状态表/architect/human_decision |

### 1.2 不做

- **不调用任何 API**：不重跑 35 条 judge、不重跑 P3 合成、不跑 Baseline。
- **不改 P3 原始产物**：`reports/p8-closeout-p3/` 的 5 份 md、`summary.json`、`scorecard.json` 一律不动；复算写到新目录 `reports/p8-closeout-p3c/`。
- **不改 `render_memo` 字节**；不改 `judge_A.json` / `judge_B.json` / `contrast_*` / `labels_*` / `score.json` / `calibration.json` 的既有内容。
- **不补** `report_unsupported_rate`、USD 实价、`contradiction_recall`、`conclusion→claim` 跳；这些仍是 `NOT_MEASURED` / `NOT_ESTIMABLE`。
- **不把独立子 agent 标成 human**；不因两条争议确认就把 `report_citation_support` 升为 `MEASURED`。
- **不 commit**，直到 MainAgent 验收通过。
- **不批量清理** `.pytest_tmp*`、不删除临时 key 文件（由用户决定）。

---

## 2. 冻结契约

### 2.1 `LooseMatch` schema

`src/research_os/benchmark/tasks.py`：

```python
class LooseMatch(BaseModel):
    """Paraphrase-robust coverage spec for one critical fact.

    `numbers` must all appear as whole numeric tokens; `any_of` requires at
    least one anchor term. This is a coverage proxy, not a support judgment.
    """

    numbers: list[str] = Field(default_factory=list)
    any_of: list[str] = Field(default_factory=list)
```

规则（全部进 validator）：

1. `numbers` 只接受纯数字 token（正则 `^\d+(?:\.\d+)?$`），**不得带 `%` / `dB` / 单位**；单位留在 `must_match`。
2. `numbers` 与 `any_of` 至少一个非空。
3. `CriticalFact.loose_match: LooseMatch | None = None`；缺失时向后兼容，但 P8 五个任务的 15 条 fact **必须全部有**。
4. `loose_match` 的 `numbers` 必须能在该 fact 的 `source_key` 对应语料中逐字找到（数字 token 级），`any_of` 至少一个能在语料中找到；否则任务加载失败。该检查复用 `corpus_issues` 的只读语料读取，不新增网络。
5. 不修改 `must_match` 的既有语义与值。

### 2.2 15 条 fact 的 `loose_match` 值

| task | fact | numbers | any_of |
|---|---|---|---|
| aioir_001 | cf1 | `84`, `80` | `parameters`, `FLOPs` |
| aioir_001 | cf2 | `0.30`, `24.1` | `PSNR`, `parameters` |
| aioir_001 | cf3 | — | `significant improvements`, `test datasets` |
| aioir_002 | cf1 | `0.37` | `DehazeFormer`, `RESIDE-6K` |
| aioir_002 | cf2 | `1.13` | `WeatherDiff`, `Raindrop-A` |
| aioir_002 | cf3 | `0.19`, `0.002`, `0.004` | `PSNR`, `SSIM`, `LPIPS` |
| aioir_003 | cf1 | `1.60` | `MoCE-IR`, `cross-degradation` |
| aioir_003 | cf2 | — | `state-of-the-art`, `quantitative` |
| aioir_003 | cf3 | — | `all-in-one`, `weather` |
| aioir_004 | cf1 | `0.44`, `0.50` | `SIDD`, `DND`, `VDN` |
| aioir_004 | cf2 | `8.94` | `CBDNet`, `SIDD` |
| aioir_004 | cf3 | `3.27` | `KinD`, `LoL` |
| aioir_005 | cf1 | `24.75` | `PSNR` |
| aioir_005 | cf2 | `0.06` | `DRSformer` |
| aioir_005 | cf3 | — | `significant improvements`, `all-in-one` |

> 表中值只是施工起点；若语料校验失败，编码 agent可换等价锚词，但必须在产物里记录替换理由。

### 2.3 匹配算法

`src/research_os/benchmark/metrics.py` 新增：

```python
_NUMBER_TOKEN = re.compile(r"(?<![\d.])\d+(?:\.\d+)?(?![\d.])")

def fact_matches_loose(fact: CriticalFact, text: str) -> tuple[bool, dict[str, Any]]:
    ...
```

规则：

1. 两侧统一走 `normalize_match_text`（NFKC、修复 PDF 换行连字符、折叠空白、小写）。
2. `numbers`：每个 spec 数字必须作为**完整数字 token**出现在 claim 文本中；`124.75` 不得命中 `24.75`，`24.750` 不得命中 `24.75`。
3. `any_of`：至少一个锚词以**子串**出现（归一化后）。
4. 来源：claim 引用的 evidence 所属 `SourceVersion` 必须与 `task.source(fact.source_key)` 经 `source_matches` 匹配。
5. `details` 必须逐 fact 记录：`fact_id`、`covered`、`matched_claim_ids`、`numbers_required`、`numbers_found`、`numbers_missing`、`any_of`、`any_of_found`、`source_matched`、`reason`。

### 2.4 指标命名与状态

| 指标 | 口径 | 状态规则 |
|---|---|---|
| `report_critical_fact_coverage` | **exact**（不变） | 有 facts 且报告有 claims → `MEASURED`；无 facts → `NOT_APPLICABLE`；有 facts 无 claims → `NOT_MEASURED` |
| `report_completeness` | **exact alias**（不变） | 同上 |
| `report_critical_fact_coverage_loose` | **loose**（新增） | 有 facts 且全部有 `loose_match` 且报告有 claims → `MEASURED`；无 facts 或任一 fact 缺 spec → `NOT_APPLICABLE`（note 列出缺 spec 的 fact id）；有 facts/spec 但无 claims → `NOT_MEASURED` |
| `report_citation_support` | 语义支持 | **保持 `NOT_MEASURED`**，本轮不升级 |
| `report_unsupported_rate` | 报告层不支持率 | **保持 `NOT_MEASURED`** |

note 固定句：`paraphrase-robust coverage proxy (all numbers + one anchor term + named source); not a semantic support judgment`.

新增指标必须同时进入：

- `src/research_os/reporting/synthesis.py::synthesis_metrics`（P3 report）
- `src/research_os/benchmark/metrics.py::report_metrics`（P2 抽取式 report）
- `metrics.py` 的 `n == 0` 分支（`NOT_MEASURED` / `NOT_APPLICABLE`）

### 2.5 离线复算脚本

`scripts/recompute_report_coverage.py`：

- 输入：`--packet`（默认 `docs/evaluation/report-support-full/judge_A.json`）、`--tasks`（默认 `benchmarks/tasks`）、`--out`（默认 `reports/p8-closeout-p3c`）。
- **不读 DB、不联网**；packet 已含每条 claim 的 `claim_text`、`evidence_id`、`source_title`、`task_id`。
- 对每个 task：用 `fact_matches_loose` 与 exact 规则逐 fact 判定，输出：
  - `coverage.json`：per task × per fact 的 exact/loose 布尔、匹配 claim id、缺失数字/锚词、来源匹配；
  - `coverage.md`：一页表，含 `exact` / `loose` 两列与合计。
- 预测值（**仅作对照，验收以脚本输出为准**）：001 `0.667/0.667`、002 `0.667/0.667`、003 `0.667/1.0`、004 `1.0/1.0`、005 `0.333/0.667`。若不同，必须解释，不得改数据迁就。

### 2.6 独立标注包与 κ 计算器

**标注包** `scripts/build_report_calibration_pack.py`：

- 从 `docs/evaluation/report-support-full/calibration_subset.json` 的 35 条生成：
  - `docs/evaluation/report-support-full/p3c/annotation_pack.json`（盲标包：只有 `claim_id` / `claim_text` / `evidence_text` / `source_title` / `source_excerpt` / `instructions` / `labels_allowed`）；
  - `annotation_sheet.csv`（同字段 + 空 `label` + 空 `reason`）；
  - `README.md`（标注说明、四类标签定义、禁止查外部知识、禁止看 A/B）。
- 不得包含 A/B/subagent 标签，不得包含 `judge_A_labels.json` 路径。

**κ 计算器** `scripts/score_annotator_labels.py`：

- 输入：`--labels`（JSON 或 CSV，`claim_id` + `label`）、`--packet-dir`（默认 `docs/evaluation/report-support-full`）、`--annotator-kind {human,model}`、`--out`。
- 输出：`annotation_score.{json,md}`：
  - n、标签分布、与 A/B/subagent 的 agreement、Cohen κ、PABAK、Wilson CI；
  - `gate`: `n>=30 and kappa>=0.60 and annotator_kind=="human"` → `MEASURED_CANDIDATE`，否则 `SCREENING_ONLY`；
  - `human_calibration: true/false`；非 human 一律 false。
- 必须处理：单侧类别导致 κ=0 / 不可定义、n<30、标签缺失、id 重复/未知、部分标签。不得抛裸异常。

**本轮独立标注**：

- Organizer 另起一个独立标注子 agent，只给 `annotation_pack.json`；它不得读 `judge_*`、`labels_*`、`score.*`、`calibration.*`。
- 产出 `docs/evaluation/report-support-full/p3c/labels_independent.json`，身份写 `model-annotated, annotator model identity unavailable`。
- 用 `score_annotator_labels.py --annotator-kind model` 计算；结果只作第二个模型标注者的可复现性证据，**不能**升级 `report_citation_support`。

### 2.7 hard-negative 候选包

`scripts/build_report_hard_negatives.py`：

- 输入：`judge_A.json` + round4 `bench.db`（只读 `mode=ro`）。
- 对每条 claim，从**同一 run** 的 evidence 中选与 claim 共享 ≥2 个内容词（长度 ≥4、去停用词、归一化后）且**不是**被引 evidence 的句子；优先同 `source_version_id`，否则跨来源。
- 输出 `hard_negatives.json`：`claim_id`、`claim_text`、`claimed_evidence`、`hard_negative_evidence`、`shared_terms`、`selection_rule`、`expected: "insufficient"`、`needs_adjudication: true`。
- **不声称**这些是已证实的负例；不做判定、不调 API。
- 若某 claim 找不到 ≥2 共享词的候选，写 `no_candidate` 并在统计里单列，不得用弱候选充数。

### 2.8 用户裁决落档

新增 `docs/evaluation/report-support-full/user_adjudication.{json,md}`：

- `actor: user`、`date: 2026-11-19`、`scope: 2 claims`；
- `report:aioir_005:01` → `partial`（报告丢了 “reducing diffusion steps” 限定；24.75 dB 与该设置绑定）；
- `report:aioir_004:03` → `partial`（同段脚注明确说 DeepUPE5 的量化结果 [100] 有误；0.69 dB 不是干净比较）；
- 结论：report-level strict **33/35 = 0.9429**、lenient **1.0**，标注为 `user-adjudicated (2 claims)`；
- **不改** `calibration.json` / `score.json`；新文件只补充真人裁决来源。

---

## 3. 任务顺序（红 → 绿 → 独立验证）

| 阶段 | 谁做 | 产出 | 门禁 |
|---|---|---|---|
| **P0 计划** | MainAgent | 本文件 | 已获用户范围确认 |
| **T1 任务 schema** | 测试 agent（红）→ 编码 agent（绿） | `LooseMatch` + 15 条 JSON + validator 测试 | 15/15 有 spec；非法 spec 被拒；语料锚词可查 |
| **T2 匹配与指标** | 测试 agent（红）→ 编码 agent（绿） | `fact_matches_loose` + `report_critical_fact_coverage_loose` + 负例 | 数字/实体/来源三类负例全红；exact 不变 |
| **T3 复算脚本** | 测试 agent（红）→ 编码 agent（绿）→ 编码 agent 跑 | `recompute_report_coverage.py` + `reports/p8-closeout-p3c/` | 5 任务、35 条 claim 全覆盖；P3 原始产物 sha256 不变 |
| **T4 标注包/κ** | 测试 agent（红）→ 编码 agent（绿） | 两个脚本 + 包 + 合成标签测试 | 35 条、盲标、无 A/B；κ 退化有诊断 |
| **T5 独立标注** | 独立标注子 agent（只读包） | `p3c/labels_independent.json` | 35 条 id 对齐、无重复；不看 A/B |
| **T6 hard-negative** | 测试 agent（红）→ 编码 agent（绿）→ 编码 agent 跑 | builder + `hard_negatives.json` | 每条共享 ≥2 词；不冒充真值 |
| **T7 裁决与文档** | MainAgent | `user_adjudication.*` + 状态表/architect/HD-028 | 不改既有 calibration/score |
| **T8 验收** | 验证 agent（只读）→ MainAgent | `2026-11-19-p8-p3c-acceptance.md` | §4 全过；P8 仍 PARTIAL |

**命令模板**：

```powershell
Set-Location -LiteralPath "D:\ResearchOS"
$env:PYTHONPATH = "D:\ResearchOS\src"
& "D:\Anaconda\envs\reOS\python.exe" -m pytest "D:\ResearchOS\tests" --tb=short --disable-warnings
& "D:\Anaconda\envs\reOS\python.exe" "D:\ResearchOS\scripts\recompute_report_coverage.py" `
  --packet "D:\ResearchOS\docs\evaluation\report-support-full\judge_A.json" `
  --tasks "D:\ResearchOS\benchmarks\tasks" `
  --out "D:\ResearchOS\reports\p8-closeout-p3c"
& "D:\Anaconda\envs\reOS\python.exe" "D:\ResearchOS\scripts\build_report_calibration_pack.py" `
  --subset "D:\ResearchOS\docs\evaluation\report-support-full\calibration_subset.json" `
  --out "D:\ResearchOS\docs\evaluation\report-support-full\p3c"
```

---

## 4. 验收标准

**全局**

1. 全量 `pytest` ≥ **688 passed / 2 skipped / 0 failed / 0 error**；新增用例先在红态记录断言原文。
2. 每项结论只允许 `MEASURED`（带 n/分子/分母）或 `NOT_MEASURED` / `NOT_APPLICABLE`（带原因）；不得用 0 冒充未测。
3. 任何标注来源可查：`human` 只在真人签字/记录时出现；独立子 agent 一律 `model-annotated`。

**逐项**

| 项 | 通过条件 |
|---|---|
| T1 | 15/15 fact 有 `loose_match`；`numbers` 无单位；空 spec 被拒；语料锚词可查 |
| T2 | `24.75` vs `124.75`、`0.30` vs `0.03`、错误实体、错误来源四类负例全部 `False`；同义改写 `a PSNR drop to 24.75 dB` 为 `True`；exact 指标数值不变 |
| T3 | 5 任务/35 claim；`coverage.json` 逐 fact 有 details；`reports/p8-closeout-p3/` 的 5 md + summary + scorecard sha256 不变 |
| T4 | 标注包 35 条、无 A/B 标签；CSV 空 label；κ 计算器对退化分布给出 `SCREENING_ONLY` 而非假 κ；n<30 不升级 |
| T5 | 独立标签 35 条、id 完全对齐、无重复；身份 `model-annotated`；与 A/B 的 agreement/κ 可复算 |
| T6 | 每条 hard negative 共享 ≥2 词、非被引 evidence；`needs_adjudication: true`；无候选单列 |
| T7 | `user_adjudication.*` 两条 partial；strict 33/35、lenient 1.0；既有 `calibration.json` / `score.json` sha256 不变 |
| T8 | 文档与数字一致；`report_citation_support` 仍 `SCREENING_ONLY`；P8 仍 `PARTIAL`；无 `sk-` 泄漏 |

**隔离**

- `research_os.db` sha256 不变；`reports/bench-p8-round4/` 不被写入。
- `git status` 只应出现本计划允许的路径（新增/修改）。
- 不 commit；验收后由 MainAgent 执行。

---

## 5. 风险与边界

1. **loose 指标可能抬高覆盖**：`any_of` 只要求一个锚词，可能被“提到同词但没给结论”的句子命中。缓解：`numbers` 全需命中、来源必须匹配、details 暴露每个 fact 的缺失项；exact 保留作对照；note 明写“不是语义支持”。
2. **标题匹配是弱身份**：local 语料只走 title 分支，P8 五任务标题唯一；换成多版本语料会失效。复算只对 P8 任务生效，不外推。
3. **packet 只含报告印出的一条 evidence**：与 `synthesis_metrics` 的多 evidence 口径可能略有差异；复算以“报告实际印出的引文”为准，并在文档说明。
4. **独立子 agent 不是真人**：κ 只能证明模型标注者之间的可复现性；`MEASURED` 门禁仍未满足。
5. **hard negative 不是真值**：共享词只说明“同主题”，不说明“不足以支撑”；必须 `needs_adjudication: true`，不得直接算 precision/recall。
6. **不动 P3 原件**：任何“为了让数字好看”的回填都禁止；只在新目录追加。
7. **不调 API**：judge 的行为本轮不变；不要用 `0 rejected` 或 `verbatim 0` 冒充质量。

---

## 6. 预计改动文件

**src（3）**

- `src/research_os/benchmark/tasks.py`：`LooseMatch`、`CriticalFact.loose_match`、validator、语料锚词校验
- `src/research_os/benchmark/metrics.py`：`fact_matches_loose`、`report_metrics` 新指标、`n==0` 分支
- `src/research_os/reporting/synthesis.py`：`synthesis_metrics` 新指标

**data（5）**

- `benchmarks/tasks/aioir_001..005.json`：15 条 `loose_match`

**scripts（4 新）**

- `scripts/recompute_report_coverage.py`
- `scripts/build_report_calibration_pack.py`
- `scripts/score_annotator_labels.py`
- `scripts/build_report_hard_negatives.py`

**tests（2–4）**

- `tests/unit/test_report_synthesis.py`（新增 loose 用例）
- `tests/unit/test_benchmark_tasks.py`（新增 schema/语料用例）
- `tests/unit/test_report_coverage_recompute.py`（新）
- `tests/unit/test_annotator_labels.py`（新）

**docs / reports**

- `docs/evaluation/report-support-full/p3c/`（标注包、独立标签、hard negatives）
- `docs/evaluation/report-support-full/user_adjudication.{json,md}`
- `reports/p8-closeout-p3c/coverage.{json,md}`
- `docs/evaluation/2026-11-19-p8-p3c-acceptance.md`
- `docs/evaluation/2026-11-17-p8-closeout-status.md`、`architect.md`、`human_decision.md`（HD-028）

---

## 7. 用户已拍板（记录，不再重复询问）

| # | 决策 | 结果 |
|---|---|---|
| D1 | P3c 范围 | 仅离线工具链；0 API |
| D2 | 两条争议 | 均确认 `partial`；strict 33/35、lenient 1.0 |
| D3 | 30–50 条标注 | 交独立子 agent；记 `model-annotated`，不升级 `MEASURED` |
| D4 | commit | 验收通过后授权；验收前不 commit |

---

## 8. 停止条件

出现以下任一情况，停止实施并回报 MainAgent，不得自行绕过：

- 需要调用 API 或读取 key；
- 需要改 `render_memo` 字节；
- 需要改 P3/P3b 既有产物；
- 全量测试出现失败且无法在 30 分钟内定位；
- `loose_match` 的语料锚词校验失败且无法找到等价锚词；
- 独立标注 agent 被要求看 A/B 标签；
- 任何 commit 请求。

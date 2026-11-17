# P8 Evaluation：基准任务、七项指标与离线计分器（计划）

- **日期**：2026-11-17
- **分支**：`master`，前置 `95e83ca`
- **前置**：`ResearchOS-Implementation-Plan.md` §20（Baseline A/B）与 §21（指标）；`docs/handover/2026-11-17-p7-falsification-handover.md` §9
- **状态**：**REVISED（审验 P0 已处置，待复审）**
- **基线**：`532 passed / 2 skipped / 534 collected`（本轮实跑，2026-11-17）
- **审验**：`docs/superpowers/plans/2026-11-17-p8-evaluation-review.md`（2026-11-17 13:02，打回：5 P0 / 14 P1 / 9 P2）。处置见 §8；P0-03 第一条修法**拒绝采纳**，理由见 §2.3 第 1 项。

---

## 0. 一句话目标

P8 的第一交付不是“再写一份报告”，而是**把「谁更好」变成可复核的数字**：
五个 AIOIR 种子任务、一个离线可跑的计分器、两条确定性对照，以及一张把
`MEASURED / NOT_APPLICABLE / NOT_MEASURED` 逐格写清的 scorecard。

**Baseline A/B 需要 LLM 才能产生“报告”**；本机未配置任何模型凭据
（`RESEARCHOS_LLM_PROVIDER=none`，无 `.env`）。因此本轮：
- 实现 Prompt 构造与录制报告读取的接口与测试；
- 真实 Baseline A/B 执行标记 `NOT_MEASURED (no LLM credential)`，**不伪造数字**；
- 用两条**确定性抽取式对照**（concat / rag）在同一任务上计分，并明确它们不是 Baseline A/B。

---

## 1. 范围

**做**：

0. **架构归属（ADR-032 偏离登记 ADR-039）**：`research_os/benchmark/` 是库内包，
   不是 `scripts/` 下的一次性分析脚本。ADR-039 登记四点：① 消费方只有
   `cli.py` 的 `bench` 子命令与测试，`supervisor.py` / `main.py` / `reporting/`
   **不 import** 本包（与 `scripts/` 的判据一致）；② 本包**不承诺**公开 API、版本
   与稳定性，`__init__.py` 只导出内部符号；③ 在出现第二个消费者（非 CLI 的
   runtime 调用方）之前不开放公共接口，出现即重新评估是否迁 `scripts/`；④ 不走
   `scripts/` 的理由：benchmark 有任务 schema、指标状态机、CLI 子命令、独立 DB 与
   测试，属于**持续能力**而非一次性分析，放 `scripts/` 会迫使 CLI 反向 import
   脚本目录（仓库内无先例）。计划与 ADR-039 必须同时可查。
1. `research_os/benchmark/tasks.py`：任务 JSON 的加载与校验（`BenchmarkTask` /
   `SourceSpec` / `CriticalFact` / `ContradictionProbe`），路径解析与来源身份匹配。
2. `research_os/benchmark/metrics.py`：§21 的七项指标 + `forbidden_claims` 违规计数，
   每格带 `status` 与 `note`。纯函数优先，DB 读取集中在 `score_run`。
3. `research_os/benchmark/runner.py`：`local` 模式**先建 run 再跑**
   `Supervisor.run_vertical_slice`，逐任务提交、逐任务写 memo 与评分；`live` 模式只留
   接口并在无 provider 时显式 `RUN_BLOCKED`。
4. `research_os/benchmark/controls.py`：`concat` 与 `rag` 两条确定性抽取式对照
   （逐句引用、带 source key），用于回答“结构化流水线是否比直接拼接更能覆盖关键事实”。
5. `benchmarks/tasks/aioir_001..005.json`：五个 AIOIR 种子任务；每条 `critical_fact`
   的 `must_match` 必须能在指定语料文件里逐字找到（由校验器强制），并含
   `expected_scope_issues`（§22 任务模板要求）。
6. CLI：`research-os bench --tasks ... --out ... [--mode local] [--task ID] [--controls] [--db URL]`。
7. 测试：任务加载、七项指标、对照、runner、CLI、语料一致性。
8. 文档：本计划、审验、`docs/evaluation/2026-11-17-p8-benchmark.md`、HD-024、architect 阶段表。

**不做（本轮明确不做，写进交付物而不是假装覆盖）**：

- **不新增数据库表/列**：benchmark 结果落文件；跑过的任务是普通 run，读现有 16 类 Row 对象。
- **不执行 Baseline A/B**：需要 LLM 生成报告；只实现 prompt/recorded 接口，状态 `NOT_MEASURED`。
- **不做人工 citation-support 判定**：`citation_locatability` 只证明“引文可定位”，
  不证明“证据支持主张”；后者单列 `citation_support: NOT_MEASURED`。
- **不测 contradiction recall**：无冻结的矛盾标注集；空 probes 落 `NOT_MEASURED`
  （缺标注），不是 `NOT_APPLICABLE`（结构上不该有分母）。
- **不把 P5 夹具当质量基准**：P5 已记档“夹具标注与规则同源，100% 只能当回归锁”；
  本轮五个任务使用真实论文语料，不用 `tests/fixtures/contradiction/`。
- **不跑 live discovery**：本机到 arXiv 的链路与耗时不可控（P2 已知限制 26），
  `live` 只留入口与状态。
- **不引入 LLM judge**、不做多 seed 平均、不做统计显著性。
- **不报 input/output tokens**：`ResearchBudget` 无 token 字段，provider 只回填
  `last_cost_usd`；本轮 cost 只报 calls / documents / wall / memo chars。

---

## 2. 设计

### 2.1 任务格式（`benchmarks/tasks/*.json`）

```json
{
  "id": "aioir_001",
  "question": "...",
  "domain": "image restoration",
  "notes": "seed task; corpus is local and hash-pinned",
  "sources": [
    {"key": "anyir", "title": "Any Image Restoration ...", "path": "data/html/v1h-127e....html",
     "sha256": "...", "arxiv_id": "2504.14249", "source_type": "html"}
  ],
  "required_source_keys": ["anyir", "sasformer", "transweather"],
  "critical_facts": [
    {"id": "cf1", "statement": "...", "source_key": "anyir",
     "must_match": ["reducing model parameters by 84%", "FLOPs by 80%"]}
  ],
  "forbidden_claims": ["No paper has ever studied this."],
  "expected_scope_issues": ["different backbones", "different parameter budgets"],
  "expected_contradictions": []
}
```

**校验规则（加载即失败，不静默跳过）**：

- `id` 唯一、`question` 非空、`required_source_keys ⊆ sources.keys`。
- `source.path` 必须是仓库内相对路径或绝对路径，且存在；`sha256` 可选，
  有则必须匹配（语料被换掉时立刻红）。
- **`sha256` 钉一手产物**：PDF 钉原 PDF；HTML 钉缓存 `.html`，不钉由解析器派生的
  `.txt`——重预览或改解析器会让派生件变、一手件不变，钉错对象会制造假红。
- 每条 `critical_fact` 至少一个 `must_match`，且 `source_key` 在 sources 里。
- `expected_scope_issues` 非空（§22 要求任务显式声明“哪些差异不算失败”）。
- `expected_contradictions` 的探针只允许引用已有 `source_key`（本轮五个任务为空）。

**为什么用 JSON 而不是 YAML**：仓库无 PyYAML 依赖（`pyproject.toml` 未声明），
为一个离线文件引入新依赖不值得；JSON 用标准库 `json` 即可，且 `Test-Json` 之外
还有 Python 严格解析。

### 2.2 五个种子任务

语料是本机 `data/` 下已在 P2/P7 实跑过的六篇 AIOIR 论文（`data/` 被 `.gitignore`
覆盖，任务文件用 `sha256` 钉住一手 PDF/HTML，缺失时 `CORPUS_MISSING` 而不是静默算 0）。
五个任务共用这 6 篇（每任务 3 篇，有交叉），不是 15 篇不同论文。

| id | 问题 | 语料（3 篇） | facts |
|---|---|---|---|
| `aioir_001` | 统一模型能否在保持 PSNR 的同时减少参数/FLOPs？ | AnyIR · SASFormer · TransWeather | 3 |
| `aioir_002` | 退化感知提示是否改善恶劣天气复原？ | WeatherPrompt · TransWeather · UniUIR | 3 |
| `aioir_003` | all-in-one 模型是否泛化到未见/混合退化？ | SASFormer · UniUIR · WeatherPrompt | 3 |
| `aioir_004` | 多尺度特征聚合对真实图像复原是否有效？ | LeRF · AnyIR · TransWeather | 3 |
| `aioir_005` | 域特定退化（水下/天气）如何被统一模型处理？ | UniUIR · WeatherPrompt · TransWeather | 3 |

每条 fact 的 `must_match` 都是**语料里逐字出现的短语**（大小写不敏感），
由 `tests/unit/test_benchmark_tasks.py` 的语料一致性用例强制；选词偏向
“方法 + 数据集 + 数值”三要素齐全的句子，避免把 `degradation` 这类主题词当事实。

### 2.3 七项指标（定义、分母、状态）

每项输出一个 `MetricValue`：

```text
value: float | None
numerator / denominator: int | None
status: MEASURED | NOT_APPLICABLE | NOT_MEASURED | CORPUS_MISSING | RUN_FAILED
note: 一句话说明“这个数证明了什么、没证明什么”
```

1. **`unsupported_claim_rate`（primary）**
   - 定义照 §21：`unsupported major claims / all major claims`。
   - `major` 沿用 P7 的**数值门槛**（`supervisor.py:141-142`）：文本含 `dB`/`%`
     且不含 `Rows =`/行首 `Method` 的表格残片。若 major 为 0，退回全部 claim，
     `note` 写明退回。
   - **为什么不加 `status == SUPPORTED` 与 `identity_key` 非空**（审验 P0-03 的第一条
     修法，**拒绝采纳**）：P7 的四元合取是“反证选样门槛”，只把**已支持**且可配对的
     定量 claim 送进反证流程；本指标要数的是“所有 major 里的未支持比例”。若 major
     也要求 `SUPPORTED`，分子 `unsupported major` 在集合上恒为空，指标结构性恒 0，
     比现在更不可判别。`identity_key` 非空同理会把“未支持因而没生成身份键”的 claim
     全部排除，正好丢掉要抓的错。故 major **保持 status-agnostic**。
   - **判别力来源**：真实库 20 条 `UNSUPPORTED` 全是定性散文，过数值门槛 0 条；
     `run_4b2bd0da29b4` 48 条全 `SUPPORTED`，验收里的 `0/5` 是**该 run 的恒等式**，
     不当成“能抓错”的证据。判别力由合成红用例提供：
     `test_unsupported_claim_rate_uses_major_denominator`（两条 major，其中一条含
     `0.50 dB` 且 `UNSUPPORTED` → `1/2`）。
   - `status=MEASURED`；分母 0 且全库 0 claim → `NOT_APPLICABLE`。

2. **`citation_locatability`（对应 §21 citation correctness 的**机械部分**）**
   - 名字不再用 `citation_integrity`：§21 的 `citation correctness` 问的是
     `Does the cited evidence actually support the claim?`，那是语义判定；本项只做
     “这句话确实在原文这个字符位置”。
   - 对每条 `SUPPORTS` 关系：证据有 `chunk_id`、chunk 存在、chunk 属于同一
     `source_version`、`char_start/char_end` 在界内、`chunk.text[start:end] == evidence.text`、
     来源 `verified`。全通过才计 1。
   - **偏移必须是 CHARACTER offset**：按 UTF-8 字节切片会在 371 条里假红 232 条；
     已补非 ASCII 夹具。
   - `value = passed / citations`；`status=MEASURED`。
   - **独立 `citation_support: NOT_MEASURED` 格**：scorecard 里必须看得见这个缺口，
     不能把 100% locatability 读成 100% support。
   - 实测依据：`run_4b2bd0da29b4` 有 **50 条 SUPPORTS 关系**；全部 371 条 evidence
     逐字命中偏移（本轮只读核查）。所以这项在现有抽取器上恒 100%，它是回归锁，
     不是质量差异来源。

3. **`citation_completeness`（§21）**
   - 对每条 `critical_fact`：存在一条 `SUPPORTED` claim，其文本包含全部
     `must_match`，且至少一条 supporting evidence 的 `source_version` 匹配
     `source_key`（doi > arxiv > `normalize_title|year`，同 `supervisor._source_identity`
     的 SourceVersion 侧规则；`resolver._version_key` 接受的是 SourceCandidate，
     不能直接套到 SourceVersion）。
   - `value = covered / facts`；`status=MEASURED`；无 facts → `NOT_APPLICABLE`。

4. **`source_coverage`（§21）**
   - `required_source_keys` 中被 run 的 `source_versions` 命中的比例。
   - **`local` 模式 = `NOT_APPLICABLE`**：语料是喂进去的，100% 是构造而非能力；
   - `live` 模式才 `MEASURED`。这一条是本轮最重要的防自欺：绝不把“我给了它三篇”
     报成“它找回了三篇”。

5. **`contradiction_recall`（§21）**
   - 每个 `ContradictionProbe`：在 run 的 claims 中按指纹（subject/task/dataset/
     metric/direction 的**指定字段**）找到一对，且存在 `relationship` 匹配的
     `ContradictionAssessment`。
   - `value = detected / probes`；**空 probes → `NOT_MEASURED`**，不是
     `NOT_APPLICABLE`：结构上可以有分母，缺的是冻结的矛盾标注集。五个种子任务均为空；
     P5 已实测真实语料真矛盾 0，本轮不构造“已知矛盾”来刷分。该格进“不做”清单。
6. **`traceability`（§21）**
   - `SUPPORTED` claim 中，至少有一条 `SUPPORTS` 证据通过第 2 项的完整链检查的比例。
   - `value = traced / supported`；`status=MEASURED`。
   - **已知缺口（P2）**：§21 的 traceability 还要求“结论 → claim”这一跳；本轮只测
     claim → evidence，memo 的结论句没有 claim id，跳数少一层，报告里明写。

7. **`cost`（§21）**
   - 读 `run.budget`（JSON，`tables.py:191`，无需迁移）：`search_calls` /
     `llm_calls` / `sources_deep_read` / `cost_usd`。
   - 加：`documents_read`（`local_path` **且 `Path.exists()`** 的 source version 数；
     `local` 模式下这是喂进去的语料，不是 discovery 结果）、
     `wall_clock_seconds`（首末事件时间差）、`memo_chars`。
   - **tokens 本轮 `NOT_MEASURED`**：`ResearchBudget` 没有 token 字段，
   `OpenAICompatibleProvider` 只回填 `last_cost_usd`；要报 token 必须先加字段，
   属下一轮。（`ResearchBudget` 在 JSON 列里，加字段确实不需要迁移，但本轮不做。）

8. **`forbidden_claims`（附加质量门）**
   - 任一 claim 文本包含 `forbidden_claims` 中的短语 → 记一次违规。
   - `value = violations / claims`（期望 0）；`status=MEASURED`；**0 claim 时
   `NOT_APPLICABLE`**（分母不存在，不是“零违规”）。

9. **`method_acquisition`（§21，2026-11-15 追加）**
   - §21 要求按域报告 L1–L4 的 `A（present cells / papers）`、`C（covered cells / present cells）`
     与 `gaps`，且**分域、不合并**。
   - 本轮的五个任务只有 image_restoration 一个域，且**没有 L1–L4 的逐篇标注语料**；
     `scripts/method_acquisition_audit.py` 的 40 篇标注是 holdout，不是这 6 篇种子论文。
   - 因此本任务该格为 **`NOT_MEASURED (no labelled L1-L4 corpus for the seed tasks)`**，
     并在报告里引用现有 40 篇审计的 A/C/gaps 作为“域级现状”，不把它冒充成种子任务分数。
   - 下一轮若要测，必须先冻结 6 篇的 L1–L4 标注（present/absent/ambiguous + quote/location），
     否则分母是编出来的。

**状态语义（必须逐格写）**：

| status | 含义 | 典型 |
|---|---|---|
| `MEASURED` | 有分母、有实际计数 | 事实覆盖 2/3 |
| `NOT_APPLICABLE` | 结构上不该有分母 | local 模式的 source coverage |
| `NOT_MEASURED` | 需要凭据/标注/判官，本轮没做 | Baseline A/B；citation support；contradiction recall |
| `CORPUS_MISSING` | 语料文件缺失或 sha256 不符 | 任务不可跑 |
| `RUN_FAILED` | run 没到 COMPLETED | 计分器拒绝出数 |

**任务级状态不写进指标格**：`CORPUS_MISSING` / `RUN_FAILED` 只出现在
`TaskRunResult.status` 与 scorecard 顶层；指标格只允许
`MEASURED / NOT_APPLICABLE / NOT_MEASURED`，且 `value is None` 只能配后两者。

### 2.4 运行模式与对照

- **`local`**（本轮验收）：任务直接给 `sources`。**先建 run 再跑**：
  `run_id = supervisor.create_run(question_text=task.question, domain=task.domain).id`，
  再 `run_vertical_slice(run_id, [(abs_path, title, source_type), …], reports_dir=…)`。
  `run_vertical_slice` 的参数是**已存在**的 `run_id`；跳过 `create_run` 会直接
  `KeyError`（`supervisor.py:472-474`）。之后跑完整
  `证据→定量→方法→主张→矛盾→memo`。**不跑 discovery**，因此 source coverage = n/a。
- **`live`**（本轮不跑）：`run_source_discovery` → `run_deep_read` → score；
  无 provider 时返回 `RUN_BLOCKED`，不建 run。
- **来源身份**：`citation_completeness` 用 `supervisor._source_identity` 的
  SourceVersion 侧规则（`doi > arxiv > normalize_title|year`）。`local` 模式的
  `SourceVersion` 只填 `title/local_path/verified/source_type`，不填 `doi/arxiv/year`，
  所以实际只走 **title 分支**；这一点写进 note，避免被读成“doi 也匹配过”。
- **`controls`**：两条确定性对照，与 run 用同一份语料、同一套 metrics：
  - `concat`：按来源顺序把每篇的题名 + 摘要/前 600 字逐段拼接，每段带
    `[source_key]`；句子按句界切，每条“claim”就是原文一句（不做合并）。
  - `rag`：按问题词元与 chunk 的重合度取 top-k（默认 8）chunk，逐句输出，带
    `[source_key §chunk_index]`。
  - 两者都**明确不是 Baseline A/B**：没有 LLM 改写、没有幻觉，因此
    `unsupported_claim_rate` 恒 0、`citation_locatability` 恒 100%——这正是要展示的
    “抽取式对照的上限与代价”（报告体积/冗余）。scorecard 的 `variant` 字段区分
    `researchos` / `control_concat` / `control_rag` / `baseline_a` / `baseline_b`。
  - **scorecard 顶部固定声明**：“三向对比未成立——Baseline A/B 未执行；本表只有
    ResearchOS 与两条抽取式对照”。

### 2.5 Baseline A/B 的接口（不执行）

`benchmark/baselines.py`：

```python
def baseline_a_prompt(task, sources) -> list[dict]   # system + 全部材料拼接 + 严格 JSON 输出要求
def baseline_b_prompt(task, sources, retrieved) -> list[dict]  # RAG top-k 片段
def read_recorded_report(path) -> BaselineReport      # {"claims": [{"text","source_key","quote"}]}
```

- Prompt 是纯函数，可被审阅与单测；
- `read_recorded_report` 让“外部模型生成一次、仓库内永久可复算”成为可能，
  与 L3 录制回放同一思路；
- 没有录制文件时，runner 返回 `NOT_MEASURED (no recorded baseline report)`，
  **不调用任何模型、不生成数字**。

### 2.6 CLI 与产物

```powershell
research-os bench --tasks benchmarks/tasks --out reports/bench-p8 --mode local [--task ID] [--controls] [--db URL]
```

- 默认使用独立数据库 `reports/bench/bench.db`（`reports/` 已被 `.gitignore`），
  避免 benchmark 的 5 个 run 污染 `research_os.db`；**`--db` 是本轮新参数**，
  可显式传 `sqlite:///...` 或 `sqlite:///:memory:`，测试用后者断言不写真实库；
- 每任务写 `reports/bench-p8/<task_id>/<run_id>.md`（runner 给每个任务传
  `reports_dir=out/<task_id>`；`supervisor` 本身只写扁平 `<reports_dir>/<run_id>.md`，
  层级由 runner 负责）；
- 汇总写 `scorecard.json` 与 `scorecard.md`；
- stdout 稳定子串：`scorecard:`、`task: <id>`、`status: <status>`（沿用仓库
  “子串断言 + repo 计数”的 CLI 用例惯例）。

### 2.7 数据面

**零新表、零新列、零迁移。** benchmark 的 run 复用 `runs/questions/claims/...`
16 类 Row 对象；结果落文件。`create_all` 不涉及。

---

## 3. 任务分解

| # | 任务 | 文件 | 测试 |
|---|---|---|---|
| 1 | 任务模型与加载/校验 | `benchmark/tasks.py` | `test_benchmark_tasks.py` |
| 2 | 七项指标 + 状态机 | `benchmark/metrics.py` | `test_benchmark_metrics.py` |
| 3 | local runner + scorecard | `benchmark/runner.py` | `test_benchmark_run.py`（集成） |
| 4 | 确定性对照 | `benchmark/controls.py` | `test_benchmark_run.py` |
| 5 | Baseline A/B prompt 与录制读取 | `benchmark/baselines.py` | `test_benchmark_run.py` |
| 6 | CLI `bench` | `cli.py` | `test_benchmark_run.py` |
| 7 | 五个任务 + 语料 sha256 | `benchmarks/tasks/*.json` | `test_benchmark_corpus.py` |
| 8 | 文档 | 本文件、evaluation 报告、architect、HD-024 | — |

`method_acquisition` 不进本轮代码，只在 scorecard 里以 `NOT_MEASURED` 出现；
理由与下一轮前提见 §2.3 第 9 条。

---

## 4. 验收

1. 全量套件零失败；新增用例 **≥ 35 条**（§6 清单 24 条 + 语料/CLI/对照分支）。
2. 五个任务在 `local` 模式全部 `COMPLETED`，`scorecard.md` 每格有 status；
   指标格只允许 `MEASURED / NOT_APPLICABLE / NOT_MEASURED`，且 `value is None`
   只配后两者。`CORPUS_MISSING` / `RUN_FAILED` 只出现在任务级状态，不塞进指标格。
3. 语料一致性：每条 `must_match` 在 `source_key` 指向的文件里逐字存在（共用
   `normalize_match_text`：空白折叠、连字符还原、大小写不敏感）；`sha256` 不匹配立即红。
4. **三条变异探针各绑唯一红用例**（2026-11-17 13:22 在仓库副本上实跑，**3/3 killed**，
   每条只红对应用例）：
   - 删“来源 verified”检查 → `test_citation_locatability_requires_verified_source` 红；
   - 把 local 模式的 source coverage 报成 100% `MEASURED` →
     `test_source_coverage_na_in_local_mode` 红；
   - 让 `critical_fact` 在 claim 缺失时也算覆盖 → `test_critical_fact_missing` 红。
5. Baseline A/B：`status=NOT_MEASURED`，scorecard 里没有任何基线数值；
   `baseline_a_prompt` 有单测锁住“材料全部进 prompt”和“严格 JSON 契约”；
   `baseline_b_prompt`、录制报告评分、`task_id` 不符三条分支各有测试。
6. `run_4b2bd0da29b4` 作为**冒烟样本**（不是 benchmark 任务）：计分器能在不新增
   数据的情况下算出 `citation_locatability 50/50`（50 条 SUPPORTS；371 条 evidence
   全部逐字可定位）、`unsupported major 0/5`。**`0/5` 是恒等式**（该 run 48 条 claim
   全 SUPPORTED），只证明评分函数能跑真实库，不证明能抓错；判别力看合成红用例
   `test_unsupported_claim_rate_uses_major_denominator`。
7. `architect.md` 阶段表 P8 行改为「离线计分器 DONE，Baseline A/B 待凭据」；
   `human_decision.md` 新增 **HD-024**；`README` 的 CLI 段加 `bench`。

**此处不写“P8 DONE”**：§20 的 Baseline A/B 与 §21 的 citation-correctness
人工判定仍未执行，阶段状态只能是 **PARTIAL**。

---

## 5. 风险与回退

| 风险 | 处理 |
|---|---|
| 关键事实过拟合语料 | `sha256` 钉住；每条 fact 由语料一致性用例强制；任务标 `seed`，不宣称泛化 |
| 把 local 模式的 source coverage 100% 当能力 | 状态强制 `NOT_APPLICABLE`；变异探针锁死 |
| 30 MB PDF 解析慢 | 每任务 3 篇；`--task` 可单跑；超时只影响该任务，`RUN_FAILED` 不污染其他格 |
| Baseline 无凭据被当成“0 分” | 状态 `NOT_MEASURED`，scorecard 不出现数值；报告单列“未测” |
| 抽取式对照被误读为 Baseline | `variant` 字段 + 报告标题写 `control`，不用 `baseline` 命名 |
| benchmark run 污染真实库 | CLI 默认独立 `reports/bench/bench.db`；`--db` 可显式覆盖；测试用 `:memory:` 断言不写真实库 |
| 回退 | 删 `benchmark/` 包、`benchmarks/`、CLI 子命令；无 schema 变更，零迁移 |

---

## 6. 测试清单（≥35）

| # | 用例 | 锁住什么 |
|---|---|---|
| 1 | `test_load_task_rejects_missing_source_key` | 加载校验 |
| 2 | `test_load_task_rejects_unknown_required_key` | 同上 |
| 3 | `test_corpus_sha256_mismatch` | 语料被换掉 |
| 4 | `test_critical_facts_exist_in_corpus` | 五个任务逐字可找 |
| 5 | `test_major_claim_gate_matches_p7` | 与 P7 的 `dB/%` + 表格门槛一致 |
| 6 | `test_unsupported_claim_rate_counts_all_when_no_major` | 退分母 |
| 7 | `test_unsupported_claim_rate_uses_major_denominator` | **合成红方向 1/2**（判别力唯一来源） |
| 8 | `test_citation_locatability_requires_verified_source` | 变异 1 |
| 9 | `test_citation_locatability_catches_offset_mismatch` | 偏移逐字 |
| 10 | `test_citation_locatability_uses_character_offsets` | 非 ASCII 字符偏移 |
| 11 | `test_citation_support_is_a_separate_unmeasured_cell` | 语义支持未被冒充 |
| 12 | `test_critical_fact_missing` | 变异 3 |
| 13 | `test_critical_fact_requires_matching_source` | 证据来源错配 |
| 14 | `test_source_coverage_na_in_local_mode` | 变异 2 |
| 15 | `test_source_coverage_measured_in_live_mode` | live 才计分 |
| 16 | `test_contradiction_recall_with_probe` | 指纹配对 + 关系 |
| 17 | `test_contradiction_recall_without_probes_is_not_measured` | 空 probes 不冒充 NA |
| 18 | `test_traceability_only_counts_supported` | 分母 |
| 19 | `test_forbidden_claim_rate` | 违规计数 |
| 20 | `test_method_acquisition_is_not_measured` | §21 第 9 项不被静默漏掉 |
| 21 | `test_control_concat_quotes_every_claim` | 对照逐句引用 |
| 22 | `test_baseline_a_prompt_includes_all_sources` | Baseline A 接口 |
| 23 | `test_baseline_b_prompt_includes_retrieved_passages` | Baseline B 接口 |
| 24 | `test_run_baseline_without_record_is_not_measured` | 无凭据/无录制 |
| 25 | `test_recorded_baseline_scores_quotes` | 录制报告评分 |
| 26 | `test_recorded_baseline_rejects_task_id_mismatch` | 录制错任务 |
| 27 | `test_bench_cli_reports_scorecard` | CLI 子串 + 文件 |
| 28 | `test_run_local_task_marks_corpus_missing` | 缺语料状态 |
| 29 | `test_write_scorecards_creates_json_and_markdown` | 产物 |
| 30 | `test_every_task_has_three_facts_and_scope_issues` | §22 scope issues |

其余为任务加载、对照与 CLI 分支用例；总数以实跑 collected 为准。

---

## 7. 预算

- 离线验收：0 网络、0 LLM 调用。
- 五个任务 × 3 篇本地文档；按 P3 实测的解析量估计 < 3 分钟。
- 真实库冒烟：只读 + 新建 0 个 run。

---

## 8. 审验处置（2026-11-17 13:02 报告）

| 项 | 处置 | 落点 |
|---|---|---|
| P0-01 benchmark 包 vs ADR-032 | **接受（方案 b）** | ADR-039 补四点；§1 第 0 条；不迁 `scripts/` |
| P0-02 缺 `create_run` | **接受** | 代码已调 `create_run`；§1 第 3 条、§2.4 写明前置 |
| P0-03 major 加 `SUPPORTED`/`identity_key` | **部分拒绝**：诊断（0/5 恒等）接受，修法（加 `SUPPORTED`）拒绝 | §2.3 第 1 项写明分子会结构性恒 0；保留 status-agnostic 门槛；合成红用例入 §6 第 7 条 |
| P0-04 指标名/语义 | **接受** | `metrics.py` 改名 `citation_locatability`；新增 `citation_support: NOT_MEASURED`；字符偏移 + 非 ASCII 用例；§2.3 第 2 项 |
| P0-05 空 probes 状态 | **接受** | `metrics.py` 改 `NOT_MEASURED`；§1 不做清单、§2.3 第 5 项、§6 第 17 条 |
| P1-01 scorecard 顶部声明 | **接受** | runner 写盘时加“三向对比未成立”固定行；§2.4 |
| P1-02 `--db` 新参数 | **接受** | §2.6 注明；测试用 `sqlite:///:memory:` |
| P1-03 local 来源身份只走 title | **接受** | §2.4 写明；不把 title-only 读成 doi 匹配 |
| P1-04 五维指纹从 identity_key 解析 | **接受** | 代码已按段序 0/1/2/3/4 解析；计划 §2.3 第 5 项 |
| P1-06 钉一手产物 | **接受** | 任务 JSON 的 AnyIR/WeatherPrompt 改钉 `.html`；§2.1 写明 |
| P1-08 documents_read 存在性 | **接受** | 代码加 `Path.exists()`；§2.3 第 7 项 |
| P1-09 任务级状态不塞指标格 | **接受** | §2.3 状态语义段；§4 第 2 条 |
| P1-10 不存在的 `UNKNOWN` 枚举 | **接受** | §4 第 2 条改为三态 + `value is None` 约束 |
| P1-13 forbidden 零用例 | **接受** | §2.3 第 8 项；`test_forbidden_claim_rate` |
| P1-14 Baseline 三分支 | **接受** | §6 第 23–26 条 |
| P2 traceability 少一跳 | **接受为已知缺口** | §2.3 第 6 项 |
| P2 `≥14` 低于清单 | **接受** | §4 第 1 条改 ≥35；§6 扩到 30 条 |

**未采纳且必须留痕的一条**：审验 P0-03 要求 major 加 `status == SUPPORTED` 与
`identity_key` 非空。该修法会让“未支持 major”的分子在定义上恒为空，指标彻底失去
判别力；P7 的四元合取是反证**选样**门槛，不是本指标的**分母**定义。拒绝理由已写进
§2.3 第 1 项，下一轮复审不得重新按该修法改。

---

## 9. 未完成项与下一轮

1. **三条变异探针已实跑（2026-11-17 13:22）**：在 `.pytest_tmp_p8mut` 的仓库副本上
   分别施加“删 verified 检查 / local coverage 恒 100% / 缺 fact 仍算覆盖”，三次均
   exit 1，且只红对应用例（`3/3 killed`）。主仓库 `src/` 未被改动，副本已删。
2. **Baseline A/B 真实执行**：缺 LLM 凭据；只有 prompt 与录制读取。scorecard 无基线数值。
3. **citation support 人工判定**：`citation_support` 仍 `NOT_MEASURED`。
4. **method acquisition L1–L4**：缺 6 篇 × 4 层冻结标注。
5. **contradiction recall**：缺冻结矛盾标注集。
6. **traceability 结论→claim 一跳**：memo 结论句无 claim id，未测。
7. **token 成本**：`ResearchBudget` 无 token 字段，未测。
8. **`data/` 不在 fresh clone**：复现需先准备 6 个一手文件；否则 `CORPUS_MISSING`。

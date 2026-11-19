# P8 Baseline A/B 实测（完整 prompt + 两轮 DeepSeek）

- **日期**：2026-11-17
- **解释器**：`D:\Anaconda\envs\reOS\python.exe`（3.12.15 / pytest 9.1.1）
- **HEAD**：`c3db117`；round2/round3/round5 改动未 commit
- **模型**：DeepSeek `deepseek-v4-pro`，base URL `https://api.deepseek.com`
- **凭据**：仅通过当前进程环境变量传入，**未写入 `.env`、脚本或仓库**；测完应轮换
- **运行器**：`D:\ResearchOS\scripts\run_baseline_api.py`（`src/research_os/benchmark/baseline_runner.py`）
- **产物**：`D:\ResearchOS\reports\p8-baseline-full\run1`、`run2`、`scorecards.json`（20 条，2 轮 × 5 任务 × A/B）
- **旧产物**：`reports/p8-baseline`、`p8-baseline-run1` 是旧 prompt 的 external proxy，**已作废，不再作为 Baseline 分数**

> **状态（round5 final）**：真实两轮已用完整 prompt 跑完。A 为全语料（5/5 `corpus_share=1.00`，无截断）；B 为 chunk 级检索（12 块 / 9,600 字符 / 任务，3/3 来源覆盖）。结果见 **§8**。
> 旧 proxy 数字（A `6/25`、`5/26`；B `0/25`、`0/25`；completeness 均 `1/15`）是旧 prompt 下的历史，**不得再引用为 Baseline 分数**。
> 仍不能宣布三向对比：Baseline scorecard 的 `citation_support` 为 `NOT_MEASURED`，且 Baseline 与 ResearchOS 的 claim 分母不同。
> **citation 口径更新（2026-11-18）**：ResearchOS 侧的 `citation_support` 已另用 `deepseek-flash` 全量实测（n=921，strict 92.18%，lenient 94.25%，κ 0.7119；见 `docs/evaluation/citation-support-full/citation_support_full.md`），但这不能回填 Baseline scorecard 的 `NOT_MEASURED` 格，也不构成跨模型三向对比。
> **模型口径变更（2026-11-18）**：§8 的 20 条为 `deepseek-v4-pro` 历史结果，原标签保留不改；后续所有真实调用统一 `deepseek-flash`；跨模型不可直接比较（详见 §8.5）。

## 0. 审验结论

| 维度 | 判定 | 依据 |
|---|---|---|
| runner 语法与调用链 | **通过** | `py_compile` 通过；20 条报告全部 `MEASURED`；使用 `build_baseline_a/b_prompt` + `BaselineReport` + `score_recorded_baseline` |
| 旧 prompt（§1–§4） | **不通过，作废** | A 只读 1.67%–2.02% 语料；B 只看 8 条抽取句 |
| 修复后完整 Baseline A/B | **通过（实现 + 两轮实测）** | A 全语料 5/5 `corpus_share=1.00`；B chunk 级 12 块 / 9,600 字符 / 任务；两轮 20/20 `MEASURED`，见 §8 |
| 三向对比 | **未成立** | `citation_support` 仍 `NOT_MEASURED`；Baseline 与 ResearchOS claim 分母不同 |
| 凭据卫生 | **通过** | key 未写入 `docs/`、`reports/`；扫描无字面命中 |
| 回归 | **通过** | 全量 pytest 退出码 0；623 passed / 2 skipped |

## 1. 旧 proxy 结论（历史，不得作为基线分数）

旧 Baseline A/B proxy 首次产生了可复核数字，但只能算 **external recorded proxy**：

| 运行 | variant | claims | unsupported | locatability | completeness | traceability |
|---|---|---|---|---|---|---|
| run1 | `baseline_a` | 25 | 6/25 = 24.0% | 19/25 = 76.0% | 1/15 = 6.7% | 19/25 = 76.0% |
| run1 | `baseline_b` | 25 | 0/25 = 0.0% | 25/25 = 100% | 1/15 = 6.7% | 25/25 = 100% |
| run2 | `baseline_a` | 26 | 5/26 = 19.2% | 21/26 = 80.8% | 1/15 = 6.7% | 21/26 = 80.8% |
| run2 | `baseline_b` | 25 | 0/25 = 0.0% | 25/25 = 100% | 1/15 = 6.7% | 25/25 = 100% |

- 旧 Baseline B 的 `unsupported=0` 与 `locatability=100%` 在两次运行中一致；旧 Baseline A 在两次运行间**不稳定**（claims 25→26、unsupported 6/25→5/26、locatability 19/25→21/26）。
- 旧两者都只覆盖 **1/15** 条 critical fact；旧 Baseline B 覆盖的是 `aioir_001/cf1`，旧 Baseline A 覆盖的是 `aioir_003/cf3`。
- 这些数字来自旧 prompt：A 只读 1.67%–2.02% 全语料，B 只读 8 条抽取句。**round5 修复后不再使用。**

## 2. 方法与入口

- 任务：`benchmarks/tasks/aioir_001..005.json`，5 个任务、6 篇本地 AIOIR 论文。
- Prompt：`research_os.benchmark.baselines.build_baseline_a_prompt` / `build_baseline_b_prompt`。
- 调用：OpenAI 兼容 `POST {base}/chat/completions`，`temperature=0`，`response_format={"type":"json_object"}`；400/422 时去掉 `response_format` 重试。
- 录制：外层校验 `BaselineReport`（`claims >= 2`），每条 claim 必须带 `text`、`source_key`、`quote`；不合格的响应只打印错误、不写分。
- 评分：`score_recorded_baseline(task, report, root=REPO)`，`mode=recorded`。
- API smoke：`scripts/record_method_descriptions.py --limit 1`，对一篇 holdout HTML 走项目自身 `OpenAICompatibleProvider`，输出 `recorded 1 of 1`；产物在 `reports/api-smoke`。

### 2.1 prompt 实际读到的语料（审验关键）

| task | 全语料字符 | Baseline A digest 字符 | A 占全语料 | concat 控制字符 | Baseline B 8 条字符 | B 占 concat |
|---|---:|---:|---:|---:|---:|---:|
| `aioir_001` | 213,040 | 3,600 | 1.69% | 181,557 | 1,658 | 0.91% |
| `aioir_002` | 180,464 | 3,600 | 1.99% | 149,308 | 1,441 | 0.97% |
| `aioir_003` | 216,011 | 3,600 | 1.67% | 180,884 | 1,520 | 0.84% |
| `aioir_004` | 178,195 | 3,600 | 2.02% | 152,000 | 2,265 | 1.49% |
| `aioir_005` | 180,464 | 3,600 | 1.99% | 149,308 | 1,732 | 1.16% |

- Baseline A 的 `_digest` 默认 `max_chars=1200`/来源，3 个来源共 3,600 字符；**不是全文 concat**。
- Baseline B 的 `build_baseline_b_prompt` 调用 `build_rag_control(top_k=8)`，材料是 8 条 `HeuristicEvidenceExtractor` 抽出的句子，**不是 chunk 级检索**；它的 `unsupported=0`/`locatability=100%` 因此有构造性优势，不能与 A 或 ResearchOS 直接横比。
- 这也是 `citation_completeness=1/15` 的另一个解释：prompt 只看到极小一部分语料，模型没有机会覆盖大多数 critical fact。

## 3. 逐任务（run2，当前 `reports/p8-baseline/scorecards.json`）

| task | variant | claims | chars | unsupported | locatability | completeness | traceability |
|---|---|---:|---:|---:|---:|---:|---:|
| `aioir_001` | A | 6 | 663 | 3/6 | 3/6 | 0/3 | 3/6 |
| `aioir_002` | A | 3 | 343 | 0/3 | 3/3 | 0/3 | 3/3 |
| `aioir_003` | A | 5 | 699 | 0/5 | 5/5 | 1/3 | 5/5 |
| `aioir_004` | A | 6 | 759 | 1/6 | 5/6 | 0/3 | 5/6 |
| `aioir_005` | A | 6 | 856 | 1/6 | 5/6 | 0/3 | 5/6 |
| `aioir_001` | B | 3 | 509 | 0/3 | 3/3 | 1/3 | 3/3 |
| `aioir_002` | B | 5 | 1066 | 0/5 | 5/5 | 0/3 | 5/5 |
| `aioir_003` | B | 6 | 719 | 0/6 | 6/6 | 0/3 | 6/6 |
| `aioir_004` | B | 5 | 659 | 0/5 | 5/5 | 0/3 | 5/5 |
| `aioir_005` | B | 6 | 572 | 0/6 | 6/6 | 0/3 | 6/6 |

run1 的逐任务值在 `reports/p8-baseline-run1/scorecards.json`；两套 `scorecards.json` 都保留了每条任务的 `numerator/denominator`，可直接复算。

## 4. 与 ResearchOS 的关系

| 指标 | ResearchOS（round3 final2-a） | Baseline A run2 | Baseline B run2 |
|---|---:|---:|---:|
| critical facts | 15/15 | 1/15 | 1/15 |
| unsupported claims | 0/110（ResearchOS major） | 5/26（Baseline 全部 claim） | 0/25（Baseline 全部 claim） |
| citation locatability | 1007/1007 | 21/26 | 25/25 |
| traceability | 921/921 | 21/26 | 25/25 |
| claims | 1,004 | 26 | 25 |

**不能直接横比**：ResearchOS 的 1,004 条 claim 是抽取式 claim，Baseline 只有 25 条左右；分母、claim 生成方式、memo 长度都不同。更关键的是 Baseline A 只读取 1.67%–2.02% 的全语料，Baseline B 只读取 8 条抽取句（0.84%–1.49% 的 concat 文本），两者都不是完整基线。Baseline 的 `unsupported`/`locatability` 是“报告里的引文能否在指定来源中找到”的确定性检查，不是 ResearchOS 的 §21 全套指标。Baseline 的 `citation_completeness=1/15` 可以说明两套一次性报告都漏了大多数 critical fact，但不能据此宣称 ResearchOS 的 15/15 是同一口径下的优越性。

## 5. 复现命令

```powershell
Set-Location -LiteralPath "D:\ResearchOS"
$env:PYTHONPATH = "D:\ResearchOS\src"
$env:RESEARCHOS_LLM_API_KEY = "<新key>"
& "D:\Anaconda\envs\reOS\python.exe" "D:\ResearchOS\scripts\run_baseline_api.py" --runs 2 --out "D:\ResearchOS\reports\p8-baseline-full"
```

单任务冒烟：

```powershell
& "D:\Anaconda\envs\reOS\python.exe" "D:\ResearchOS\scripts\run_baseline_api.py" --task "aioir_001" --variant "baseline_a" --out "D:\ResearchOS\reports\p8-baseline-full-smoke"
```

## 6. 边界与风险

> 以下第 1–3 条描述旧 prompt；修复后的完整边界见 §8.3。

1. **模型非确定性**：`temperature=0` 没有给出逐任务完全一致的结果。Baseline A 的 claims 数与逐任务分布都变了；B 的聚合指标稳定，但 `aioir_001`/`aioir_004` 的 claim 数在两次运行间不同。因此这里报告两次全量，而不是只报一次“最好看”的数字。
2. **Baseline B 不是“更好的 RAG”**：它实际是 `build_rag_control(top_k=8)` 的 8 条抽取句，不是 chunk 级检索；`citation_completeness=1/15` 说明它并没有把关键事实写全。B 的 100% locatability 有构造性优势，不能当作“B 比 A 更会引用”的证明。
3. **Baseline A 也不是“全文 concat”**：每来源只读前 1,200 字符；A 的 24%/19% unsupported 不能外推到“所有一次性拼接报告”。
4. **`citation_support` 仍未测**：Baseline scorecard 的该指标为 `NOT_MEASURED`，`citation_support` 抽样（n=30）是另一份产物，不能拿来填 Baseline 的格。
5. **`source_coverage`、`contradiction_recall`、`forbidden_claims`、`method_acquisition`**：Baseline scorecard 分别为 `NOT_APPLICABLE` / `NOT_APPLICABLE` / `NOT_APPLICABLE` / `NOT_MEASURED`；本报告不把它们算成已测。
6. **凭据**：测试使用的 key 只存在于当前会话环境；报告中不回显。由于 key 已在聊天中出现，建议在 DeepSeek 控制台轮换后再用于任何正式测量。
7. **未 commit**：本报告、runner、scorecards 均为未提交产物；不要覆盖 `reports/bench-p8*` 的既有验收目录。

## 7. 实现修复（round5）：prompt 已换，旧数字作废

### 7.1 修复内容

| 项 | 修复前 | 修复后 |
|---|---|---|
| Baseline A | `_digest(max_chars=1200)`，3 篇共 **3,600 字符**（全语料 1.67%–2.02%） | `BASELINE_A_BUDGET_CHARS = 1,000,000`，默认装入每篇**完整归一化正文**；5/5 任务 `corpus_share = 1.00`、`truncated_sources = []`；audit 逐篇记录 `chars/truncated` |
| Baseline B | `build_rag_control(top_k=8)` 的 **8 条抽取句**（1,658 字符，concat 0.84%–1.49%） | 自建 **chunk 级检索**：固定窗口 800 / stride 400，问题词元重叠打分，top-12 块、**9,600 字符 / 任务**；`chk_<source_key>_<n>` 偏移可复核；不再引用 controls |
| 入口 | `reports/p8-baseline/run_baseline_api.py`（一次性脚本，硬编码 `D:\ResearchOS`） | `scripts/run_baseline_api.py` + `src/research_os/benchmark/baseline_runner.py`；`--task/--variant/--out/--model/--base-url/--runs`；key 只读环境变量；无 key 退出 3 |

逐任务审计（`reports/p8-baseline-full-mock/prompt_audit.json`，独立重载语料复核）：

| task | 全语料 | A 装入 | A 覆盖 | A prompt 字符 | B 总块 | B 检索块 | B 检索字符 | B 来源覆盖 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `aioir_001` | 213,726 | 213,726 | 1.00 | 214,711 | 533 | 12 | 9,600 | 3/3 |
| `aioir_002` | 181,175 | 181,175 | 1.00 | 182,135 | 451 | 12 | 9,600 | 3/3 |
| `aioir_003` | 216,678 | 216,678 | 1.00 | 217,648 | 540 | 12 | 9,600 | 3/3 |
| `aioir_004` | 179,121 | 179,121 | 1.00 | 180,043 | 446 | 12 | 9,600 | 3/3 |
| `aioir_005` | 181,175 | 181,175 | 1.00 | 182,172 | 451 | 12 | 9,600 | 3/3 |

### 7.2 验收证据

- **红 → 绿**：`tests/unit/test_baseline_full_prompts.py`（6 条）+ `tests/integration/test_baseline_api_runner.py`（6 条）先 **12 failed**，编码后 **12 passed**。
- **全量**：`& D:\Anaconda\envs\reOS\python.exe -m pytest` → **623 passed, 2 skipped, 0 failed**（611 + 12）。
- **变异反证**（仅副本）：A 预算改回 1,200 → 3 failed；B 回退 `build_rag_control` → 1 failed；恢复后均回绿。
- **mock 端到端**（真实 CLI + 仅听 127.0.0.1 的假服务）：5 任务 × A/B = **10/10 MEASURED**；每条 2 claims、unsupported 0、locatability/traceability 1.0、completeness 0。**这是 plumbing 验收，不是 Baseline 分数。**
- **无 key 路径**：CLI 退出码 3、`NO_CREDENTIAL`、10 条 `NOT_MEASURED`、未发请求。
- **凭据/隔离**：输出目录与新增代码无 key 字面值；108 个保护文件哈希/mtime 一致；主库 sha256 未变。

### 7.3 真实两轮（已完成，见 §8）

真实 DeepSeek 两轮已由 MainAgent 用同一 key 执行；**完整结果见 §8**。命令（`--runs 2` 会写 `out/run1` 与 `out/run2`，不要重复嵌套）：

```powershell
$env:RESEARCHOS_LLM_API_KEY = "<轮换后的新 key>"
& D:\Anaconda\envs\reOS\python.exe scripts\run_baseline_api.py --runs 2 --out reports\p8-baseline-full
```

单任务冒烟：

```powershell
& D:\Anaconda\envs\reOS\python.exe scripts\run_baseline_api.py --task aioir_001 --variant baseline_a
```

**因此 §1 的表格只作为旧 prompt 下的历史 proxy 保留，不构成"完整 Baseline A/B 已完成"的证据；`citation_support` 仍 `NOT_MEASURED`，三向对比仍未成立。**

## 8. 完整 prompt 的两轮真实结果（round5 final）

- 运行：`reports/p8-baseline-full/scorecards.json`，20 条（2 轮 × 5 任务 × A/B），全部 `MEASURED`。
- 单任务冒烟：`reports/p8-baseline-full-smoke`，`aioir_001` / A 为 5 claims、0/5 unsupported、1/3 completeness。
- 两轮使用同一模型 `deepseek-v4-pro`、`temperature=0`；A/B 的 prompt 已分别是全语料与 chunk 级检索。

### 8.1 聚合结果

| 运行 | variant | claims | 输出字符 | unsupported | locatability | completeness | traceability |
|---|---|---:|---:|---:|---:|---:|---:|
| run1 | A | 30 | 4,133 | 3/30 = 10.0% | 27/30 = 90.0% | 4/15 = 26.7% | 27/30 = 90.0% |
| run1 | B | 27 | 3,426 | 1/27 = 3.7% | 26/27 = 96.3% | 0/15 = 0.0% | 26/27 = 96.3% |
| run2 | A | 30 | 4,399 | 1/30 = 3.3% | 29/30 = 96.7% | 3/15 = 20.0% | 29/30 = 96.7% |
| run2 | B | 28 | 3,766 | 1/28 = 3.6% | 27/28 = 96.4% | 1/15 = 6.7% | 27/28 = 96.4% |

`输出字符` 是 scorecard 的 `cost.chars`（报告正文），不是 prompt 字符；prompt 审计见 `reports/p8-baseline-full-mock/prompt_audit.json`（A 5/5 `corpus_share=1.00`、B 12 块 / 9,600 字符 / 任务）。

两轮合并（按 numerator/denominator 加权）：

| variant | claims | unsupported | locatability | completeness | traceability |
|---|---:|---:|---:|---:|---:|
| A | 60 | 4/60 = 6.7% | 56/60 = 93.3% | 7/30 = 23.3% | 56/60 = 93.3% |
| B | 55 | 2/55 = 3.6% | 53/55 = 96.4% | 1/30 = 3.3% | 53/55 = 96.4% |

### 8.2 逐任务（run2）

| task | variant | claims | unsupported | locatability | completeness |
|---|---|---:|---:|---:|---:|
| `aioir_001` | A | 6 | 0/6 | 6/6 | 2/3 |
| `aioir_002` | A | 6 | 0/6 | 6/6 | 0/3 |
| `aioir_003` | A | 6 | 0/6 | 6/6 | 1/3 |
| `aioir_004` | A | 6 | 1/6 | 5/6 | 0/3 |
| `aioir_005` | A | 6 | 0/6 | 6/6 | 0/3 |
| `aioir_001` | B | 5 | 1/5 | 4/5 | 1/3 |
| `aioir_002` | B | 6 | 0/6 | 6/6 | 0/3 |
| `aioir_003` | B | 6 | 0/6 | 6/6 | 0/3 |
| `aioir_004` | B | 5 | 0/5 | 5/5 | 0/3 |
| `aioir_005` | B | 6 | 0/6 | 6/6 | 0/3 |

run1 的逐任务值同样在 `reports/p8-baseline-full/run1/scorecards.json`；每条的 `numerator/denominator` 可直接复算。

### 8.3 解释与边界

1. **A 与 B 的差距不是“B 更强”**：A 的 completeness 两轮分别为 4/15、3/15，B 为 0/15、1/15；A 反而覆盖更多 critical fact。B 的 locatability 略高，但它的 12 个 chunk 是题目词元检索出的窗口，不能据此说 B 的检索优于 A 的全语料。
2. **两轮仍有非确定性**：A 的 claims 稳定在 30，但 unsupported 3→1、completeness 4→3；B 的 claims 27→28、completeness 0→1。`temperature=0` 不保证逐任务完全一致；报告给两轮而不是单次最好值。
3. **A/B 的 `citation_support` 仍 `NOT_MEASURED`**；`locatability/traceability` 只是引文是否出现在指定来源，不是“证据是否支持主张”。
4. **与 ResearchOS 不可直接横比**：ResearchOS 有 1,004 条抽取式 claim、15/15 facts、1007/1007 locatability；Baseline 只有 27–30 条 claim。Baseline 的 completeness 低，说明一次性报告仍漏关键事实，但 claim 生成方式与分母不同，不能据此做单指标优越性结论。
5. **仍未完成的三向对比**：`citation_support` 全量/独立判定、method acquisition 种子标注、contradiction recall、token 成本、conclusion→claim 仍缺；P8 仍是 **PARTIAL**。
6. **旧 proxy 不再引用**：`reports/p8-baseline`、`p8-baseline-run1` 的 6/25、5/26、0/25 等数字保留作历史证据，但不是当前实现的分数。

### 8.4 MainAgent 复核（不依赖子 agent 转述）

- **重算**：从 `reports/p8-baseline-full/scorecards.json` 的 20 条逐条取 `numerator/denominator`，聚合结果与 §8.1 完全一致；`status` 全 `MEASURED`、`cost.model` 全 `deepseek-v4-pro`、`citation_support` 全 `NOT_MEASURED`、`run` 仅 1/2。
- **prompt 独立重建**：用当前 `load_tasks` + `build_baseline_a_bundle/b_bundle` 对 5 个任务重新计算，A 为 213,726 / 181,175 / 216,678 / 179,121 / 181,175 字符，`corpus_share=1.00`、`truncated_sources=[]`；B 为 12 块 / 9,600 字符 / 任务、3/3 来源，块总数 533 / 451 / 540 / 446 / 451，与 `prompt_audit.json` 一致。
- **回归**：`pytest -o addopts="--basetemp=.pytest_tmp" -q` 退出码 0，**623 passed / 2 skipped**（625 collected）。
- **隔离**：主库 `research_os.db` sha256 `6C032D03…8150C4CC`，mtime `2026-11-17T11:51:04+08:00`；测试与两轮 API 未改主库。
- **凭据**：`docs/`、`reports/` 递归扫描无 `sk-` 字面量。
- **口径提醒**：`mode="recorded"` 是评分器“从已保存的模型输出重算”的工作模式，**不代表没有调用模型**；20 条报告均由 `deepseek-v4-pro` 的真实输出生成。`cost.chars` 是输出字符，不是 prompt 字符。

### 8.5 模型口径变更（2026-11-18）

- **历史结果保留原标签**：`reports/p8-baseline-full` 的 20 条（run1/run2 × 5 任务 × A/B）是 `deepseek-v4-pro` 产出，`cost.model` 标签与既有数字**原样保留，不改写、不冒充 flash**；本节不重算、不覆盖 §8.1–§8.4 的任何数值。
- **后续真实调用统一 `deepseek-flash`**：自 2026-11-18 起，所有新的真实 Baseline / 判官 / 重跑调用统一 `deepseek-flash`，新跑必须单独标注 `cost.model=deepseek-flash`；旧的 `deepseek-v4-pro` / pro 结果不得并入新口径统计。
- **跨模型不可直接比较**：`deepseek-v4-pro` 历史结果与后续 `deepseek-flash` 结果之间**不构成可比基线**；即使 prompt、温度、任务材料完全相同，模型版本差异本身就是未控制变量，不得据此做单指标优劣结论。需要对比时，必须同模型、同口径重跑一轮并在报告中分别标注模型。

# P8 离线 Benchmark 报告

- **日期**：2026-11-17
- **数据集**：`benchmarks/tasks/aioir_001..005.json`（5 个种子任务，6 篇本地 AIOIR 论文）
- **运行模式**：`local`（语料直接供给，不跑 discovery）
- **数据库**：`reports/bench-p8/bench-final.db`（独立于 `research_os.db`；同目录 `bench.db` 保留前两代 run 作历史）
- **原始产物**：`reports/bench-p8/scorecard.json` / `scorecard.md` / `memos/<task>/<run>.md`
- **代码**：`src/research_os/benchmark/{tasks,metrics,runner,controls,baselines}.py`
- **测试基线**：`665 collected / 663 passed / 2 skipped`（reOS 3.12.15 / pytest 9.1.1；P3/P4/P6/P1 收口新增用例后，含 bench describer wiring 测试；本报告 §2–§4 的数字仍是 round3 状态）
- **审验**：`docs/superpowers/plans/2026-11-17-p8-evaluation-review.md`（打回：5 P0 / 14 P1 / 9 P2）。P0 处置见计划 §8；本报告按处置后的指标名与语料钉重跑。
- **2026-11-18 收口补记（本报告其余章节保留 2026-11-17 状态）**：`citation_support` 已用 `deepseek-flash` 全量实测（n=921，strict 92.18%，lenient 94.25%，κ 0.7119，50 对错误证据 50/50），但 **50 条互盲独立校准 agreement 68.0%、κ=0.3025（<0.60），现只能作筛查线索，不能作主质量指标**；P1b 16 条第三裁决显示 judge A **10/16=62.5%** vs 子 agent **2/16=12.5%**，16/16 为片段/表格/证据错配，根因在 **claim 构造**。round4 又完成真实主流程重跑（5/5 `COMPLETED`，15 calls，33,525 input / 104,925 output / 138,450 total tokens，5 条 `CONCLUSION_BASIS`）；P0 artifact 审计显示 round4 的 921 条 SUPPORTED claim 全部与 evidence 原句相同。P8 仍为 **PARTIAL**，round4 `citation_support` / `method_acquisition` 仍 `NOT_MEASURED`，`contradiction_recall` 仍 `NOT_ESTIMABLE`。最新状态以 `2026-11-17-p8-closeout-status.md`、`2026-11-17-p8-unmeasured.md`、`2026-11-18-p8-citation-calibration.md` 与 `reports/p8-closeout-p8-real/{verification.md,artifact_audit.md}` 为准。

---

## 1. 结论先行

1. **5/5 任务完成**。ResearchOS 收回 **15/15** 条人工核对的 critical fact；
   `unsupported_claim_rate` 为 **0/110**（major claims）；**1007/1007** 条
   SUPPORTS 引文逐字可定位（字符偏移）。
2. **主指标在本轮不判别**：所有 claim 都是逐字抽取句，`unsupported=0` 是构造
   结果，不是质量差异。要让它判别，必须有非抽取式 claim 或 LLM 基线。
   验收样本 `run_94b5b540d88d` 的 `0/110` 同样是恒等式（1004 条 claim 全
   `SUPPORTED`）；指标判别力由合成用例
   `test_unsupported_claim_rate_uses_major_denominator`（含 `0.50 dB` 的
   `UNSUPPORTED` claim → `1/2`）提供。
3. **朴素拼接对照也拿 15/15**，代价是 **5,632 条 claim**（ResearchOS 1,004 条，
   5.6 倍差距）。但 ResearchOS 的 memo 总量 **900,355 字符**，比拼接语料
   **813,057 字符**还大约 **10.7%**——“结构化”没有自动换来更短的报告。
   （round3 修复后 memo 可跨运行复现：两次 bench 5 任务 `memo_chars` 差值全 0。）
4. **RAG 对照只拿 1/15**：按问题词元取 top-12 句，12 句里 0 条命中任何数值事实。
   这不是“RAG 一定差”，而是“按问题词选句的 RAG 在这个任务上会饿死”。
5. **Baseline A/B：完整 prompt 两轮已跑，但三向对比仍未成立**：旧实现每篇只取前 1,200 字符（全语料 1.67%–2.02%）、B 用 8 条抽取句（concat 0.84%–1.49%），旧 proxy 数字已作废。round5 改为 **A 全语料**（`BASELINE_A_BUDGET_CHARS=1,000,000`，5/5 `corpus_share=1.00`）与 **B chunk 级检索**（12 块 / 9,600 字符 / 任务），并用 DeepSeek `deepseek-v4-pro` 跑了两轮：A 的 unsupported 为 **3/30、1/30**，locatability **27/30、29/30**，completeness **4/15、3/15**；B 为 **1/27、1/28**，**26/27、27/28**，completeness **0/15、1/15**（`reports/p8-baseline-full/scorecards.json`，20/20 `MEASURED`）。A 的 completeness 高于 B，B 的 locatability 略高但不是“检索更强”。`citation_support` 已在 2026-11-18 用 `deepseek-flash` 实测（921 条，strict 92.18%，lenient 94.25%，κ 0.7119），但 50 条互盲独立校准 κ=0.3025（<0.60），只能作筛查；method acquisition 种子 18/18（`PROVISIONAL`，L3 `CONFIG_GATED`）；contradiction recall 仍 `NOT_ESTIMABLE`，P8 状态仍是 **PARTIAL**。

---

## 2. 逐任务结果（ResearchOS）

| task | run | facts | unsupported major | locatability | traceability | claims | memo chars | wall clock |
|---|---|---|---|---|---|---|---|---|
| `aioir_001` | `run_484d45633b4a` | 3/3 | 0/24 | 211/211 | 195/195 | 217 | 203,313 | 4.10 s |
| `aioir_002` | final2-a | 3/3 | 0/19 | 188/188 | 169/169 | 182 | 158,637 | 1.22 s |
| `aioir_003` | final2-a | 3/3 | 0/28 | 246/246 | 223/223 | 243 | 233,268 | 4.22 s |
| `aioir_004` | final2-a | 3/3 | 0/20 | 174/174 | 165/165 | 180 | 146,463 | 1.02 s |
| `aioir_005` | final2-a | 3/3 | 0/19 | 188/188 | 169/169 | 182 | 158,674 | 1.25 s |
| **合计** | — | **15/15** | **0/110** | **1007/1007** | **921/921** | **1,004** | **900,355** | — |

数据取自 `reports/bench-p8-round3/final2-a`（round3 修复后的离线运行）。wall clock 受机器负载影响，两次复跑同一任务可差 0.1–0.5 s，不作为稳定性指标。

`source_coverage` 五格均为 `NOT_APPLICABLE`（local 模式：三篇语料是任务给进去的，
100% 只会测量任务文件，不会测量系统的检索能力）。`contradiction_recall` 五格
均为 `NOT_MEASURED`（任务没有已知矛盾，但缺的是冻结标注集，不是分母不该存在）。
`citation_support` 五格在 2026-11-17 的 round3 状态为 `NOT_MEASURED`（引文可定位不等于证据支持主张）；2026-11-18 已另用 `deepseek-flash` 对 921 条 SUPPORTED claim 全量实测（strict 92.18%），不是这五格的逐任务值。

---

## 3. 两条对照（不是 Baseline A/B）

| variant | facts | unsupported major | locatability | claims | 文本字符 | wall clock |
|---|---|---|---|---|---|---|
| `control_concat` | 15/15 | 0/5,632 | 5,632/5,632（假设） | 5,632 | 813,057 | 4.67 s |
| `control_rag` (top-12) | 1/15 | 0/60 | 60/60（假设） | 60 | 12,270 | 5.98 s |

- 两条对照都是**逐句抽取**：`unsupported_claim_rate` 与 `citation_locatability`
  由构造恒为 0 / 100%，所以这两格不能拿来证明谁更好；locatability 是“句子就是
  它自己”，不是真的做了偏移检查。
- **scorecard 顶部固定声明**：“三向对比未成立——Baseline A/B 未执行；本表只有 ResearchOS 与两条抽取式对照”。这是生成时的状态；round5 后 Baseline A/B 已用完整 prompt 跑两轮（见 `2026-11-17-p8-baseline-ab.md` §8），且 `citation_support` 已于 2026-11-18 用 `deepseek-flash` 实测（n=921，strict 92.18%）；但 Baseline 与 ResearchOS 分母不同、Baseline 为 `deepseek-v4-pro` 历史结果，故报告不得把这当成完整的三向对比。
- `concat` 的 15/15 说明：只要把全文摊开，关键事实当然都在；真正的代价是
  1,004 → 5,632 条 claim（5.6×）与读者要自己从 813k 字符里找。
- `rag` 的 1/15 说明：按问题词元取句的检索器会漏掉“方法名 + 数据集 + 数值”
  这类事实；它抽中的 12 句大多是引言/背景句。`control_rag` 不是 Baseline B 的代理；
  round5 的 Baseline B 已改为 chunk 级检索并跑了两轮（见 `2026-11-17-p8-baseline-ab.md` §8）。

---

## 4. 七项指标逐项解释（证明了什么、没证明什么）

### 4.1 `unsupported_claim_rate`（主指标）

- 定义：`非 SUPPORTED major claims / 全部 major claims`；major 沿用 P7 的
  **数值门槛**（含 `dB`/`%` 且不是 `Rows =` / 行首 `Method` 的表格残片）。
- **为什么不加 `SUPPORTED` / `identity_key`**：P7 的四元合取是反证**选样**门槛，
  只把已支持、可配对的定量 claim 送进反证；本指标要数“所有 major 里的未支持
  比例”。若 major 也要求 `SUPPORTED`，分子在集合上恒为空，指标结构性恒 0。
  审验 P0-03 的这一条修法已拒绝，理由写进计划 §2.3 第 1 项。
- 结果：ResearchOS **0/110**；concat **0/5,632**；rag **0/60**。
- **没证明**：所有 claim 都是证据句的逐字复制（`claim_builder` 只在
  `_CLAIM_MARKERS` 命中时建 claim），所以“支持”是文本复制，不是推理判断。
  这项在本轮是回归锁，不是质量差异来源。判别力只在合成红用例上成立。

### 4.2 `citation_locatability`（§21 citation correctness 的机械部分）

- 定义：每条 SUPPORTS 证据的 `chunk_id` 存在、chunk 属于同一 source version、
  `char_start/char_end` 在界内、`chunk.text[start:end] == evidence.text`、
  来源 `verified`。**偏移是字符偏移**；按 UTF-8 字节切片会在 371 条里假红 232 条。
- 结果：**1007/1007**；`run_4b2bd0da29b4` 冒烟样本 **50/50**。
- **没证明**：引文“可定位”不等于“证据支持主张”。一条完全逐字的引文也可能
  与 claim 无关。真正的 citation correctness 需要人工/模型判定，本轮单列
  `citation_support: MEASURED — SCREENING ONLY（n=921，strict 92.18%，lenient 94.25%；model-annotated；50 条互盲校准 κ=0.3025，<0.60）`，不能把 1007/1007 读成 100% support。

### 4.3 `citation_support`（§21 citation correctness 的语义部分）

- 状态：**2026-11-18 已实测为 `MEASURED — SCREENING ONLY`**（`deepseek-flash`，model-annotated）：921 条 SUPPORTED claim，strict 849/921 = 92.18%，lenient 94.25%，Wilson 95% CI [90.27%, 93.75%]，A/B 200 双判一致率 93.00%、κ 0.7119，50 对错误证据对照 A/B 均 50/50；但 50 条互盲独立校准 agreement 68.0%、κ=0.3025（<0.60），所以只能作筛查。下面 2026-11-17 的 `NOT_MEASURED` 记录保留为历史状态。
- 这一格存在的目的，是让缺口在 scorecard 上可见；只写在 note 里会被汇总表抹掉。

### 4.4 `citation_completeness`

- 定义：每条 critical fact 需要一条 SUPPORTED claim 包含全部 `must_match`
  短语，且 supporting evidence 来自指定 source。
- 结果：**15/15**。
- **需要注意**：第一版任务里 4 条 fact 是“单编码器/门控”这类**方法组成**，
  它们存在于 evidence 但不进入 claim（`claim_builder` 只把可测量断言升级为
  claim）。这说明它们属于 **L1–L4 method acquisition**，不属于 citation
  completeness；已改成论文里可测量的断言（0.19 dB、24.75 dB、achievement 句）。
  这次修正是 benchmark 设计修正，不是流水线修 bug。

### 4.5 `source_coverage`

- local 模式 **NOT_APPLICABLE**。这不是“100%”，是“没有分母”。
- 要测“系统能否找回人工 curated 的来源”，必须跑 `live` discovery；本轮没有。

### 4.6 `contradiction_recall`

- 5 个任务 `expected_contradictions=[]` → **NOT_MEASURED**（缺冻结矛盾标注集，
  不是结构上不该有分母）。
- P5 的实测是 1,049 候选对 → 30 判 → **0 条真矛盾**。在真实 AIOIR 语料上
  硬编“已知矛盾”会让分母变成伪造。要测 recall，必须先有独立标注的矛盾对。

### 4.7 `traceability`

- 定义：SUPPORTED claim 至少有一条完整
  `claim → relation → evidence → chunk → source` 链。
- 结果：**921/921**。同样由构造保证（claim 就是 evidence 句），它是回归锁。
- **已知缺口**：§21 的 traceability 还要求“结论 → claim”一跳；memo 的结论句
  没有 claim id，本轮只测 claim → evidence，少一层，未补。

### 4.8 `cost`

| 项 | ResearchOS | 对照 |
|---|---|---|
| search calls | 0（local） | 0 |
| LLM calls | 0 | 0 |
| sources deep read | 0（local 不走 deep read） | 0 |
| documents read | 3 / task（且 `Path.exists()` 为真） | 3 / task |
| wall clock | 1.02–4.22 s / task（round3 复跑，受负载影响） | 0.56–1.58 s / task |
| estimated USD | 0.0 | 0.0 |
| input/output tokens | **NOT_MEASURED**（budget 无字段，client 不回 usage） | 同左 |
| memo chars | 146k–233k / task | concat 149k–181k / task |

- 本轮全部离线，0 网络、0 模型调用，所以成本数字只证明“离线可跑”，不证明
  live 成本。
- **memo 体积是真实成本**：ResearchOS 的 900,355 比 concat 的 813,057 更大
  （约 10.7%）。如果 P8 的目标是“更短、更可读”，当前结构没有做到；它做到的
  是每条 claim 有 identity/relation/status，且可逐条追溯。

### 4.9 `method_acquisition`（§21 追加）

- **NOT_MEASURED**：需要按域冻结 L1–L4 的 present/absent/ambiguous 标注与
  quote/location；5 个任务的 6 篇论文没有这套标注。
- 现有 `scripts/method_acquisition_audit.py` 的 40 篇审计是另一个分母，
  不能搬来当种子任务分数。

### 4.10 Baseline B 检索层：`fact_chunk_hit_rate`（P6，离线、无 LLM）

- **口径**：对 5 个任务各 3 条 critical fact（共 **15** 条），检查其 `must_match`
  短语是否在**同来源的单个检索块**内全部命中（大小写不敏感、空白归一化；
  跨块拼接不计）；`k = 6 / 12 / 24` 三档分别计算。脚本
  `scripts/eval_baseline_b_retrieval.py`；独立验证
  `reports/p8-closeout-p6/verification.md`；逐短语上下文归因见
  `reports/p8-closeout-p6/attribution_deep.json`。
- **结果**：`fact_chunk_hit_rate` = **3/15 = 0.2**；k=6、12、24 三档**相同**
  （均 3/15 = 0.2）。分任务命中：`aioir_001`=1、`002`=0、`003`=1、
  `004`=0、`005`=1。`source_coverage` 全部任务、全部 k 均为 **3/3**。
- **15 条归因**（逐类计数）：
  - **3 条**在 k=6 已命中（共存块问题词重叠分高、排前列，扩 k 不改变状态）：
    `001/cf1`、`003/cf3`、`005/cf3`。
  - **12 条**短语在归一化正文中真实存在、全量分块也存在共存窗口，但该窗口
    排在 top-24 之外 → **检索/排序失败**：结果/分析段句子与问题词重合少，
    被摘要/引言/数据集描述/表格类块挤出前 24；k 从 6 加到 24 未补回任何一条。
  - **0 条**属于正文无短语的语料/标注缺口。
- **口径边界（必须与数字并列解释）**：
  - 这是**检索层指标，不是 Baseline B 的报告分数**。命中只说明检索块带上了
    该事实，不说明模型在报告里写了这条事实；脚本不输出 claims / unsupported /
    completeness / locatability 等任何报告级分数。
  - `source_key` 限定只做**任务本地标签相等**（`chunk.source_key ==
    fact.source_key`），不做 DOI/arXiv/标题身份解析，也不经 claim/SUPPORTED 层；
    口径**弱于** `citation_completeness` 的文献身份匹配（DOI > arXiv ID >
    归一化标题相似度 ≥ 0.92）。两者测量对象不同：completeness 数被支撑的 fact，
    本指标数被检索到的来源/块。
  - 词元重叠检索不是"更好的 RAG"；`must_match` 为短语匹配，同义改写可能被低估。
- **变异杀伤**：定向 `test_b_retrieval_eval.py` **8 passed**（原 7 条 + T8
  `test_t8_hit_requires_all_phrases_in_one_chunk`）。变异 A（命中规则由"全部短语"
  改成"任一短语"）已由 **T8** 杀红：跨块拆分的短语判 False、单块全短语判 True、
  短语顺序无关、仅匹配单短语判 False，合取口径在测试层面被钉住。

---

## 5. 本轮真正学到的三件事

1. **“事实都在”不等于“系统会总结”**。concat 15/15 证明覆盖不是难点；
   难点是把 813k 字符压成 1,004 条有身份的 claim，并且不丢事实。当前做到了
   前者（15/15、1,004 条），没做到后者（memo 反而更大）。
2. **主指标需要非抽取式 claim 才能判别**。在 `claim_builder` 只复制证据句的
   前提下，unsupported rate 恒 0；继续拿它当“质量提升”的证据是自欺。
3. **RAG 的弱是检索的弱，不是 RAG 的弱**。top-12 按问题词选句在本任务上
   只中 1/15；真正的 Baseline B 需要 chunk 级检索 + LLM 改写，否则对比不公平（round5 已把 B 实现为 chunk 级检索并跑真实两轮，见 `2026-11-17-p8-baseline-ab.md` §8）。

---

## 6. 变异探针（2026-11-17 13:22）

在仓库副本 `.pytest_tmp_p8mut` 上分别施加三个变异，主仓库 `src/` 不动，跑完即删：

| 变异 | 绑定用例 | 结果 |
|---|---|---|
| 删“来源 verified”检查 | `test_citation_locatability_requires_verified_source` | 红（1 failed） |
| local 模式 source coverage 恒报 100% `MEASURED` | `test_source_coverage_na_in_local_mode` | 红（1 failed） |
| claim 缺失时 critical fact 仍算覆盖 | `test_critical_fact_missing` | 红（1 failed） |

**3/3 killed**，每条只红对应用例。这只证明三个检查点有测试保护，不证明指标本身
有判别力；主指标的判别力仍只来自合成 `1/2` 用例。

---

## 7. 未测清单（P8 不能宣称 DONE 的理由）

| 项 | 状态 | 前置 |
|---|---|---|
| Baseline A（search → concat → one-shot） | `MEASURED`（完整 prompt，2 轮） | 全语料（预算 1,000,000；5/5 `corpus_share=1.00`、无截断）；run1 30 claims / unsupported 3/30 / loc 27/30 / completeness 4/15；run2 30 / 1/30 / 29/30 / 3/15；见 `docs/evaluation/2026-11-17-p8-baseline-ab.md` §8 |
| Baseline B（search → RAG → report） | `MEASURED`（完整 prompt，2 轮） | chunk 级检索（800/400 窗口，top-12 块、9,600 字符/任务，3/3 来源覆盖）；run1 27 / 1/27 / 26/27 / 0/15；run2 28 / 1/28 / 27/28 / 1/15；旧 proxy（0/25、25/25）作废 |
| Baseline B 检索层 `fact_chunk_hit_rate`（P6，离线） | `MEASURED`（检索层，**非** Baseline B 报告分数） | 3/15 = **0.2**，k=6/12/24 相同；12 条正文有短语但 top-24 未覆盖（检索/排序失败）、0 条语料缺词、3 条 k=6 已命中；`source_coverage` 全 3/3；归因见 `reports/p8-closeout-p6/verification.md` 与 `attribution_deep.json` |
| citation support（证据是否支持主张） | `MEASURED — SCREENING ONLY`（n=921，`deepseek-flash`，model-annotated；κ 0.3025 vs independent） | strict 849/921 = 92.18%，lenient 94.25%，Wilson CI [90.27%, 93.75%]，A/B 一致率 93.00%、κ 0.7119，50 对错误证据 50/50；`claim==evidence` 908/921 = 98.59% 为构造性上限；50 条互盲校准 κ=0.3025 <0.60，不能作主指标；见 `docs/evaluation/2026-11-18-p8-citation-calibration.md` |
| source coverage（live discovery） | `NOT_APPLICABLE`（local） | 网络 + search provider |
| contradiction recall | `NOT_ESTIMABLE`（real 语料无正例） | 独立矛盾标注 |
| method acquisition L1–L4 | `MEASURED (PROVISIONAL, 18/18)`（6 篇种子；L3 `CONFIG_GATED` 不进分母） | 真人/专家标注升级为冻结真值 |
| traceability 结论→claim | `MEASURED`（round4 真实 run；近退化） | 5/5 run，各 2/2；结论段是 2 句聚合计数散文 |
| token 成本 | `MEASURED`（round4 真实 run；USD 未配价目） | 15 calls / 33,525 input / 104,925 output / 138,450 total；`cost_usd=0.0` 不是实价 |

---

## 8. 复现

```powershell
$env:PYTHONPATH="D:\ResearchOS\src"
D:/Anaconda/envs/reOS/python.exe -m research_os.cli bench `
  --tasks benchmarks/tasks --out reports/bench-p8 --controls `
  --db sqlite:///reports/bench-p8/bench-final.db
```

- 语料在 `data/`（`.gitignore` 覆盖），任务文件用 `sha256` 钉住**一手 PDF/HTML**；
  AnyIR 与 WeatherPrompt 钉缓存 `.html`，不再钉派生 `.txt`（重预览或改解析器
  会让派生件变、一手件不变，钉错对象会制造假红）。缺失时 `CORPUS_MISSING`，
  不会静默算 0。
- 五个 run 与 `research_os.db` 隔离；重跑会追加 run，不覆盖历史。
- `scorecard.json` 的 `comparison_complete=false`，`scorecard.md` 顶部有
  “三向对比未成立”声明；Baseline A/B 的完整两轮实测在独立报告
  `2026-11-17-p8-baseline-ab.md` §8（20 条 `MEASURED`，`reports/p8-baseline-full/scorecards.json`），
  旧 proxy 只保留在该文 §1–§4 作历史；`citation_support` 已实测（n=921，strict 92.18%），但 Baseline 与 ResearchOS 的分母/模型口径不同，因此仍不构成完整三向对比。

---

## 9. 2026-11-18 round4 真实重跑

- **命令**：`research-os bench --tasks benchmarks/tasks --out reports/bench-p8-round4 --controls`
- **模型**：`deepseek-flash`（provider `openai`，base URL `https://api.deepseek.com`）
- **结果**：5/5 run `COMPLETED`；15/15 scorecard `MEASURED`；15 次 LLM 调用；**33,525 input / 104,925 output / 138,450 total tokens**；每 run `llm_token_usage_complete=true`。
- **conclusion**：5 条 `CONCLUSION_BASIS`，5/5 `conclusion_claim_coverage=2/2`；这是 2 句聚合计数散文的近退化比例，不是证据级 traceability。
- **L3 事件**：9 条局部拒收（4 `METHOD_POINT_UNLOCATABLE` + 5 `METHOD_DESCRIPTION_REJECTED`），不是 run 失败。
- **仍未测**：round4 scorecard 的 `citation_support` / `method_acquisition` 仍 `NOT_MEASURED`；`cost_usd=0.0` 是未配价目表的占位，不是实价；`contradiction_recall` 仍不可估。
- **证据**：`reports/p8-closeout-p8-real/verification.md`、`evidence.json`、`reports/bench-p8-round4/scorecard.json`、`bench.db`。

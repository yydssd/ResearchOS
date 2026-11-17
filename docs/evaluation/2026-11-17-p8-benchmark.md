# P8 离线 Benchmark 报告

- **日期**：2026-11-17
- **数据集**：`benchmarks/tasks/aioir_001..005.json`（5 个种子任务，6 篇本地 AIOIR 论文）
- **运行模式**：`local`（语料直接供给，不跑 discovery）
- **数据库**：`reports/bench-p8/bench-final.db`（独立于 `research_os.db`；同目录 `bench.db` 保留前两代 run 作历史）
- **原始产物**：`reports/bench-p8/scorecard.json` / `scorecard.md` / `memos/<task>/<run>.md`
- **代码**：`src/research_os/benchmark/{tasks,metrics,runner,controls,baselines}.py`
- **测试基线**：`571 passed / 2 skipped / 573 collected`（新增 39 条，全量 22.61 s）
- **审验**：`docs/superpowers/plans/2026-11-17-p8-evaluation-review.md`（打回：5 P0 / 14 P1 / 9 P2）。P0 处置见计划 §8；本报告按处置后的指标名与语料钉重跑。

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
   5.6 倍差距）。但 ResearchOS 的 memo 总量 **899,872 字符**，比拼接语料
   **813,057 字符**还大约 **10.6%**——“结构化”没有自动换来更短的报告。
4. **RAG 对照只拿 1/15**：按问题词元取 top-12 句，12 句里 0 条命中任何数值事实。
   这不是“RAG 一定差”，而是“按问题词选句的 RAG 在这个任务上会饿死”。
5. **四项没测**：Baseline A/B（无 LLM 凭据）、citation support（需人工/判官）、
   method acquisition L1–L4（无标注语料）、contradiction recall（无冻结矛盾标注）。
   P8 状态只能是 **PARTIAL**。

---

## 2. 逐任务结果（ResearchOS）

| task | run | facts | unsupported major | locatability | traceability | claims | memo chars | wall clock |
|---|---|---|---|---|---|---|---|---|
| `aioir_001` | `run_94b5b540d88d` | 3/3 | 0/24 | 211/211 | 195/195 | 217 | 203,035 | 3.19 s |
| `aioir_002` | `run_1a0e264d67cf` | 3/3 | 0/19 | 188/188 | 169/169 | 182 | 158,637 | 0.84 s |
| `aioir_003` | `run_c55a512222df` | 3/3 | 0/28 | 246/246 | 223/223 | 243 | 233,063 | 2.54 s |
| `aioir_004` | `run_d3eba06936a1` | 3/3 | 0/20 | 174/174 | 165/165 | 180 | 146,463 | 0.76 s |
| `aioir_005` | `run_ad8f402393bd` | 3/3 | 0/19 | 188/188 | 169/169 | 182 | 158,674 | 0.89 s |
| **合计** | — | **15/15** | **0/110** | **1007/1007** | **921/921** | **1,004** | **899,872** | **8.22 s** |

`source_coverage` 五格均为 `NOT_APPLICABLE`（local 模式：三篇语料是任务给进去的，
100% 只会测量任务文件，不会测量系统的检索能力）。`contradiction_recall` 五格
均为 `NOT_MEASURED`（任务没有已知矛盾，但缺的是冻结标注集，不是分母不该存在）。
`citation_support` 五格均为 `NOT_MEASURED`（引文可定位不等于证据支持主张）。

---

## 3. 两条对照（不是 Baseline A/B）

| variant | facts | unsupported major | locatability | claims | 文本字符 | wall clock |
|---|---|---|---|---|---|---|
| `control_concat` | 15/15 | 0/5,632 | 5,632/5,632（假设） | 5,632 | 813,057 | 4.67 s |
| `control_rag` (top-12) | 1/15 | 0/60 | 60/60（假设） | 60 | 12,270 | 5.98 s |

- 两条对照都是**逐句抽取**：`unsupported_claim_rate` 与 `citation_locatability`
  由构造恒为 0 / 100%，所以这两格不能拿来证明谁更好；locatability 是“句子就是
  它自己”，不是真的做了偏移检查。
- **scorecard 顶部固定声明**：“三向对比未成立——Baseline A/B 未执行；本表只有
  ResearchOS 与两条抽取式对照”。报告不得把这当成“优于 Baseline”的证据。
- `concat` 的 15/15 说明：只要把全文摊开，关键事实当然都在；真正的代价是
  1,004 → 5,632 条 claim（5.6×）与读者要自己从 813k 字符里找。
- `rag` 的 1/15 说明：按问题词元取句的检索器会漏掉“方法名 + 数据集 + 数值”
  这类事实；它抽中的 12 句大多是引言/背景句。若把它当 Baseline B 的代理，
  会低估 Baseline B；真正的 Baseline B 仍需 LLM 与更好的 chunk 检索。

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
  `citation_support: NOT_MEASURED`，不能把 1007/1007 读成 100% support。

### 4.3 `citation_support`（§21 citation correctness 的语义部分）

- 状态：**`NOT_MEASURED`**。需要“这句话是否真的支持该主张”的标注，本轮没有做。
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
| wall clock | 0.76–3.19 s / task | 0.56–1.58 s / task |
| estimated USD | 0.0 | 0.0 |
| input/output tokens | **NOT_MEASURED**（budget 无字段，client 不回 usage） | 同左 |
| memo chars | 146k–233k / task | concat 149k–181k / task |

- 本轮全部离线，0 网络、0 模型调用，所以成本数字只证明“离线可跑”，不证明
  live 成本。
- **memo 体积是真实成本**：ResearchOS 的 899,872 比 concat 的 813,057 更大
  （约 10.6%）。如果 P8 的目标是“更短、更可读”，当前结构没有做到；它做到的
  是每条 claim 有 identity/relation/status，且可逐条追溯。

### 4.9 `method_acquisition`（§21 追加）

- **NOT_MEASURED**：需要按域冻结 L1–L4 的 present/absent/ambiguous 标注与
  quote/location；5 个任务的 6 篇论文没有这套标注。
- 现有 `scripts/method_acquisition_audit.py` 的 40 篇审计是另一个分母，
  不能搬来当种子任务分数。

---

## 5. 本轮真正学到的三件事

1. **“事实都在”不等于“系统会总结”**。concat 15/15 证明覆盖不是难点；
   难点是把 813k 字符压成 1,004 条有身份的 claim，并且不丢事实。当前做到了
   前者（15/15、1,004 条），没做到后者（memo 反而更大）。
2. **主指标需要非抽取式 claim 才能判别**。在 `claim_builder` 只复制证据句的
   前提下，unsupported rate 恒 0；继续拿它当“质量提升”的证据是自欺。
3. **RAG 的弱是检索的弱，不是 RAG 的弱**。top-12 按问题词选句在本任务上
   只中 1/15；真正的 Baseline B 需要 chunk 级检索 + LLM 改写，否则对比不公平。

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
| Baseline A（search → concat → one-shot） | `NOT_MEASURED` | LLM 凭据；prompt 已实现并有单测 |
| Baseline B（search → RAG → report） | `NOT_MEASURED` | LLM 凭据 + 更好的 chunk 检索 |
| citation support（证据是否支持主张） | `NOT_MEASURED` | 30 条抽样 + 人工/模型判定 |
| source coverage（live discovery） | `NOT_APPLICABLE`（local） | 网络 + search provider |
| contradiction recall | `NOT_MEASURED` | 独立矛盾标注 |
| method acquisition L1–L4 | `NOT_MEASURED` | 6 篇 × 4 层冻结标注 |
| traceability 结论→claim | `NOT_MEASURED` | memo 结论句带 claim id |
| token 成本 | `NOT_MEASURED` | `ResearchBudget` 加字段 + client 回 usage |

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
  “三向对比未成立”声明。

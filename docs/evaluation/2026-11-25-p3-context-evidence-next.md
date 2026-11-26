# P3 context+evidence 下一轮实验（2026-11-25）

- **状态**：**RENDERED 5/5**（2026-11-25 首次重跑）；context rubric 已收口为 **CLOSED_DESCRIPTIVE**——只保留 `grounded` 与 `context_quality` 描述，`strong`/`load-bearing` 不进 gate（HD-043）。A/B 独立措辞复核不收敛（quality 一致率 44.1%、κ 0.1812），人工抽检 12/12 grounded 但 `load-bearing` 仅 4/12，a3 定向 strong 8/8 被判 no。新 prompt 未提高 exact evidence 命中率，strict 仍未设为默认。
- **目标**：在 round4 5 个 run 上用同一 `deepseek-flash` 重跑新 `SYSTEM_PROMPT`，与旧 `reports/p8-closeout-p3` 对照，验证 `claim = context + evidence` 是否可稳定产出。
- **不是**：不是支持判定，不是 `report_citation_support` 升级，也不把结构指标当质量分。
- **交接**：`docs/handover/2026-11-25-p3-context-closeout-handover.md`（下一 agent 入口：状态、边界、复现命令、未完成项）。

## 本轮已补的代码

1. `ReportSynthesizer.synthesize(..., require_context_plus_evidence=False)`：可选 strict 校验，默认关闭。
2. `validate_synthesis(..., require_context_plus_evidence=False)`：strict 时要求 claim 含被引证据句原文，且至少多 10 个字符；否则以 `missing context+evidence` 拒绝。该检查是子串启发式，不保证新增内容真是上下文。
3. `scripts/render_p3_synthesis.py` 新增 `--require-context-plus-evidence`（仅 LLM 模式），并把 `report_context_plus_evidence_rate` 写进 `summary.json`。
4. `report_context_plus_evidence_rate` 分母只算 `mode="llm"` 的 claim；offline 归因基线不计入，避免把 `The cited evidence indicates that ...` 前缀误当 context。

## 重跑命令

```powershell
$env:PYTHONPATH='D:\ResearchOS\src'
& 'D:\Anaconda\python.exe' 'D:\ResearchOS\scripts\render_p3_synthesis.py' `
  --mode llm --model deepseek-flash --base-url 'https://api.deepseek.com' `
  --api-key-file '<one-line-key-file>' `
  --out 'D:\ResearchOS\reports\p8-closeout-p3-context'
```

加硬约束时追加：

```powershell
  --require-context-plus-evidence
```

## 实际结果（2026-11-25 首次重跑）

| task | claims | context+evidence | fact coverage | source coverage | prompt / completion |
|---|---:|---:|---:|---:|---:|
| aioir_001 | 6 | 0/6 | 0.667 | 0.667 | 1,904 / 3,251 |
| aioir_002 | 6 | 0/6 | 0.667 | 0.667 | 1,725 / 2,700 |
| aioir_003 | 7 | 0/7 | 1.000 | 1.000 | 2,170 / 6,647 |
| aioir_004 | 7 | 0/7 | 1.000 | 1.000 | 1,976 / 5,134 |
| aioir_005 | 8 | 1/8 | 0.333 | 1.000 | 1,707 / 5,226 |
| **合计** | **34** | **1/34（2.9%）** | — | — | **9,482 / 22,958（32,440）** |

- 5/5 `RENDERED`，`rejected=0`，`report_verbatim_rate=0.0`；总 tokens **32,440**，比旧轮 **20,901** 增加约 **55%**。
- 按 2026-09-10 价目、peak/cache-miss 估算约 **$0.030394**；off-peak 约 **$0.015197**，均不是账单。
- **关键观察（人工通读 34 条）**：34 条新 claim 全部以 context 从句开头，例如 “For adverse-weather image restoration on RESIDE-6K…”、“In comparisons on SIDD and DND…”、“Across five benchmark datasets…”。这说明 prompt 在“先写 context”上有效；但模型仍以改写方式复述证据，只有 1/34 保留完整证据句。
- 因此 `report_context_plus_evidence_rate=1/34` 是 **exact evidence reuse 的下界**，不是“context 是否存在”的度量。strict 模式会拒绝约 33/34，不能作为默认；默认继续用鼓励模式。
- 这也意味着下一轮不应继续加大“逐字包含”压力，而应补一个 context 存在性/必要性的 judge 或 rubric，否则会把“有 context 的合法改写”误判为失败。

## Context rubric 复核（2026-11-25）

新增 `scripts/judge_p3_context.py`：从 5 份新报告解析 34 条 claim，复用 `judge_report_support` 的只读 DB 取证据与 excerpt，用独立 prompt 判断三件事：

- `context_quality`：`strong` / `adequate` / `weak` / `none` / `unclear`；
- `grounded`：context 中的 dataset/task/setting/number 是否能在 evidence 或 excerpt 中找到；
- `load_bearing`：去掉 context 后，finding 是否变宽、变歧义或变成不同比较。

该评审**不判断 citation support**；`report_citation_support` 不变。

```powershell
$env:PYTHONPATH='D:\ResearchOS\src;D:\ResearchOS\scripts'
& 'D:\Anaconda\python.exe' 'D:\ResearchOS\scripts\judge_p3_context.py' `
  --stage all --api-key-file '<one-line-key-file>' --expected-count 34
```

| 指标 | 结果 |
|---|---:|
| claim 数 | 34 |
| 有 context 从句 | **34/34（100%）** |
| 可接受（strong+adequate） | **30/34（88.2%）** |
| strong | 15/34（44.1%） |
| adequate | 15/34 |
| weak | 4/34（11.8%） |
| none / unclear | 0 / 0 |
| grounded yes / no | 34 / 0 |
| load-bearing yes / no | 15 / 19 |

- 4 条 weak：`aioir_001:02`（“For the efficiency comparison”只复述 finding）、`aioir_003:06`（“In the weather restoration context”未加 scope）、`aioir_004:07`（“In the tabulated comparison”只指向表格）、`aioir_005:07`（“In a reported efficiency tradeoff”漏掉 fewer diffusion steps 这一 load-bearing 条件）。
- `aioir_004` 的 7 条全部 adequate：context 多为 “In comparisons on SIDD and DND” 等，dataset 已在 finding 内重复，故 grounded 但不 load-bearing。
- judge 调用 1 次：prompt **9,134** / completion **7,519** tokens；产物 `reports/p8-closeout-p3-context/context-review/`（`context_packet.json`、`context_labels.json`、`context_score.json` / `.md`）。
- 结构 QA：所有非空 `context_clause` 都是原 claim 的精确前缀（34/34），没有 judge 自行改写 context 位置。
- **A/B 独立措辞复核（同一 `deepseek-flash`）**：B 用独立 prompt 盲评同一 34 条，结果为 strong 4 / adequate 17 / weak 13 / none 0。A/B quality 原始一致率 **44.1%**（15/34）、Cohen κ **0.1812**、PABAK **-0.1176**；把 strong+adequate 合并为 usable 后一致率 **73.5%**；`grounded` 一致率 **100%**，`load-bearing` 一致率 **64.7%**（A yes 15 / B yes 5）。12 条 load-bearing 分歧中 11 条是 A=yes、B=no，集中在“dataset/task 已在 finding 内重复”的情形，说明 A 对“必要性”偏宽。
- **结论**：稳定的是 **34/34 有 context、34/34 grounded**；不稳定的 是 `load_bearing` 与 strong/adequate 的细分。A 的 **30/34 可接受**只能作为 A-only 描述，B 为 **21/34**；不能把任一遍当 gate。产物 `context_score_b.json` / `.md`、`context_compare.json` / `.md`。12 条 load-bearing 分歧已整理为不带 A/B 标签的人工盲裁表 `context_load_bearing_blind_review.md`，待回填。
- **人工盲裁（2026-11-25，用户完成）**：12 条分歧人工判 **yes 11 / partial 1**（`aioir_003:05` partial：应强调 latent prompt block 是该模型的一部分）。A 与人工完全一致 **10/12**、B 仅 **1/12**；剔除 partial 后二分类 A **10/11**、B **1/11**。**B 的“finding 内重复即不 load-bearing”规则被人工否定，不合并回 A**；A 的宽口径获支持。裁决回填 overlay：34 条中 load-bearing yes **15** / partial **1** / no **18**（假设 22 条一致项维持原标签，描述性）。状态 `HUMAN_ADJUDICATED_DISAGREEMENTS_ONLY`，仍不改 `report_citation_support` / P8 gate。产物 `context_human_labels.json`、`context_human_score.json` / `.md`，工具 `scripts/score_p3_context_human.py`。
- **用户定性判断（生成端方向）**：鼓励 prompt 有效——已无 claim 与证据句完全相同；但多数 context 与证据句区别不大，**未包含全文级信息**（方法归属、图表/章节定位、实验条件）。下一轮生成端改进方向：context 应携带被引句之外的文档级信息，而非重复任务名；是否重跑待确认。

## 生成端 v2（2026-11-25，用户同意后执行）

- **改动**：`RunGraph.evidence_excerpts`（`centered_evidence_excerpt`，900 字符居中窗口，仅 supporting evidence）；payload 每条证据附 `DOCUMENT CONTEXT [id] (section, page)`（600 字符上限），prompt 预算 14k→24k；`SYSTEM_PROMPT` 要求 context 携带被引句之外的文档级信息（方法归属、图表/章节/页码、实验条件），禁止只重复 finding 内任务名；`validate_synthesis` 数字白名单扩到被引证据的 excerpt+section/page 标签，finding 仍限于被引证据。
- **attempt1**：首跑 18 claims、10 条 rejected 全为页码数字误拒（白名单没含位置标签）；修复后重跑，attempt1 存档 `reports/p8-closeout-p3-context-v2-attempt1/`。
- **attempt2（正式 v2）**：5/5 `RENDERED`、**28 claims、0 rejected**、40,035 tokens；exact **4/28（14.3%）**（v1 1/34=2.9%）；逐任务 5/5/7/4/7。critical_fact_coverage **12/15**（v1 11/15）；002/004 source_coverage 降至 1/3（条数减少的覆盖副作用）。
- **A rubric 复核 v2**（1 次调用 7,756 prompt / 16,724 completion）：28/28 有 context；strong **20（71.4%）**、adequate 1、weak 7；可接受 **21/28（75.0%）**；grounded **23/28（82.1%）**；load-bearing **23/28（82.1%）**。对比 v1：strong 44.1%→71.4%、load-bearing 44.1%→82.1%，方向有效。
- **5 条 grounded=no 全 weak**：3 条为**评审输入缺口**（`001:03` p.14、`001:04` Appendix C、`002:01` Section IV-C——生成端给了位置标签，judge packet 只有 title+excerpt）；2 条疑似生成端过度具体化（`001:02` “extended three-degradation”、`005:06` “real-world underwater mixed distortions”），待人工复核。A 的“位置-only 不 load-bearing”口径与 HD-038 人工口径未对齐。
- **边界**：单遍 A、v2 无人工盲标；`DESCRIPTIVE_ONLY`；`report_citation_support` 仍 `NOT_MEASURED`、P8 仍 `PARTIAL`。本轮 tokens 合计 103,654（attempt1 39,139 + attempt2 40,035 + judge 24,480）。对比详见 `reports/p8-closeout-p3-context-v2/context-review/context_v1_v2_compare.md`。
- **下一步候选**：judge packet 补 section/page 元数据后复评 3 条位置类；人工复核 2 条内容性越界；决定位置-only context 的 load-bearing 口径；002/004 source_coverage 下降的取舍。

## 评审输入对齐复评（a2/a3，2026-11-25，HD-040）

- **a2**：packet 补 `section`/`page_label`，prompt 仅改输入字段与 grounded 定义两处（sha `faa70e0a…`）。3 条位置类改判 grounded；新暴露 `001:05` Table 13 窗口缺口（生成端窗口前 350 字符 vs judge 前 250）。
- **a3**：packet 用生成端同一函数 `centered_evidence_excerpt` 重建 excerpt（schema v3；旧 packet 存档 `context_packet_v2window.json`），prompt 与 a2 相同。逐条对 chunk 验证：`001:02`/`005:06` 的争议短语均在生成端窗口内。**v2 的 5 条 grounded=no 全部是评审输入不对称，0 条确认捏造。**
- **a3 结果（v2 当前描述性口径）**：28/28 有 context、28/28 grounded、28/28 可接受、strong **24（85.7%）**、adequate 4、weak **0**、load-bearing **24/28（85.7%）**。4 条 adequate 均为位置/章节-only。
- **一致性**：a/a2 78.6%（κ 0.5307）、a2/a3 85.7%（κ 0.6056）；改判全部可追溯到输入差异。tokens：a2 20,086、a3 13,140，本轮累计 136,880。
- **边界**：a3 grounded=100% 部分构造性成立（生成端限同窗口 + validator 数字白名单）；单模型、无 v2 人工盲标，`DESCRIPTIVE_ONLY`；`report_citation_support` 仍 `NOT_MEASURED`、P8 仍 `PARTIAL`。位置-only 已由 HD-041/042 裁定为 grounded yes / load-bearing no。
- **人工抽检（已回填）**：12 条盲表 `context_v2_spotcheck_blind.md` 已生成——4 条位置-only adequate + 8 条 strong 确定性抽样（每任务第 1 条 strong，再取 001/003/005 第 2 条）；输入与生成端对齐（同窗口 + 位置标签），不显示模型标签。**用户对 12 条统一判 grounded=yes / load-bearing=no**，理由“都是位置/条件说明句，去掉对结论影响极小”（HD-041 先覆盖 4 条位置-only，HD-042 回填全量）。结果：grounded 12/12 一致；load-bearing 仅 4/12 一致；**a3 定向 strong 样本 8/8 被判 no**，`strong` 不能当 gate。状态 `HUMAN_SPOTCHECK_STRONG_LABEL_FAILED`；产物 `context_v2_spotcheck_position_only_score.md`、`context_v2_spotcheck_score.md`。
- **收口决定（HD-043）**：P3 context rubric 停在 **grounded + context_quality 描述**，`load-bearing`/`strong` 不再作为 gate 候选；位置/条件说明句统一判 adequate、不承重。保留可引用事实：a3 28/28 grounded（构造性成立）、人工抽检 12/12 grounded、4 条位置-only 与 a3 4/4 一致；不保留 a3 strong 24/28 / load-bearing 24/28 作为校准或 gate 证据。不再为 load-bearing 跑 API；若重启，须改为“删掉后 finding 明显变宽/失真才算 yes”的新 rubric + 随机样本。`report_citation_support` 仍 `NOT_MEASURED`、P8 仍 `PARTIAL`。
- **补充边界**：人工通读的“34/34 有 context”被 rubric 复现；exact 1/34 确实只是逐字复用下界。单模型评审、无 human calibration，不能替代 citation support 或升级 P8 gate。

## 旧基线（本轮补算）

从旧 `reports/p8-closeout-p3` 的 5 份报告解析出 35 条 LLM claim（报告句 + `_(evidence e_...)` 中的 evidence id，evidence 原文取 round4 DB），用本次同一个 `_contains_context_plus_evidence` 规则回填：**0/35（0.0%）**。这不是支持判定，只说明旧 prompt 的输出没有一条同时包含“完整证据句 + 额外 context”；正好作为新 prompt 的 before 基线。

## 对照口径

| 指标 | 用途 |
|---|---|
| `report_context_plus_evidence_rate` | 新 prompt 的结构命中率；仅 LLM claim，描述性；是逐字复用下界 |
| `context_quality` / `grounded` / `load_bearing` | `judge_p3_context.py` 的独立 rubric；描述 context 是否存在、是否 grounded、是否必要，不判 support |
| `report_claim_count` | 是否因 strict 拒绝而塌缩 |
| `rejected` | 拒绝原因分布；strict 运行重点看 `missing context+evidence` |
| `report_critical_fact_coverage` | exact 口径，保留旧限制 |
| `report_source_coverage` / `report_citation_locatability` | 覆盖与可定位性 |
| `prompt_tokens` / `completion_tokens` | 成本变化 |

旧 `reports/p8-closeout-p3/summary.json` 生成时还没有新指标；若要严格 A/B，需先从旧报告的 claim + evidence 回填 `report_context_plus_evidence_rate`，不能把旧 `report_verbatim_rate=0.0` 当作新口径结果。

## 预注册判读

- **只作描述**：context rate 上升不等于支持率上升；仍要 report-level judge + 人工标签。
- **strict 运行**：若 `rejected` 大量出现 `missing context+evidence`，说明模型改写未复用证据句，strict 不适合作为默认；回退鼓励模式。
- **不替换旧结果**：新输出单独目录，旧 `p8-closeout-p3` 保留为历史基线。
- **不升级 gate**：`report_citation_support` 仍 `NOT_MEASURED` / `SCREENING_ONLY`，除非有独立人工校准。

## 本轮验证

- 定向 `test_report_synthesis.py` **20 passed**（含 v2 DOCUMENT CONTEXT / 位置白名单 / excerpt 窗口 5 条）；`test_p1_human_review.py` **4 passed**；`test_p3_context_review.py` **17 passed**（7 个 A/评分 + 4 个 B/compare + 4 个人工盲裁 + 2 个 a2/a3 profile/位置字段）。
- 全量 pytest **982 passed / 2 skipped / 984 collected**，exit 0，1 条 `fitz` FutureWarning（JUnit `tests=984 failures=0 errors=0 skipped=2`）。
- 离线冒烟 `aioir_001` 确认 `report_context_plus_evidence_rate=null` / `NOT_MEASURED`，说明 offline 归因前缀没有混入 strict 指标。
- `--require-context-plus-evidence` 与 `--mode offline` 组合返回 exit 2，并拒绝执行。

## 运行条件

2026-11-25 首次重跑使用用户提供的一行 key 文件；脚本只读取不打印，key 未写入仓库。产物在 `reports/p8-closeout-p3-context/`，旧 `reports/p8-closeout-p3/` 未替换。strict 模式未在本轮启用；其 33/34 级拒绝风险已由 exact 指标和报告文本确认。

## 2026-11-26 补记：002/004 source_coverage 取舍收口（HD-044）

- 离线取舍分析（`2026-11-26-p3-source-coverage-tradeoff.md`）确认：v2 source_coverage 10/15（v1 13/15）的缺失项均为**表格指针碎片**（TransWeather，002/004 由同一句撑起）、**偏题效率句**（AnyIR FPS，不回答 004 的多尺度问题）或**两版共缺**（uniuir）；critical fact 无损失（11/15→12/15）。
- 机制：v2 prompt 的 context 从句 + distinct finding 规则使模型主动少写（rejected=0、max_claims 未触顶），与 weak 7→0 的改善同源。
- 用户拍板 **接受下降（选项 A）**：不重跑、不加任务级规则、不新增口径指标；v1 的 13/15 含名义覆盖，引用两版数字须注明口径。
- 勘误：v1 critical fact 合计 **11/15**；002 source_coverage 为 **2/3→1/3**（非 3/3→1/3）。交接文档 §4/§7 已修正。
- gate 不变：`report_citation_support` 仍 `NOT_MEASURED`、P8 仍 `PARTIAL`。

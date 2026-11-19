# P8 未测项实测（round4）：哪些有数字，哪些没有

- **日期**：2026-11-17
- **解释器**：`D:\Anaconda\envs\reOS\python.exe`（3.12.15 / pytest 9.1.1）
- **基线**：HEAD `c3db117`，工作树携带 round2/round3 未提交改动；本轮**未 commit**
- **一句话（2026-11-18 P8 收口更新）**：token 记账、conclusion sidecar、P8 种子 method 标注已落地并经独立验证；`citation_support` 已用 `deepseek-flash` 完成全量实测（n=921，strict 92.18%，lenient 94.25%，A/B κ 0.7119，50 对错误证据 50/50），但 **50 条互盲独立校准 agreement 68.0%、κ=0.3025（<0.60）**，只能作筛查；P1b 16 条第三裁决显示 judge A 10/16 vs 子 agent 2/16、16/16 均为片段/表格/证据错配，根因是 **claim 构造**。2026-11-18 的 **round4 真实主流程**又产生 5/5 `COMPLETED`、15 次 LLM 调用、33,525 input / 104,925 output / 138,450 total tokens 和 5 条 `CONCLUSION_BASIS`（5/5 `conclusion_claim_coverage=2/2`，近退化）；P0 artifact 审计显示 921 条 SUPPORTED claim 全部与 evidence 原句相同；`contradiction_recall` 保持 `NOT_ESTIMABLE (no positive real pairs)`；Baseline A/B 两轮结果见 `docs/evaluation/2026-11-17-p8-baseline-ab.md` §8。
- **Baseline A/B 的实测**：`docs/evaluation/2026-11-17-p8-baseline-ab.md` §8；旧 prompt 的 proxy 数字在 §1–§4，已作废。完整结果在 `reports/p8-baseline-full/scorecards.json`。

**本轮仍不宣布"未测项清零"，P8 仍为 PARTIAL**：`citation_support` 已有真实模型标签，但无真人复核、98.59% 的 claim 与 evidence 逐字相同，且 **50 条互盲校准 κ=0.3025 <0.60，只能作筛查**；P1b 显示 16/16 分歧为片段/表格/证据错配，根因在 claim 构造，不是 judge 全面失败。round4 已产生真实 token 与 conclusion basis，但 `conclusion_claim_coverage` 是 2 句聚合近退化指标，原始 `cost_usd=0.0` 是未配价目占位（P2 重算为 `None / NOT_APPLICABLE`），round4 的 `citation_support`/`method_acquisition` 仍 `NOT_MEASURED`；P0 artifact 审计显示 round4 的 memo 是 claim 账本而非报告（1,004 claims / 915,012 字符，921 条 SUPPORTED 全部为 evidence 原句）；`contradiction_recall` 为 `NOT_ESTIMABLE`；Baseline 与 ResearchOS 分母不同，三向对比仍未成立。下文 §2.1–§2.6 保留 2026-11-17 的历史记录，被 2026-11-18 收口结论取代之处已逐节标注。

---

## 1. 六项矩阵

| 项 | 状态 | 实测值 | n | 证据命令 | 能证明什么 | 不能证明什么 | 阻塞原因 |
|---|---|---|---|---|---|---|---|
| `citation_support`（P1 全量） | **MEASURED — SCREENING ONLY（judge calibration failed; root cause claim construction）** | strict **849/921 = 92.18%**；lenient **94.25%**；Wilson 95% CI **[90.27%, 93.75%]**；A/B 一致率 **93.00%**（200 双判），Cohen's κ **0.7119**；50 对错误证据对照 A/B 均 **50/50**；**独立 50 条互盲校准 agreement 68.0%、κ=0.3025，gate <0.60 不通过**；P1b 第三裁决 judge A **10/16=62.5%** vs 子 agent **2/16=12.5%** | 921 条 SUPPORTED claim；200 双判 + 721 单判；1,007 条 SUPPORTS 关系只做 locatability 副表；50 条校准样本；16 条分歧裁决 | `docs/evaluation/citation-support-full/citation_support_full.{json,md}`；`judge_A_labels.json` / `judge_B_labels.json` / `contrast_*_labels.json`；`docs/evaluation/2026-11-18-p8-citation-calibration.md`；`reports/p8-closeout-p8-real/calibration_comparison.json`；`reports/p8-closeout-p8-real/adjudication_comparison.json`；`scripts/run_citation_judge_api.py`；`scripts/aggregate_citation_judgments.py` | 真实 `deepseek-flash` 标签覆盖 921/921，B 覆盖 200/200，50 对对照全检出；strict/lenient/CI/κ 可复算；分母 921 是 supported claim，1,007 关系未进分母 | 无真人复核，标注身份 `model-annotated, annotator model identity unavailable`；`claim_text == evidence_text` **908/921 = 98.59%**，strict 主要是“引文就是被引句”的构造性上限；**judge-vs-subagent κ 只有 0.3025，但 P1b 显示 judge 更接近第三裁决；16/16 分歧是片段/表格/证据错配，根因在 claim 构造，不是 judge 全面判错**；仍不能作主质量指标 | 83 条 UNSUPPORTED 不进 support 分母；1,007 关系只做 locatability；需先清 claim、再做独立真人裁决 |
| `method_acquisition`（域级 40 篇） | **域级 MEASURED**（非 P8 种子） | mc L1 16/20、L2 20/20、L3 0/20、L4 20/20；ir L1 16/20、L2 20/20、L3 0/20、L4 19/20（covered 19/19）；gaps 48 | 40 篇（20+20） | `scripts/method_acquisition_audit.py --labels tests/fixtures/method_acquisition/labels.json`（退出码 0） | 域级 holdout 上 L1/L2/L4 抽到度高、L3 因 `LLM 未启用` 全缺 | **不能**当 P8 六篇种子的 L1–L4 分数：分母与语料都不同；L3 全 0 是配置缺口，不是覆盖实测 | 本行为域级口径；P8 种子标注见下一行（18/18，`PROVISIONAL`，L3 `CONFIG_GATED`） |
| `method_acquisition`（P8 种子） | **MEASURED（PROVISIONAL，模型标注）** | L1/L2/L4 各 **6/6**；cells **18/18**；L3 = `CONFIG_GATED (describer=none)`，不进 present/covered 分母 | 6 篇 × 4 层 = **24** 格；计入分母 **18** 格（L1/L2/L4） | `tests/fixtures/method_acquisition/p8_seed_labels.json`；`scripts/audit_seed_methods.py`；`tests/unit/test_seed_method_audit.py` | 种子 6 篇在 L1/L2/L4 的 present 标注齐全且带 locator；与 40 篇域级标签严格分库、分 `corpus`、分脚本入口，不混算 | L3 覆盖不可测（gated，需另批 LLM 凭据与费用）；标注为 `model-annotated, annotator model identity unavailable`、`PROVISIONAL`，不是 frozen ground truth；单人标注无 κ；18 格统计功效低，只能描述、不做显著性；40 篇域级数字不得搬入本分母 | L3 待 LLM 凭据；若升级为冻结真值需真人/专家标注（见计划 D2） |
| `contradiction_recall`（夹具） | **回归锁 MEASURED**（标签规则派生） | n=26、judged 21、acc 100%；TRUE_CONTRADICTION P=100%、R=100%（TC 正例 4 条，**全部在 constructed**；real 子集 TC=0） | 26 对 | `scripts/evaluate_contradiction.py --json tests/fixtures/contradiction/pairs.json`（退出码 0） | 生产规则与夹具标签一致（回归不破） | **不能**当真实 recall：标签由同一套规则推导，一致≠正确；real 子集无正例 | 夹具标签与实现同源 |
| `contradiction_recall`（real 语料） | **NOT_ESTIMABLE** | 20 篇 image_restoration：assessments 30（SCOPE 18 / COMPLEM 5 / INSUFF 5 / EXPERIM 2 / **TC 0**）；20 篇 agent_in_mc：assessments 0、TC 0 | 20+20 篇 | `scripts/holdout_contradiction_quality.py`（默认 20 篇清单）与 `--ids-file` 另一清单；均退出码 0、纯本地 | 真实语料上系统产出了 30 条评估，但没有一条被判为真矛盾 | recall 无正例分母，precision 无标注可算；**0 条真矛盾不等于"零漏检"** | `NOT_ESTIMABLE (no positive real pairs)` |
| Baseline A/B | **MEASURED（完整 prompt，2 轮）** | run1 A `3/30` unsupported、`27/30` loc、`4/15` comp；B `1/27`、`26/27`、`0/15`。run2 A `1/30`、`29/30`、`3/15`；B `1/28`、`27/28`、`1/15`。两轮合并 A `4/60`、`56/60`、`7/30`；B `2/55`、`53/55`、`1/30` | 5 任务 × 2 variant × 2 轮 = 20 条 | `reports/p8-baseline-full/scorecards.json`、`run1/`、`run2/`；`scripts/run_baseline_api.py` | 20/20 `MEASURED`；A 全语料 5/5 `corpus_share=1.00`，B 12 块 / 9,600 字符 / 任务；旧 proxy 已作废 | 仍不是三向对比：Baseline 与 ResearchOS 的 claim 分母/claim 生成方式不同，不能直接横比；A/B 两轮有非确定性；Baseline 是 `deepseek-v4-pro` 历史结果，后续 `deepseek-flash` 不可直接比较 | 旧 proxy 数字不再引用；完整结果见 `2026-11-17-p8-baseline-ab.md` §8 |
| token 成本 | **MEASURED（round4 真实 run；USD 未配价目）** | 5 个 run、**15** 次 LLM 调用；input **33,525** / output **104,925** / total **138,450** tokens；每 run `llm_token_usage_complete=true`；`cost_usd=0.0` 只是未配 `price_per_million` 的占位 | 定向 `test_token_accounting.py` **10 passed**；round4 真实 run 5/5 `COMPLETED` | `reports/p8-closeout-p8-real/verification.md`、`evidence.json`；`reports/bench-p8-round4/{scorecard.json,bench.db}`；改动链路 `domain/models.py`、`llm/{base,describer,openai_compat}.py`、`orchestration/supervisor.py`、`benchmark/metrics.py` | token 是真实厂商 usage；`llm_calls=0` 仍 `NOT_APPLICABLE`；`cost_usd=0.0` 不是实价，不能读成零成本；USD 仍未测；流式/缺字段响应边界未测 |
| conclusion→claim | **MEASURED（round4 真实 run；近退化）** | 5/5 run `CONCLUSION_BASIS` 事件；`conclusion_claim_coverage` 各 **2/2 = 1.0**；每 run 结论段 2 句聚合计数散文 | 5 个 round4 run | `reports/p8-closeout-p8-real/verification.md`、`evidence.json`；`reports/bench-p8-round4/bench.db`；`reporting/memo.py`、`benchmark/metrics.py`、`orchestration/supervisor.py` | sidecar 已由生命周期写出；memo 字节未变（5 个 round3 memo 掩码 id 后 0 diff）；2/2 是近退化比例，不能当证据级 traceability；结论句是聚合句，"哪条 claim 支撑"本身有解释空间 |
| round4 真实主流程 | **RUN COMPLETED（5/5）** | 5/5 `COMPLETED`；15/15 scorecard `MEASURED`；15 calls / 138,450 total tokens；5 条 `CONCLUSION_BASIS`；9 条 L3 局部拒收（4 unlocatable + 5 rejected），无 run 失败；`citation_support`/`method_acquisition` 仍 `NOT_MEASURED` | 5 个任务 × 3 篇语料 | `reports/p8-closeout-p8-real/verification.md`、`evidence.json`；`reports/bench-p8-round4/` | 真实 run 已落地 token 与 conclusion；仍不能填 round4 citation_support / method scorecard；`cost_usd` 不是实价；P8 仍 PARTIAL |
| `report_citation_support`（P2） | **NOT_MEASURED** | 5/5 `NOT_MEASURED`；报告层没有独立 judge/真人校准；`report_verbatim_rate` 5/5=1.0，报告仍是引文拼贴 | 5 个 report（各 12 条 claim） | `reports/p8-closeout-p2/`、`docs/evaluation/2026-11-18-p8-p2-implementation.md` | 已把 report 与 ledger 分分母；report 指标可手算复核 | 不能把 `report_unsupported_rate=0.0` 读成质量：报告只从 SUPPORTED 里选；不能与 ledger 的 921 条 citation_support 互换 | report-level judge + 30–50 条真人校准（κ≥0.60） |
| P3 report synthesis + report-level judge（真实 LLM） | **LLM RUN 5/5；report-level support SCREENING_ONLY** | 5 次合成调用：6,763 prompt / 14,138 completion / 20,901 tokens；claim 5/7/7/8/8；verbatim 0.0；coverage 0.667/0.667/0.667/1.0/0.333；source 0.667/1.0/1.0/1.0/1.0；0 rejected。35 条 report claim：A 35 supported、B 34 supported+1 partial，raw agreement 0.9714、κ=0.0、PABAK 0.9429；错误证据 A/B 均 35/35 unsupported；独立子 agent 34 supported/1 partial，证据裁决 33 supported/2 partial，strict 0.9429、lenient 1.0 | 5 个 round4 run；8 次 judge/contrast 调用，43,402 prompt / 13,819 completion / 57,221 tokens | `reports/p8-closeout-p3/`、`reports/p8-closeout-p3-offline/`、`docs/evaluation/report-support-full/`、`docs/evaluation/2026-11-18-p8-p3-report-synthesis.md`、`scripts/judge_report_support.py`、`scripts/score_report_support.py`、`scripts/calibrate_report_support.py`、`tests/unit/test_report_support_packet.py` | 已验证“真实模型非逐字综合 + 引用/数字校验 + report 层 metrics + 错误证据对照”链路；错误证据全拒收 | κ=0 属 prevalence 退化；只有模型 judge + 子 agent，不是真人校准；`report_citation_support` 仍不能当主指标；fact coverage exact-phrase 对改写句低估 |

---

## 2. 逐项证据

### 2.1 `citation_support` 全量实测与历史 n=30 抽样

> **2026-11-18 收口标注**：P1 全量已用 `deepseek-flash` 实测：921 条 SUPPORTED claim，A 921/921、B 200/200、50 对错误证据 A/B 均 50/50；strict 92.18%、lenient 94.25%、κ 0.7119。下列 n=30 是早先抽样，仅作历史记录，96.7%/100%/κ=0.00 不得外推到全量。

**样本构造**（我本人固定规则后生成，脚本 `.pytest_tmp_sample/build_sample.py`）：

- 源：`reports/bench-p8-round3/final2-a/bench.db`，5 个 ResearchOS run（`run_484d45633b4a` / `run_e41db3561b85` / `run_ccb5d46857ae` / `run_74465498b8b5` / `run_d6ae771aa9d3`）
- 规则：每任务取"至少 1 条 `SUPPORTS` 证据"的 claim，按 claim id 排序后 `random.Random(20261117).sample(6)`
- 结果：30 条、5 任务各 6 条、30 个不同 claim id
- 字段：task_id、claim_id、claim_text、evidence_text、source_title、section、char_start、char_end、source_local_path、source_excerpt，另加 verdict/reason

**标注**：两个独立平台子 agent，互不可见对方标签与合并文件；每行只见 claim + 被引证据 + 完整 chunk 片段（文件路径仅用于核对引文位置）。标签集 `supported` / `partial` / `unsupported` / `unclear`。

**结果**：

| 标注者 | supported | partial | unsupported | unclear | strict | strict 95% CI（Wilson） | lenient |
|---|---|---|---|---|---|---|---|
| A | 29 | 0 | 0 | 1 | 96.7% | 83.3% – 99.4% | 96.7% |
| B | 30 | 0 | 0 | 0 | 100% | 88.7% – 100% | 100% |
| 合并 60 标签 | 59 | 0 | 0 | 1 | 98.3% | 91.1% – 99.7% | — |

- 原始一致率 **29/30 = 96.7%**；唯一分歧：`aioir_003/c_59678bf1317f`——A 判 `unclear`（图表 OCR 残片），B 判 `supported`。
- **Cohen's κ = 0.00**。必须解释：29/30 一致但 κ 为 0，是因为分歧落在 B 从未使用的 `unclear` 类，期望一致率恰等于观察一致率（prevalence effect）。**κ 在这里不可解释为好/坏，读原始一致率与逐条标签**。JSON 的 `stats.kappa_note` 记了同一说明。
- 标注身份：`model-annotated, annotator model identity unavailable`。**不是人类标注，不声称 kimi3.1pro 或任何具名模型。**

**抽样过程的一次返工（如实记档）**：首版 packet 把 `source_excerpt` 截断到 1600 字符，`aioir_002/c_05ee334bc605` 的末句被截掉，两名标注者都据此判 `partial`；改用完整 chunk（1721 字符）后，两人**只重判该行**，都改判 `supported`。最终标签是完整片段下的结果，事件记在 JSON `annotation.packet_revisions`。

**关键反面证据**：30 条里 **30 条 claim_text 与 evidence_text 逐字相同**（P8 的 claim 就是证据句）。所以 98.3% 说明的是"引文就是被引句"——support 由构造保证，**不能证明 `citation_support` 指标有判别力**。

### 2.2 `method_acquisition`

**域级 40 篇（复跑，退出码 0）**：

```
A=present/domain_size  C=covered/present  covered/20
agent_in_mc|L1        A=20/20  C=16/20   16/20
agent_in_mc|L2        A=20/20  C=20/20   20/20
agent_in_mc|L3        A=20/20  C=0/20    0/20
agent_in_mc|L4        A=20/20  C=20/20   20/20
image_restoration|L1  A=20/20  C=16/20   16/20
image_restoration|L2  A=20/20  C=20/20   20/20
image_restoration|L3  A=20/20  C=0/20    0/20
image_restoration|L4  A=19/20  C=19/19   19/20
gaps: mc/L1 词表未覆盖 4、mc/L3 LLM 未启用 20、ir/L1 词表未覆盖 4、ir/L3 LLM 未启用 20（合计 48）
```

- `labels.json` 共 40 条（image_restoration 20 + agent_in_mc 20），`scripts/method_acquisition_audit.py:55-57` 强制 `len(ids)==40` 且覆盖两域；`tests/fixtures/method_acquisition/ANNOTATION.md:3` 记 160 判定（40×4 层），owner-derived 单侧判读。
- 与 P8 种子交集：P8 是 **5 个任务 / 6 篇本地钉哈希论文**（`benchmarks/tasks/aioir_001..005.json`）；带 arxiv_id 的只有 `2411.07445`、`2504.14249`，与 40 篇标签**只重叠 1 篇（2504.14249）**。
- **P8 种子 L1–L4（2026-11-18 收口更新）**：种子标签已落地 `tests/fixtures/method_acquisition/p8_seed_labels.json`（`corpus=p8_seed_6_papers`，与 40 篇 `labels.json` 严格分开）；审计入口 `scripts/audit_seed_methods.py --labels tests/fixtures/method_acquisition/p8_seed_labels.json`，定向测试 `tests/unit/test_seed_method_audit.py` **7 passed**（T1–T7）。结果：L1/L2/L4 各 6/6，cells **18/18**（分母 18，L3 排除）；L3 = `CONFIG_GATED (describer=none)`，不进 present/covered 分母。标注状态 `PROVISIONAL`，annotator = `model-annotated, annotator model identity unavailable`；不是 frozen ground truth，单人标注无 κ。40 篇数字仍不得搬入种子分母；L3 要变成可测需另批 LLM 凭据与费用。

### 2.3 `contradiction_recall`

**夹具 26 对（复跑，退出码 0）**：

```
overall      n=26  judged=21  correct=21  acc=100.0%
real         n=12  judged=8   correct=8   acc=100.0%
constructed  n=14  judged=13  correct=13  acc=100.0%
TRUE_CONTRADICTION precision=100.0% recall=100.0%
混淆矩阵：TC 期望 4 条 → 4 条判对（全部是 constructed）；real 子集 TC 期望 0
```

- 标签同源证据：`scripts/evaluate_contradiction.py:1-9` 文档串与 `:173-180` 打印的 Note 明说"标签由 cascade 同一套规则派生"；`tests/fixtures/contradiction/ANNOTATION.md:23/27-29/47-59` 记"看着规则标注、一致≠正确"；`tests/unit/test_fixture_consistency.py:33-41` 直接断言声明方向等于 `_direction()` 规则产出。
- 结论：**规则派生回归锁**，只证明"改动没破坏既有判定"，不证明真实文本上的判别力；`real` 子集 TRUE_CONTRADICTION 正例 **0**，100% recall 没有分母。

**real 语料（holdout 脚本，纯本地，退出码 0）**：

- `.holdout_cache` 有 40 个 html（47 条目，7 个非 html）；`holdout_contradiction_quality.py:7` 文档串 "No network access"，`load_html`（`documents/html.py:151-160`）只读本地文件。
- 默认 20 篇 image_restoration：papers 20、chunks 13,871、evidence 4,814、claims 1,173（supported 1,075）、pairs evaluated 1,049、**assessments 30**（SCOPE 18 / COMPLEM 5 / INSUFF 5 / EXPERIM 2 / **TC 0**）。
- 另一清单 20 篇 agent_in_mc：papers 20、claims 1,403（supported 1,115）、**assessments 0**、TC 0。
- 脚本只输出类型计数，不计算 precision/recall；真实语料没有冻结矛盾标注。
- 结论：**`NOT_ESTIMABLE (no positive real pairs)`**。0 条 TC 既不能算 recall，也不能读成"系统没错判"。

### 2.4 Baseline A/B

**真实两轮（round5 final，完整 prompt；2026-11-17）**：

- 模型：`deepseek-v4-pro`；base URL `https://api.deepseek.com`；OpenAI 兼容 `/chat/completions`，`temperature=0`，JSON mode。
- 入口：`D:\ResearchOS\scripts\run_baseline_api.py`（`src/research_os/benchmark/baseline_runner.py`）；先跑 `--task aioir_001 --variant baseline_a` 冒烟，再 `--runs 2 --out reports\p8-baseline-full`。
- A 为全语料（5/5 `corpus_share=1.00`、无截断）；B 为 chunk 级检索（12 块 / 9,600 字符 / 任务、3/3 来源）。
- 结果（`reports/p8-baseline-full/scorecards.json`；20/20 `MEASURED`）：

| 运行 | variant | claims | unsupported | locatability | completeness | traceability |
|---|---|---:|---:|---:|---:|---:|
| run1 | `baseline_a` | 30 | 3/30 = 10.0% | 27/30 = 90.0% | 4/15 = 26.7% | 27/30 |
| run1 | `baseline_b` | 27 | 1/27 = 3.7% | 26/27 = 96.3% | 0/15 = 0.0% | 26/27 |
| run2 | `baseline_a` | 30 | 1/30 = 3.3% | 29/30 = 96.7% | 3/15 = 20.0% | 29/30 |
| run2 | `baseline_b` | 28 | 1/28 = 3.6% | 27/28 = 96.4% | 1/15 = 6.7% | 27/28 |
| 合并 | A | 60 | 4/60 = 6.7% | 56/60 = 93.3% | 7/30 = 23.3% | 56/60 |
| 合并 | B | 55 | 2/55 = 3.6% | 53/55 = 96.4% | 1/30 = 3.3% | 53/55 |

- **A 的 completeness 高于 B**（4/15、3/15 vs 0/15、1/15）：全语料让 A 覆盖更多 critical fact；B 的 locatability 略高，但 12 个题目词元窗口不等于更好的检索，不能据此说 B 更强。
- 两轮仍有非确定性：A claims 稳定 30，但 unsupported 3→1、completeness 4→3；B claims 27→28、completeness 0→1。`temperature=0` 不保证逐任务一致。
- Baseline scorecard 的 `citation_support` 仍 `NOT_MEASURED`（ResearchOS 全量 921 条的实测是另一份产物，不能回填 Baseline 格）；`locatability/traceability` 只是引文出现在指定来源，不是证据支持主张。
- 与 ResearchOS 不可直接横比：ResearchOS 有 1,004 条抽取式 claim、15/15 facts、1007/1007 locatability；Baseline 只有 27–30 条 claim。

**旧 proxy（历史，不得作为 Baseline 分数）**：

- 旧入口是 `reports/p8-baseline/run_baseline_api.py`；A 每篇只取前 1,200 字符（3 篇 3,600，占全语料 1.67%–2.02%），B 用 `build_rag_control(top_k=8)` 的 8 条抽取句（concat 0.84%–1.49%）。
- 旧结果：run1 A `6/25`/`19/25`、B `0/25`/`25/25`；run2 A `5/26`/`21/26`、B `0/25`/`25/25`；两次 completeness 均 `1/15`。**这些数字作废，不再引用。**

**round5 prompt 修复与验收**：

- A 改为全语料：`BASELINE_A_BUDGET_CHARS=1_000_000`，5/5 任务 `corpus_share=1.00`、`truncated_sources=[]`（逐任务 179k–217k 字符全部进 prompt，prompt 比正文多约 900–1,000 字符的标题/问题/指令）。
- B 改为 chunk 级：`chunk_chars=800 / stride=400`，问题词元重叠打分，每任务 **12 块 / 9,600 字符**，块偏移可在归一化正文复核，3/3 来源覆盖；不再调用 `controls.build_rag_control`。
- 新增 `src/research_os/benchmark/baseline_runner.py` + `scripts/run_baseline_api.py`；无 key 不发请求、退出码 3；落盘无 key。
- 验收：红 12/12 → 绿 12/12；全量 **623 passed / 2 skipped**；变异反证 3+1 红；mock 端到端 10/10 `MEASURED`（**plumbing，不是分数**）。
- 修复后真实两轮已跑，结果见上表；证据：`reports/p8-baseline-full/scorecards.json`、`reports/p8-baseline-full-mock/prompt_audit.json`、`docs/superpowers/plans/2026-11-17-p8-baseline-full.md`。

**原先“无凭据”探针（保留为方法边界，不再代表当前状态）**：

- 环境曾无 `RESEARCHOS_LLM_PROVIDER`、无 `.env`、无 OpenAI/DeepSeek key；`llm/factory.py:16-37` 无 key 直接 `ValueError`；`benchmark/baselines.py:229-244` 无录制报告时返回 `NOT_MEASURED`。
- 探针 `aioir_001` 在未传 key 时 `baseline_a` / `baseline_b` 均为 `NOT_MEASURED`，note=`no recorded baseline report and no LLM credential; nothing was run`，metrics/cost 为空。
- 这段只证明“无凭据时不伪造基线数字”的防线；当前已有完整 prompt 的两轮真实结果（见上表），但它仍不等于三向对比完成。

### 2.5 token 成本

- `src/research_os/domain/models.py:305-316` `ResearchBudget` 字段：`max_llm_calls, max_search_calls, max_sources_discovered, max_sources_deep_read, max_cost_usd, llm_calls, search_calls, sources_discovered, sources_deep_read, cost_usd`——**无任何 token 字段**。
- `src/research_os/llm/openai_compat.py:71` 读 `response.json().get("usage")`，但 `:74-84 _cost()` 只把 usage 折算成 USD；`:25` `price_per_million=None` 时 `last_cost_usd` 保持 `None`。`llm/base.py:66-77` 的 `DescriptionAttempt` 只有 `response/cost_usd/error`，token 数不落库。
- `src/research_os/benchmark/metrics.py:576-585`：两项 token 指标固定 `value=None, status=NOT_MEASURED`，note 原文 "ResearchBudget has no token counters; the client does not return usage"（措辞略强：client 内部读过 usage 用于算钱，但**没有把 token 数持久化**）。
- **`llm_calls=0` 的边界**：`supervisor.py:585` 只有 `self._describer is not None` 才进 L3，`runner.py:65` 构造 `Supervisor(session)` 未传 describer → 0 表示"未装配、未调用"，不是"测得 0 token"。
- 结论（2026-11-17 旧口径）：**`NOT_MEASURED (no token counters / no provider usage)`**，不给 USD 估算。

**2026-11-18 收口更新（P3，独立验证见 `reports/p8-closeout-p3/verification.md`）**：

- 记账链路已落地：`ResearchBudget` 增 `llm_input_tokens / llm_output_tokens / llm_token_usage_complete`（默认 `None`，零 DDL，`runs` 仍 6 列、`budget` JSON）；`DescriptionAttempt` 增 `prompt_tokens / completion_tokens`；provider 解析 usage → describer 搬运 → supervisor 非 None 才累加并持久化。
- 三态语义（独立脚本复算一致）：`llm_calls=0` → `NOT_APPLICABLE`/None；`>0` 且任一 token 为 None → `NOT_MEASURED`/None；双值齐全 → `MEASURED`（示例 12/5，total 17）。`complete` 标志位驱动：混合 usage 保留数字但标 `False` → 三项 `NOT_MEASURED`；旧行 `complete=None` 回退两值判定。
- 验证：定向 `test_token_accounting.py` **10 passed**；变异 A（删 supervisor 透传）、B（provider prompt 恒 None）、C（回退 describer）、D（complete 恒 True）、E（失败分支不透传）均杀红；变异 F（删 `openai_compat.py` 开头三行 `last_cost_usd/last_prompt_tokens/last_completion_tokens` 重置）由 **T10** `test_early_http_failure_after_success_does_not_leak_usage` 杀红：首次 200 + usage 120/30，第二次 HTTP 500 早失败，断言失败 attempt 的 prompt/completion/cost 均为 None；副本删掉开头重置后第二次调用泄漏首次的 120/30，该条红 `assert 120 is None`。
- **边界（未证明）**：真实厂商 usage 形状仅由 MockTransport 覆盖，未在线验证；P8 现有 local run `llm_calls=0` 是 `NOT_APPLICABLE`，不是 0 token；USD 在 `price_per_million` 未配置时仍 `NOT_MEASURED`，不做估算；流式响应无 usage 的边界未测。真实 input/output/total 计数要等真实 LLM 重跑。

### 2.6 conclusion→claim

- `src/research_os/reporting/memo.py:798-819`：Executive Conclusion 只有 `len(claims)/len(sources)/read/len(evidence)/len(supported)/len(unsupported)` 拼成的计数散文，**段落内不出现任何 claim.id**；claim 级身份从 `:827` 起在 Key Findings 按 `claim.text` 渲染。
- `src/research_os/benchmark/metrics.py:660-689` `traceability`：只检查 SUPPORTED claim 至少一条 evidence 命中 `passed_evidence_ids`，即 **claim→evidence→chunk→source**；`:683-687` 的 note 自己写明 conclusion→claim 一跳未测。
- 结论（2026-11-17 旧口径）：**`NOT_MEASURED (conclusion sentences carry no claim id)`**。921/921 是 claim 层追溯率，不是结论链追溯率。

**2026-11-18 收口更新（P4，独立验证见 `reports/p8-closeout-p4/verification.md`）**：

- 路径选 **sidecar（方案 A），不改 memo 字节**：`collect_conclusion_basis(graph)` 把每条结论句映射到其支撑的 SUPPORTED claim id 列表；`record_conclusion_basis(session, run_id, graph)` 在 supervisor `_synthesize` 收尾阶段写 `CONCLUSION_BASIS` 事件（复用既有 `payload` JSON 列，`events` 表仍 7 列、零 DDL）；新指标 `conclusion_claim_coverage`，分母 = 结论句数，分子 = 至少 1 条存在且 SUPPORTED claim id 的句数。
- memo 不变性：5 个 round3 memo 掩码 id 后逐行 **0 diff**；`render_memo` 函数体与 HEAD 逐字符相等（AST 比对 4,679 字符相等）；结论段无 `c_` id、无 `CONCLUSION_BASIS` 泄漏。
- 三态与可复算：定向 `test_conclusion_basis.py` **7 passed**（T1–T7，T7 `test_supervisor_lifecycle_writes_conclusion_basis_event` 为 supervisor 生命周期 wired 用例）；无事件 → `NOT_MEASURED`/None；有事件夹具 → `MEASURED 2/2 = 1.0`，scorecard 卡片 `numerator=2 / denominator=2 / value=1.0`，值等于分子/分母。变异 A（删收尾调用）杀 T7；变异 B（claim_ids 混入 unsupported）杀 T1/T2；变异 C（无事件伪造 MEASURED/1.0）杀 T4/T6。
- **边界（未证明）**：现有 round3 五个 run 是 sidecar 落地前生成的，无 basis 事件，指标在这些真实历史 run 上仍 `NOT_MEASURED`；夹具里的 2/2 是 plumbing 证据，不是真实 P8 报告的覆盖率；结论句聚合，"哪条 claim 支撑"有解释空间。run 级 coverage 数字要等真实重跑。

---

## 3. 与既有报告的关系

- 本轮在原报告之后补了 Baseline A/B 小节（§2.4 上表与 `2026-11-17-p8-baseline-ab.md`），并同步了 `2026-11-17-p8-benchmark.md` 的 §1/§7 Baseline 状态；**没有**改 `reports/bench-p8*` 的三个既有验收目录，也没有改 ResearchOS 的 15/15、0/110、1007/1007 等既有数字。
- 矩阵中 `citation_support` 一行已从 `PACKET READY` 更新为 `MEASURED (deepseek-flash, n=921, strict 92.18%, lenient 94.25%, κ 0.7119, 50/50 contrast)`；token 与 conclusion 已由 **round4 真实 run** 产生（15 calls / 138,450 total tokens；5/5 `CONCLUSION_BASIS`，2/2 近退化）；Baseline A/B 一行是 external 两轮实测（`deepseek-v4-pro` 历史）；`method_acquisition` 种子为 `MEASURED (PROVISIONAL, 18/18, L3 CONFIG_GATED)`；`contradiction_recall` 仍 `NOT_ESTIMABLE`。本轮把各项"为什么到此为止"落成了可复核的命令、路径与独立验证报告。
- 仓库实测是 **5 个任务 / 6 篇种子论文**（不是 6 个任务）；任务文件的 `expected_contradictions` 合计为 0，这也是 `contradiction_recall` 在 P8 侧没有正例的结构性原因。

## 4. 仓库状态与复现

- 本轮新增外部 Baseline 实测：`reports/p8-baseline/`（run2）、`reports/p8-baseline-run1/`（run1）、`reports/api-smoke/`（1 篇 API smoke）、`docs/evaluation/2026-11-17-p8-baseline-ab.md`；一次性 runner 在 `reports/p8-baseline/run_baseline_api.py`，**未 commit**。凭据未落盘。
- 全量测试（reOS 3.12.15 / pytest 9.1.1，默认 addopts）：`611 passed, 2 skipped, 1 warning in 38.75s`，退出码 0——与 round3 一致，本轮未动 `src/`、`tests/`。
- 工作树：新增 Baseline 报告/scorecards/runner 与 citation 抽样 JSON/MD；其余改动均为 round2/round3 未提交内容；HEAD 仍 `c3db117`，**未 commit**。

```powershell
cd D:\ResearchOS
& D:\Anaconda\envs\reOS\python.exe scripts\method_acquisition_audit.py --labels tests\fixtures\method_acquisition\labels.json
& D:\Anaconda\envs\reOS\python.exe scripts\evaluate_contradiction.py --json tests\fixtures\contradiction\pairs.json
& D:\Anaconda\envs\reOS\python.exe scripts\holdout_contradiction_quality.py
```

抽样与统计：`docs/evaluation/2026-11-17-p8-citation-support-sample.{json,md}`；原始 stdout 与探针记录在 `.pytest_tmp_sample/`（gitignore，不入库）。

**2026-11-18 收口补充**：

```powershell
cd D:\ResearchOS
& D:\Anaconda\envs\reOS\python.exe scripts\audit_seed_methods.py --labels tests\fixtures\method_acquisition\p8_seed_labels.json
& D:\Anaconda\envs\reOS\python.exe -m pytest tests\unit\test_token_accounting.py
& D:\Anaconda\envs\reOS\python.exe -m pytest tests\unit\test_conclusion_basis.py
& D:\Anaconda\envs\reOS\python.exe scripts\eval_baseline_b_retrieval.py --tasks benchmarks\tasks --out <workspace>\p8-b-retrieval.json
```

- P3/P4/P6 独立验证报告：`reports/p8-closeout-p3/verification.md`、`reports/p8-closeout-p4/verification.md`、`reports/p8-closeout-p6/verification.md`（含 `attribution_deep.json`）。
- 本轮文档同步未改 `src/`、`tests/`、`scripts/` 与任何 `reports/bench-p8*`、`reports/p8-baseline*` 基线目录；HEAD 仍 `c3db117`，**未 commit**；真实 API 调用待用户执行。


# ResearchOS

可度量、可追溯的技术/科研研究系统：每个重要结论都能追溯到
`结论 → 主张 → 证据 → 权威来源位置`。

> **reliability · measurability · traceability 优先于 autonomy**

## 状态

- Week 1 ✅ P0 Foundation + P1 First Vertical Slice
- Week 2 ✅ P2 Source Discovery & Verification（候选 → 规范化 → 版本合并 → canonical work → 核验）
- Week 2 ✅ P3 Evidence Quality（PDF/Markdown/README/HTML → 分块落库 → 精确偏移证据 → 定量证据）
- Week 3 ✅ P4 Claim Synthesis（块级 scope 继承 → identity 键 → 按身份合并 → 支撑性标记）
- Week 3 ✅ P5 Contradiction（四值方向 → 四类条件与章节继承 → 候选配对 → 级联判定 → run 作用域落库）
- P1 全文 citation_support 审验：175 条官方分数 A_v6 **167/175（95.4%）** / A_v2 **164/175（93.7%）**；16 条改判人工回填 **14/16 一致**；30 条单审阅者盲标用户全判 `supported`，A_v6 exact **26/30（86.7%）**、PABAK 0.733；剩余 3 条硬例人工裁决（HD-045）：**A_v6 假支持 2/3 被证伪**（H01 unsupported / H02 partial / H03 supported），13 条硬例全部裁过、累计 50/175 人工审验；P1 收口在 `SCREENING_FULLTEXT_ONLY`，`report_citation_support` 仍 `NOT_MEASURED`（边界见 P8 段）
- P3c v3.6 边界治理（2026-11-29）：v3.5 gold 39/13/28；30 条复现探针 **19/30、κ 0.4608**，3 条实体错误（HB-036/043/054）；任务定义纠正为 **`claim = evidence + context`**，AI 标注必须先读完整论文；13 条人工 context 裁决 **U7/P4/S2**（含 6 条 owner 采纳 AI overwrite，非纯盲标）；`v3.6-final` 规则/SOP 已落盘；13 条验证在 60% 收口、30 条重跑未启动。P8/P1 状态不变。
- 测试（PDF 表格行 schema 前基线）：`pytest` **1168 passed / 25 skipped / 2 xfailed，exit 0**（2026-12-07 本机全量；25 个 skip = 22 条依赖 gitignored `reports/` 产物的用例（缺产物时 skip，原因带路径）+ 1 条 `data/` 语料缺失 + 2 条 opt-in 真实网络测试；无 `data/` 的新克隆会再 skip 8 条 Baseline B retrieval 用例；2 个 xfail 是已知不重渲染的 P3c 冻结用例。此前这 22 条以 `FileNotFoundError` 常红，回归信号被噪声盖住，见 `docs/evaluation/2026-12-06-test-hygiene-and-ci.md`；仓库同时加了 `.github/workflows/pytest.yml`）；PDF 表格行与具名报告对照修复后的全量结果为 **1190 passed / 25 skipped / 2 xfailed，exit 0**。按负责人确认的单份 A1 口径完成 MVP-1 项目验收；P8 效果评测另列，详见 [MVP-1 收口单](docs/evaluation/2026-12-07-mvp1-release-gate.md)。
- MVP-1 §36 完成核对（2026-12-06）：规范命令 live run `run_eb1d2de9aff9`，`scripts/mvp1_acceptance.py` **12/12** 机械项通过；备忘录可交付 PASS，效果结论仍 `NOT_MEASURED`（citation_support / contradiction_recall）。随后 5/5 全文补证 run `run_5d5a25522b97`（718 claims / 697 supported、1,990 evidence），再扩 3 篇至 8/8 的 `run_4e5c90b987d2`（1,080 claims / 1,050 supported、3,084 evidence、81 判定、0 假实验冲突），均 12/12，见 `docs/evaluation/2026-12-06-mvp1-completion.md`
- 数值卫生与表格隔离（2026-12-07）：本地缓存 8/8 复跑 `run_adc2b5b5ce02` 先做数值硬约束（15 条不可能值 → 0）；再以 `looks_like_table_dump` 把 19 个 PDF 整表文本隔离为 TABLE evidence，复跑 `run_a6a8be909fc0` 得 **1,062 claims / 1,032 supported**、72 判定、表格 evidence claim 0、仍 0 EXPERIMENTAL；跨来源配对为 0，`contradiction_recall` 维持 `NOT_MEASURED`；表格型 claim 的原始页面截图包见 `reports/mvp1-flowtest-15-hygiene-local/table-screenshot-review.html`，复核见 `docs/evaluation/2026-12-06-mvp1-eight-source-audit.md`
- PDF 表格行 schema（2026-12-07）：`pymupdf4llm` 的页级 markdown + 保守解析器只在“一个方法列 + 每列一个指标 + 行值与列数对齐”时产出 `TableRow`；8/8 复跑 `run_d8cd44eb896a` 解析 Uformer Table 1/2/8 共 **22 行 / 116 条 table facts**，claims 仍 **1,062 / 1,032**、72 判定、0 EXP、memo 67,812、验收 12/12。ClusIR Table 3 这类“逐列最优方法”的排行榜、转置表、跨行合并表头均标为 unparsed，不猜行；表格行仍只进 evidence/facts，不生成 prose claim；交接见 `docs/handover/2026-12-07-pdf-table-row-schema.md`
- PDF 表格证据几何与备忘录护栏（2026-12-08）：`pdf_tables.py` 增加合并表头与跨列数据集、显式噪声条件、相对误差和“逐列最优”排行榜的几何绑定，无唯一证据时保留漏报；备忘录补复合百分比、定向协议与来源分歧的表达，并新增 `publication_corrections`。全量 `pytest` **1373 passed / 25 skipped / 2 xfailed，exit 0**（1,400 条收集，2026-12-08 本机）。首次正式新论文转移 **12/36**（Mao 12/12、Kim 0/12、Wang 0/12），**不升 PASS**，结论是先做几何列绑定、再换新源复验。P8 仍 PARTIAL，`citation_support` / `contradiction_recall` 未测量；约束见 [PDF 表格证据契约](docs/research/pdf-table-evidence-contract.md)
- 原表截图简报（2026-12-08，opt-in）：`brief --table-screenshots MANIFEST.json` 只渲染已复核的表格裁切，按 PNG hash 与 PDF 原文重新生成，不解析文字、不补数值；开发回放 V4 裁切 12/12，独立新页 3/3，跨页续表双页输出（手工实验，未进生产），无边框合成 2/2 + 陷阱 4/4 弃判，AnyIR 官方 HTML 8/8（单篇开发回放，非泛化）。默认简报与账本不变，P8 状态不变；用法见 [截图简报](docs/research/table-screenshot-brief.md)
- 表格视觉证据来源契约（2026-12-08）：新增 `table_manifest.py`，把 PDF 页裁切与作者 HTML 截图统一到一份带 `source_kind` / `authority` / `document_sha256` / `dom_id` / `viewport` 的清单，并写死“claim 定位 PDF 时 HTML 只能作 secondary、secondary 不得带 cells、一 claim 只能一个 primary”。AnyIR 8 张 HTML 表已绑定 v2 本地快照（sha256 `853c675b…`）重建清单并通过校验；独立 Uformer 试跑 10/10 抓取，但 `file://` 单文件快照因缺 CSS 全部重叠、在线渲染才正常，数值一致率未测。P8 仍 PARTIAL；契约见 [表格视觉证据契约](docs/research/table-visual-evidence-contract.md)
- P8 表格视觉证据验收（2026-12-09）：**CONDITIONAL，不升 PASS**。契约/校验器/PDF 重渲染/AnyIR 溯源/生产简报集成通过；**23/23 人工目视 reviewed（`human_visual_table`）、21/21 primary 已绑定 claim**，三份 `*.reviewed.json` 的生产简报门已清除（不再报 `Primary cards need claim_id`）。P8 仍 `PARTIAL`：人工目视不是 OCR 逐格机器 diff，`citation_support` / `contradiction_recall` 未测量；自动定位 1/3、解析器 0/3。全量 `pytest` 此前 **1396 passed / 25 skipped / 2 xfailed，exit 0**，本轮表格定向 23 passed。记录见 [验收](docs/evaluation/2026-12-09-p8-table-visual-acceptance.md)，绑定见 [claim 记录](reports/p8-2026-12-07-blind-v1/review-packet/claim-binding-proposal.md)，门探针见 [gate-probe](reports/p8-2026-12-07-blind-v1/review-packet/gate-probe/report.md)
- 代码审查：`docs/evaluation/2026-11-13-p5-review.md`（6 项已修，5 类未偿项列为待办）
- 权威计划：`ResearchOS-Implementation-Plan.md`（v1.1）
- 架构快照：`architect.md` · 人类决策：`human_decision.md` · 设计与计划：`docs/superpowers/`

## 环境

conda 环境 `reOS`（Python 3.12）：

```powershell
conda activate reOS
python -m pip install -e .   # 已安装 research-os 0.1.0
```

## 快速开始

### 源发现（P2，实时数据）

```powershell
python -m research_os.cli discover --question "你的研究问题" --limit 10
python -m research_os.cli sources RUN_ID
```

默认依次使用 arXiv / Crossref / OpenAlex（顺序循环，不是并发）；`RESEARCHOS_SEARCH_PROVIDERS` 可改顺序或只开部分。
`--fixture tests/fixtures/source_candidates` 用录制候选离线复现。

### 一条命令：问题 → 检索 → 读全文 → memo + brief（MVP-1）

```powershell
python -m research_os.cli run --question "你的研究问题"
```

不给 `--source` 时默认走实时检索链（`--live` 仍可显式写，行为不变），这条命令就是 §36 的单命令入口。
`--source` 改用本地文档；两者互斥（本地文件会为同一篇论文再建一个 work，把刚核验的身份作废）。
实时链需要联网与搜索 provider，没配 provider 会在建 run 之前直接拒绝。
中文问题不会去猜英文检索词：provider 查询只接受 ASCII 关键词，纯中文的实时检索会直接拒绝，
请用 `--query "english keywords"` 提供检索词，或改用 `--source` 读本地论文。
`--max-sources` 缺省取 `RESEARCHOS_MAX_SOURCES_DEEP_READ`（默认 20），实际上限是本次 run 的剩余额度；
显式给 `0` 表示一篇都不读。`--max-candidates` 限制本次 discovery **总共**保留多少候选
（不是每个 provider 每句查询的页大小），缺省取 run 预算。

一篇论文的 v1 与 v3 是同一个 work 的两个版本，各自保留版本号、地址与快照；读全文时默认只读
最新可读的那一版，避免同一篇论文既占两次额度、又在证据里投两票。

`run` 会同时写两份文件：`RUN_ID.md` 是完整 claim/evidence 账本，`RUN_ID.brief.md` 是
按报告预算选出的可读简报（结论、3–8 个 finding、每条 claim/evidence/source location）。
`report` 打印前者，`brief` 打印后者。

跑完可以用 §36 验收脚本逐项核对（不判语义支持，只核对产物与证据定位）：

```powershell
$env:PYTHONPATH='src'
python scripts/mvp1_acceptance.py --db reports/mvp1-final/live.db
```

2026-12-06 的规范命令实跑与五题指标见 `docs/evaluation/2026-12-06-mvp1-completion.md`：
12/12 机械项通过，`citation_support` 与 `contradiction_recall` 仍显式 `NOT_MEASURED`。

取全文只支持可标识定位的 PDF：arXiv id 或显式 `.pdf` URL。所以排序把**可读的版本排在前面**
（有 arXiv 的先于只有 DOI 落地页的），否则上限一开就全落在读不到的官方版本上。
一篇都读不到时仍会写出 memo（说明每篇失败的原因），但退出码非零。

### 垂直切片（P1/P3，本地文档）

```powershell
python -m research_os.cli run --question "你的研究问题" --source 本地论文.pdf
python -m research_os.cli status RUN_ID
python -m research_os.cli claims RUN_ID
python -m research_os.cli report RUN_ID
python -m research_os.cli brief RUN_ID
python -m research_os.cli inspect-claim RUN_ID CLAIM_ID
python -m research_os.cli inspect-conclusion RUN_ID
```

`--source` 支持 `.pdf` / `.md` / `.markdown` / `.txt` / `.html` / `.htm` 与 `README*`。
HTML 走结构抽取（跳过 script/style/nav/footer/header/aside/form，优先 `<main>`/`<article>`），
所以抓下来的论文页不会把站内导航文案当成证据。

`inspect-claim` 会打印每条证据的精确位置（`page · section · chars a-b`）与 `content_hash`，
可以拿 `chunk.text[char_start:char_end]` 逐字核对——这是"可追溯"的验收动作。
`inspect-conclusion` 从 `CONCLUSION_BASIS` 事件出发，把结论句映射到 claim，再展开
claim → evidence → source version → location 的完整链。

### P8 基准（离线，5 个 AIOIR 任务）

先体检语料：

```powershell
python -m research_os.cli corpus --strict
```

语料是第三方 PDF/HTML（21 个文件、405.9 MB），按设计不入库；每个任务用 `sha256` 钉住它允许使用的文件，`corpus` 逐任务报告缺失/哈希不符，`--json` 可导出清单用于迁移。CI 没有这份语料，带文件的用例会 skip，但哈希钉住与任务结构的契约用例仍会跑。详见 `docs/corpus.md`。

```powershell
python -m research_os.cli bench --tasks benchmarks/tasks `
  --task aioir_001 --task aioir_002 --task aioir_003 --task aioir_004 --task aioir_005 `
  --out reports/bench --controls
```

`benchmarks/tasks` 目录里共有 20 个任务；上面的五个 `--task` 显式选中核心五任务，避免把扩展任务计入五任务历史口径的分母。

默认 `local` 模式：任务文件直接指定语料（`sha256` 钉住），每个任务跑一次
`run_vertical_slice`，输出 `scorecard.json` / `scorecard.md` 与各任务 memo。
`--controls` 追加两条**确定性抽取式对照**（`concat` / `rag`），它们不是 Baseline A/B：
没有 LLM 改写，`unsupported_claim_rate` 与 `citation_locatability` 由构造恒为 0 / 100%
（对照的 locatability 是“句子就是它自己”的假设，没有做偏移检查）。
scorecard 顶部固定声明“三向对比未成立”：Baseline A/B 已用完整 prompt 跑两轮，但 Baseline 与 ResearchOS 的 claim 分母不同，且 Baseline 是 `deepseek-v4-pro` 历史结果，后续统一 `deepseek-flash`，跨模型不可直接比较。
`citation_support` 已用 `deepseek-flash` 实测 921 条 SUPPORTED claim：strict 92.18%（849/921）、lenient 94.25%、A/B 一致率 93.00%、κ 0.7119、50 对错误证据 50/50；`claim_text == evidence_text` 908/921（98.59%），所以这是“引文与被引句一致”的构造性上限，不是科学真值。**2026-11-18 的 50 条互盲独立校准 agreement 68.0%、κ=0.3025（<0.60），因此该判官结果只能作筛查，不能作主质量指标；P1b 16 条第三裁决显示 judge A 10/16 vs 子 agent 2/16、16/16 均为片段/表格/证据错配，低 κ 根因是 claim 构造，不是 judge 全面判错；详见 `docs/evaluation/2026-11-18-p8-citation-calibration.md`。**83 条 UNSUPPORTED 只作全 claim 边界，不混入 support 分母。

2026-11-18 另用 `deepseek-flash` 跑了 round4 真实主流程：5/5 run `COMPLETED`，15 次 LLM 调用，33,525 input / 104,925 output / 138,450 total tokens，5 条 `CONCLUSION_BASIS`。round4 scorecard 的 `citation_support` / `method_acquisition` 仍 `NOT_MEASURED`；原始 `cost_usd=0.0` 是未配价目占位，P2 重算已改为 `None / NOT_APPLICABLE`；**2026-11-22 已按官方 DeepSeek 价目重算为 `$0.067984`（list-price 估算，off-peak/cache-miss，非账单）**。证据在 `reports/p8-closeout-p8-real/verification.md`、`reports/bench-p8-round4/`、`reports/p8-closeout-cost/` 与 `reports/p8-closeout-p2/`。
P2 已实现 `ClaimLedger` / `ResearchReport` 分离：round4 的 217/182/243/180/182 条 ledger claims 被压到 12 条 report claims；`report_verbatim_rate` 5/5 为 1.0，说明当前 report 仍是“引文拼贴”，`report_citation_support` 5/5 `NOT_MEASURED`。见 `docs/evaluation/2026-11-18-p8-p2-implementation.md`。
P3 已实现 report synthesis 层与严格引用/数字校验；真实 `deepseek-flash` 已在 round4 5/5 跑通（5 次调用、6,763 prompt / 14,138 completion / 20,901 total tokens、0 rejected、`report_verbatim_rate=0.0`）。35 条真实 report claim 的判官口径轨迹：baseline A 35/0、κ=0.0 → strict A 31/4、κ=0.6392（误杀 `003:05`/`003:07`）→ V2 A 33/2、κ=1.0000；B baseline 34/1、κ=0.6535；错误证据 A/B 均 35/35 unsupported。对真人标签（n=35，33 supported/2 partial，历史口径）：consensus=min(κA,κB)=0.6535，gate=`MEASURED_CANDIDATE`、`human_calibration=true`（历史状态）；**2026-11-20 n=83 复测后 `SCREENING_ONLY`、consensus 0.3211、`human_calibration=false`；n=35 的 κ=1.0 仅样本内，不可外推**，仍不得脱离 SCREENING 口径作主指标。下一 agent 入口见 `docs/evaluation/2026-11-19-p8-p3b-handoff.md`，完整验收见 `2026-11-19-p8-p3b-acceptance.md`，最终收口（n=35 历史）见 `docs/evaluation/2026-11-19-p8-p3c-final.md`，n=83 复测收口（当前权威）见 `docs/evaluation/2026-11-20-p8-p3c-expand-retest.md`。**2026-11-21 完成 101 条 held-out v2 的 8 条 hard-case 人工裁定：A V2 99/101、κ 0.7433；A v3 98/101、κ 0.6572；B 96/101、κ 0.4868；A V2 为当前最优描述性判官，但样本为 hard-case 富集、仅 3 条少数类，gate 仍 `SCREENING_ONLY`、P8 仍 `PARTIAL`，见 `docs/evaluation/2026-11-21-p8-p3c-hardcase-closeout.md`。** **2026-11-21 追加确定性 verbatim 短路：97/101 逐字 claim 直接 supported（脚注 correction 例外 abstain），A V2/A v3 均 101/101、B 100/101；dev 83 上 A v3 83/83、A V2 81/83；仍非 gate，见 `docs/evaluation/2026-11-21-p3c-verbatim-bypass.md`。** 离线归因基线单独保存在 `reports/p8-closeout-p3-offline/`。见 `docs/evaluation/2026-11-18-p8-p3-report-synthesis.md`、`reports/p8-closeout-p3/` 与 `docs/evaluation/report-support-full/`。

**2026-11-22 P3c v3.5 fresh held-out**：12 篇 OA、180 claims（V100 + N80）；gold 44 supported / 23 partial / 13 unsupported、minority 36、hardcase supported 4/40；A_v6 75/80（κ 0.8952、BA 0.9191、specificity 36/36、unsupported 11/13）→ gate `PASS` accepted；gold 为用户审验后的 `HUMAN_REVIEWED_AI_GOLD_V6_BOUNDARY`、`effective=true`，仍**不是独立人工盲标**，不可与 v3.3 等价。`report_citation_support` 仍 `SCREENING_ONLY`，P8 仍 `PARTIAL`；独立盲标方案、88 行盲表与评分/裁决工具已落盘，但两名标注者尚未执行。验收见 `docs/evaluation/2026-11-22-p8-p3c-v35-acceptance.md`，交接见 `docs/evaluation/p3c_heldout/P3C_HANDOFF.md`。

**2026-11-22 P8 cost_usd**：round4 的 5 个真实 run（138,450 tokens）按官方 DeepSeek `deepseek-flash` list price、记录时间判定的 `off_peak` / `cache_miss` 重算为 **$0.067984**，区间 **$0.063056–$0.135968**，状态 `MEASURED_ESTIMATE`。这是估算不是账单；原始 `evidence.json` 的 `cost_usd=0.0` 仍是历史占位。复现命令、价格表与边界见 `docs/evaluation/2026-11-22-p8-cost-usd.md`。

**2026-11-24 P1 全文 citation_support 复核**：175 条 claim 按 15 组送完整解析论文（ROS 60 / Baseline A 60 / Baseline B 55）。A_v6 strict **167/175（95.4%）**：ROS 57/60（95.0%）、BA 56/60（93.3%）、BB 54/55（98.2%）；A_v2 **164/175（93.7%）**：ROS 53/60（88.3%）、BA 56/60（93.3%）、BB 55/55（100%）。16 条 A_v6 改判全检人工回填 **14/16 一致**：C02 的 `Fig.` 断句被修复后，敏感性为 **168/175（96.0%）**；C08 因脚注 5 明确称 DeepUPE 23.04 为 incorrect，拆为 C08A/C08B。v2 重建 176 条重跑 A_v6/A_v2 均 169/176（96.0%），但 A_v6 在 repeat 校正后为 167/176（94.9%）；v2.1 明确否定规则 refined 后 A_v6 169/176（96.0%）、A_v2 168/176（95.5%）、A/B 一致 173/176（98.3%）、κ 0.793。**v1 官方 175 分与 `report_citation_support=NOT_MEASURED` 均未替换**；完整边界、复现命令与产物见 `docs/evaluation/2026-11-23-p1-fulltext-support.md` 和 `reports/full-paper-test-llm/p1-support-fulltext{,-v2,-v2-1}/`（`reports/` 为本地 git 忽略产物）。

**2026-11-24 P1 单审阅者 30 条盲标**：用户全判 `supported`；A_v6 exact **26/30（86.7%）**、PABAK 0.733；A_v2 25/30（83.3%）、PABAK 0.667。4 条分歧均为 A_v6 `partial`（P19/P26/P29/P30）。由于人工标签单一，κ 公式值为 0 但**不可解释**，只能看 exact/PABAK。样本中 11/30（全量 v1 175 条中 60 条，34.3%）证据句与 claim 字面相同；按用户口径，claim 可由 context + evidence 构成，字面相同不视为缺陷，评分只把“证据句=claim/独立”作描述性分层，不作扣分。样本无 `unsupported`，不能估计 A_v6 的假支持率；这是单审阅者材料，不是 human-human gate，不升级 `report_citation_support`。产物 `reports/full-paper-test-llm/p1-human-review/human_review_score.{json,md}`、`p1_human_labels_*.json`、`p1_human_review.html`。

**2026-11-26 P1 剩余 3 条硬例裁决与收口（HD-045）**：175 条中 13 条硬例（任一全文判官非 supported）仅剩 3 条未裁，全部为 A_v6 `supported` / A_v2 `partial` 方向。人工裁决：**H01 `unsupported`**（+0.30 dB 未写 5D 设定，3D 仅 +0.10，结论量级失真）、**H02 `partial`**（数字属实但缺 composited 限定）、**H03 `supported`**（贡献 bullet 作者宣称口径）。**A_v6 假支持 2/3 被证伪**，95.4% 全文支持率不能读作校准后的引用正确率；A_v2 exact 也仅 1/3。13 条硬例全部裁过，累计 50/175 人工审验；确定性收尾、不估 prevalence。**P1 收口在 `SCREENING_FULLTEXT_ONLY`**，gate 不变；重启需第二独立审阅者 + 含负例随机样本 + 范围限定规则冻结复测。产物 `reports/full-paper-test-llm/p1-support-fulltext/spotcheck-hard3/`。

**2026-11-24 P3 claim 组成口径（鼓励，不强制）**：`SYSTEM_PROMPT` 改为鼓励 `claim = context + evidence`——先写一个由 prompt 支持的 setting/dataset/comparison/scope 从句，再写 finding；允许 finding 子句复用被引证据句，但禁止只输出证据句。仍保留“证据句单独成 claim”拒绝，不把逐字复制合法化。新增 `report_context_plus_evidence_rate`（规范化证据句是 claim 子串、且 claim 至少多 10 字符）作为描述性指标，不是支持判定；历史 round4 未按新 prompt 重跑，旧 `report_verbatim_rate=0.0` 仍是旧口径。P1 的 60/175 证据句=claim 来自 P2 抽取式报告，不受这条 P3 prompt 改动影响；要改 P2 需另开模式。

**2026-11-25 P3 strict 可选项与实际重跑**：`validate_synthesis` / `ReportSynthesizer.synthesize` / `scripts/render_p3_synthesis.py` 新增默认关闭的 `require_context_plus_evidence`（CLI `--require-context-plus-evidence`，仅 LLM mode）。strict 要求 claim 含被引证据句原文且至少多 10 字符，否则以 `missing context+evidence` 拒绝；`report_context_plus_evidence_rate` 分母只算 `mode="llm"` 的 claim，offline 归因基线不计入。旧 round4 的 35 条 LLM claim 按同一规则回填为 **0/35（0.0%）**。2026-11-25 用 `deepseek-flash` 重跑新 prompt：5/5 `RENDERED`、34 claims、0 rejected、32,440 tokens；**exact context+evidence 仅 1/34（2.9%）**，但人工通读 34 条均以 context 从句开头、证据多为改写，strict 会拒绝约 33/34，故默认仍用鼓励模式。结果与判读见 `docs/evaluation/2026-11-25-p3-context-evidence-next.md`。
**2026-11-25 P3 context rubric 复核**：新增 `scripts/judge_p3_context.py`，独立判断 `context_quality` / `grounded` / `load_bearing`，不判 citation support。单遍 A 真实 `deepseek-flash` 34 条：34/34 有 context、30/34 可接受（strong 15 / adequate 15 / weak 4）、grounded 34/34、load-bearing 15/34。**第二遍独立措辞 B 盲评不收敛**：quality 一致率 **44.1%**、κ **0.1812**、PABAK **-0.1176**；B 为 strong 4 / adequate 17 / weak 13，可接受 21/34；usable 二分类一致率 73.5%，grounded 一致率 100%，load-bearing 一致率 64.7%（A yes 15 / B yes 5），12 条 load-bearing 分歧中 11 条 A=yes/B=no。稳定项只有 34/34 有 context、34/34 grounded；`load_bearing` 和 strong/adequate 细分不稳定，不能当 gate。单模型、无 human calibration，状态 `DESCRIPTIVE_ONLY`；exact 1/34 只是逐字复用下界。产物 `reports/p8-closeout-p3-context/context-review/`。
**2026-11-25 P3 load-bearing 人工盲裁**：用户在不见 A/B 标签的盲裁表上裁决 12 条分歧：**yes 11 / partial 1**（`aioir_003:05` partial）。A 与人工一致 **10/12**、B 仅 **1/12**（剔除 partial 后 A 10/11、B 1/11）；**B 的“finding 内重复即不 load-bearing”规则被否定，不合并回 A**。裁决回填 overlay：34 条中 load-bearing yes 15 / partial 1 / no 18（22 条一致项未独立复核，描述性）。状态 `HUMAN_ADJUDICATED_DISAGREEMENTS_ONLY`，`report_citation_support` 仍 `NOT_MEASURED`。用户定性判断：鼓励 prompt 有效（无 claim=证据句），但多数 context 未包含全文级信息（方法归属、图表/章节、实验条件），是下一轮生成端改进方向。工具 `scripts/score_p3_context_human.py`，产物 `context_human_labels.json`、`context_human_score.json` / `.md`。
**2026-11-25 P3 生成端 v2（context 携带全文级信息）**：`RunGraph.evidence_excerpts`（900 字符居中窗口）+ payload `DOCUMENT CONTEXT (section, page)` + prompt 要求 context 给出被引句之外的文档级信息；数字白名单扩到被引证据 excerpt+位置标签（attempt1 页码误拒 10 条后修复，存档 `-v2-attempt1/`）。重跑 5/5 `RENDERED`、**28 claims、0 rejected**、exact **4/28（14.3%）**（v1 2.9%）；A rubric：strong **71.4%**（v1 44.1%）、load-bearing **82.1%**（v1 44.1%）、可接受 75.0%、grounded **82.1%**（v1 100%）。5 条 grounded=no 中 3 条是 judge packet 缺位置元数据的评审输入缺口、2 条疑似生成端过度具体化待人工复核；critical_fact_coverage 12/15（v1 11/15），002/004 source_coverage 降至 1/3。单遍 A、`DESCRIPTIVE_ONLY`，gate 不变；本轮 tokens 103,654。产物 `reports/p8-closeout-p3-context-v2/`（含 `context_v1_v2_compare.md`）。
**2026-11-25 P3 v2 评审输入对齐（HD-040）**：a2 补位置元数据、a3 用生成端同一窗口函数重建 excerpt 后，**5 条 grounded=no 全部确认为评审输入不对称，0 条捏造**（争议短语逐条对 chunk 原文验证）。a3 为 v2 当前描述性口径：28/28 grounded、28/28 可接受、strong **24/28（85.7%）**、weak **0**、load-bearing 24/28；4 条 adequate 为位置-only。grounded=100% 部分构造性成立，仍需人工抽检；单模型 `DESCRIPTIVE_ONLY`，gate 不变。a2/a3 追加 33,226 tokens（本轮累计 136,880）。产物 `context_score_a2/a3.md`、`context_compare_a2/a3.md`。
**2026-11-25 P3 位置-only 人工裁定（HD-041）**：用户对 v2 抽检的 4 条位置/章节-only context 判 **grounded yes / load-bearing no / adequate**（`001:03` p.14、`001:04` Appendix C、`002:03` 章节名、`003:05` Introduction）；a3 4/4 一致。纯位置定位可用于核实但不承重。产物 `context_v2_spotcheck_position_only_score.md`。
**2026-11-25 P3 v2 抽检全量（HD-042）**：12 条统一判 **grounded=yes / load-bearing=no**（“位置/条件说明句，去掉影响极小”）；grounded 12/12 一致、load-bearing **4/12**；**a3 定向 strong 样本 8/8 被判 no**，`strong` 不能当 gate。定向样本证伪不外推为 24/28 全错；状态 `HUMAN_SPOTCHECK_STRONG_LABEL_FAILED`，`report_citation_support` 仍 `NOT_MEASURED`、P8 仍 `PARTIAL`。产物 `context_v2_spotcheck_score.md`。
**2026-11-25 P3 context rubric 收口（HD-043）**：停在 **`grounded` + `context_quality` 描述**，`load-bearing`/`strong` 不进 gate；位置/条件说明句统一 adequate、不承重。保留 a3 28/28 grounded（构造性）、人工抽检 12/12 grounded、4 条位置-only 4/4 一致；不保留 a3 strong/load-bearing 24/28 作为校准证据。状态 `CLOSED_DESCRIPTIVE`；若重启 load-bearing，须改 rubric + 随机样本。`report_citation_support` 仍 `NOT_MEASURED`、P8 仍 `PARTIAL`。交接见 `docs/handover/2026-11-25-p3-context-closeout-handover.md`。
**2026-11-26 接受 002/004 source_coverage 下降（HD-044）**：v2 source_coverage 10/15（v1 13/15）的缺失项均为表格指针碎片（TransWeather，两任务同一句）、偏题效率句（AnyIR FPS）或两版共缺（uniuir）；critical fact 无损失（11/15→12/15）。v1 的 13/15 含名义覆盖，引用时须注明口径。不重跑、不加任务级规则；gate 不变。分析见 `docs/evaluation/2026-11-26-p3-source-coverage-tradeoff.md`。

`--db` 可指定独立数据库（默认 `reports/bench/bench.db`）。

Baseline A/B 用完整 prompt：A 装全语料，B 做 chunk 级检索；真实调用入口为
`scripts/run_baseline_api.py`（key 只读环境变量）。两轮 5 任务 × A/B 的 20 条结果在
`reports/p8-baseline-full/scorecards.json`；A 合并 `4/60` unsupported、`56/60`
locatability、`7/30` completeness，B 为 `2/55`、`53/55`、`1/30`。旧
`reports/p8-baseline` 的 proxy 数字已作废。指标定义、边界与未测清单见
`docs/evaluation/2026-11-17-p8-benchmark.md` 与
`docs/evaluation/2026-11-17-p8-baseline-ab.md` §8。

API：`uvicorn research_os.main:app` → `GET /health` · `POST /research` ·
`GET /research/{run_id}(/report|/claims|/sources)`。设置
`RESEARCHOS_API_KEY` 后所有 `/research` 路由要求 `X-API-Key`；设置
`RESEARCHOS_SOURCE_ROOT` 后 API 只接受该目录内的源文件路径。

## 测试

```powershell
python -m pytest                                            # 全离线（录制报文回放）
$env:RESEARCHOS_NETWORK_TESTS=1; python -m pytest tests/integration/test_live_providers.py
```

离线测试用 `httpx.MockTransport` 回放 `tests/fixtures/sources/` 下录制的 arXiv / Crossref / OpenAlex
真实报文，所以 provider 解析逻辑的回归不依赖网络。

方法获取能力度量（只读）：

```powershell
python scripts/method_acquisition_audit.py --labels tests/fixtures/method_acquisition/labels.json
```

只读度量 40 篇留出集论文的四层方法信息可获取性与系统覆盖率；标注为 owner-derived、非独立非盲标，不产出质量结论。
指标定义与三条读法（`A`/`C` 的分母不同格、原因必须闭合、L1 零容忍）见 `ResearchOS-Implementation-Plan.md` §21。

L3 的录制已入库（`tests/fixtures/method_descriptions/`，40 篇，173 KB），重放不调模型：
`python scripts/method_acquisition_audit.py --labels tests/fixtures/method_acquisition/labels.json --describer recorded`。
换模型或改 prompt 需重录：`RESEARCHOS_LLM_API_KEY=... python scripts/record_method_descriptions.py --ids-file docs/evaluation/holdout-ids-2026-11-12.txt`。

## 目录

```
src/research_os/   domain · storage · sources · llm · documents · research · orchestration · reporting
tests/             unit / integration / fixtures（含录制的 arXiv/Crossref/OpenAlex 报文）
docs/superpowers/  specs（设计规格）· plans（实施计划）
reports/           生成的 Markdown memo
```

几个值得知道位置的模块：

- `documents/html.py` — HTML 结构抽取（标准库 `html.parser`）+ ar5iv 公式回声净化
- `documents/tables.py` — HTML 表格（`<table>` 与 LaTeXML `span.ltx_tabular`）按行/列解析，保留表号、单位、脚注 marker 与源偏移
- `research/table_evidence.py` — 表格行 → 证据对象与结构化事实（table/row/column/unit/marker/footnote）
- `research/evidence_extractor.py` — 句子切分与字符偏移
- `research/quantitative.py` — 数值 / 单位 / 数据集启发式抽取（含无指标词的 delta）
- `research/scope.py` — 块级 task / dataset / conditions 继承（conditions 按 kind 各带 provenance）
- `research/conditions.py` — 六类实验条件抽取（backbone / degradation / baseline / training / scale / protocol）
- `research/patterns.py` — 方法获取的命名构式、组件词表与 L4 正则（一处集中，避免读者漂移）
- `research/methods.py` — L1/L2/L4 确定性抽取与 `missing_layers`
- `research/method_description.py` — L3 的四道防线（quote 可定位 / 陈述有据：词重叠 + 否定、方向反转、小数数值、数据集一致性）；不再只看词重叠
- `llm/describer.py`、`llm/recorded.py` — 同步描述器与录制回放 provider（键 = 去 id 的 prompt 摘要）
- `research/claims.py` — 主张 identity、四值方向与支撑性判定
- `research/contradiction.py` — 候选配对、级联判定、评估器协议
- `research/claim_builder.py` — 证据 → 主张，并把 provenance 写进质量 flags
- `sources/resolver.py` — 候选 → canonical work 的合并与消歧
- `scripts/holdout_claim_quality.py` — 留出集评估（`--ids-file` 可离线）
- `scripts/holdout_contradiction_quality.py` — 留出集矛盾统计（provenance 按 kind 聚合）
- `scripts/evaluate_contradiction.py` — 夹具集分层评估（混淆矩阵、按子集准确率）

## 文档口径

- [PDF 表格证据提取约束与回归门槛](docs/research/pdf-table-evidence-contract.md)
- [原表截图简报用法](docs/research/table-screenshot-brief.md)
- [表格视觉证据来源契约](docs/research/table-visual-evidence-contract.md)


阶段收尾时要同步的文档分成两类，**别把历史快照当状态表改**：

| 类别 | 文件 | 规则 |
| --- | --- | --- |
| **当前状态**（每次收尾必须更新） | `README.md`、`architect.md`、`human_decision.md`、`docs/evaluation/*.md` | 数字用**本阶段重测值**；旧值只作为对比出现，并注明是哪个口径 |
| **历史快照**（不追改正文） | `docs/superpowers/specs/*`、`docs/superpowers/plans/*` | 记录的是**设计当时**的测量与决策。实现有偏差时，在 spec 末尾的「实施偏差」表补一行，不静默改正文 |

其余：

- `ResearchOS-Implementation-Plan.md` 是权威计划 v1.1（17 步规格），**不是进度表**；
  `research-os-implementation-plan.html` 是它的同源渲染，改 md 就要同步 HTML。
- `reports/*.md` 是 run 生成物，不手工维护。
- 阶段状态以 git tag 为准：当前 `w3-p5`，上一阶段 `w3-p4.1`。tag 是里程碑标记，
  **不是** spec §9 全部验收通过的认证；未偿项见审查记录。
- 每次收尾的同步清单：阶段状态与限制 → ADR / 维护记录 → 人类决策 → spec 实施偏差表
  → 评估报告 → 全量测试 → 打 tag。

**当前数字口径**（P5 前置修正后重测，20 篇留出集）：1075 条支持主张、
合并门槛 73（7%）、候选对 1049、判定 30、真矛盾 0。
设计文档里出现的 1063 条 / 111 门槛 / 64.3% 覆盖都是**修正前**的快照。

## 主张层（P4）

```powershell
python -m research_os.cli claims RUN_ID                    # 每条主张带 scope 与置信度
python -m research_os.cli inspect-claim RUN_ID CLAIM_ID    # 含 identity_key / grounding
```

每条主张有一个 `identity_key`：
`subject · task · dataset · metric · direction · conditions · value_bucket`。

合并只在**范围完全确定**时发生——subject、dataset、direction 三者齐全，且各维度逐一相等。
所以 `A improves Rain100H PSNR` 与 `A improves SIDD PSNR` 永远是两条，不会退化成一句
`A improves image restoration`。memo 的 `# Claims Kept Separate` 段把这类"看起来像重复、
但被刻意分开"的主张列出来，供人工核对。

`Scope` 的 task 来自章节标题；标题不写任务名时（`1 Introduction`、`8 Further Ablation Study`）
回退到**文档自身的 task**，优先从摘要读。dataset 支持"段首点名、后句省略"的继承，
但**只在节内**继承——把它扩到全文就是猜。

这不是设计偏好，是实测结果：只看单句时完整 identity 命中率为 0/215。

### 留出集实测（20 篇未见论文，2026-11-12）

`python scripts/holdout_claim_quality.py --papers 20`，论文清单见
`docs/evaluation/holdout-ids-2026-11-12.txt`（缓存页面不入库，可重下）。

| 指标 | 值 |
| --- | --- |
| 文档 / 块 / 证据 | 20 / 13871 / 4814 |
| 定量证据（其中 delta 行） | 170（47） |
| 主张（SUPPORTED / UNSUPPORTED） | 1173（1075 / 98） |
| subject 有值：named / self / 无 | 535 / 476 / 64 |
| 其中 `subject_inferred` | 425 |
| task 有值 | 1056 / 1075（98%） |
| dataset 有值 | 195 / 1075（18%） |
| metric 有值 | 153 / 1075（14%） |
| **满足合并门槛** | **73 / 1075（7%）** |
| grounding：structured / unstructured / 无值 | 137 / 18 / 920 |
| 跨文档合并组数 | **0** |

> **这组数字在 P5 前置修正后重测过。** 合并门槛从 111（10%）降到 73（7%），主张数从
> 1160 升到 1173：`direction` 改成四值后，只报告数值的句子（`achieves 39.18 dB`）不再
> 声明方向，而合并门槛要求 `direction` 有值，于是那些句子不再互相合并。这是刻意的代价——
> 宁可少合并，也不要靠一个被污染的标签合并。

这轮评估推翻了三处实现（都不是调参问题）：

1. **参考文献被当成证据**：1889/6703 条证据（28%）来自 bibliography，28 条还变成主张
   （`[13] Hadsell, R., ...`）。现在 loader 直接丢弃 section 标题为 References/Bibliography 的块，
   附录保留。
2. **task 继承率是假象**：`key()` 曾把 `None` 渲染成字面量 `"None"`，harness 因此报"task 100% 继承"。
   改成空字段后真实值只有 11%——因为任务名写在摘要里、不在标题里。加文档级兜底后到 98%。
3. **subject 精度**：`Motivated` / `Extensive` / `Proposed` 曾因句首大写被当成方法名。

并且暴露一个尚未解决的事实：**瓶颈已经从 task 转移到 dataset**。论文在实验节用
"Table 2"、"this dataset" 指代，不重复点名，所以 82% 的主张拿不到 dataset，合并门槛因此卡在 7%。
这是 P5 的输入条件，不是 P4 的 bug。


## 矛盾与可比性（P5）

```powershell
python -m research_os.cli report RUN_ID                   # 含 # Contradictions and Open Questions 段
python -m research_os.cli inspect-claim RUN_ID CLAIM_ID   # 含 contradictions（对端主张、关系、理由）
```

P5 只用落库的 `identity_key` 判断，**不再读原文**。五种关系，按顺序首个命中即定论：

| 关系 | 含义 | 置信度 |
| --- | --- | --- |
| `TRUE_CONTRADICTION` | 同 subject、同 dataset、metric 有交集、条件被证实相同、方向对立 | `DISPUTED` |
| `EXPERIMENTAL_INCOMPATIBILITY` | 同向但数值不同，或 metric 无交集且两侧都报了数值 | `MEDIUM` |
| `SCOPE_DIFFERENCE` | dataset 或条件不同，方向也不同 | `MEDIUM` |
| `COMPLEMENTARY` | 范围不同但方向相同（不同基准上各自成立） | `MEDIUM` |
| `INSUFFICIENT_EVIDENCE` | 缺条件、缺方向、或条件只是继承来的 | `LOW` |

三条判定原则值得单独说：

1. **`reports 39.18 dB` 不是方向。** `direction` 四值：`UP`（声称变好）、`DOWN`（声称变差）、
   `LEVEL`（明确说没有改善）、`None`（只报数值）。旧的三值实现把 `achieves/reaches/reports`
   归入 `LEVEL`，于是「提高 PSNR」和「报告 30 dB」被判成相反方向。
2. **`reduces error` 与 `reduces PSNR` 方向相反。** 方向看宾语极性，不看动词。
3. **条件相等分两级。** 句子明写（`sentence`）或节标题点名（`heading`）才算证实；
   从「本节首个提到条件的句子」继承来的（`section-first-mention`）只能用来**否证**相同，
   不能用来**证明**相同。留出集上 25/30 条判定都建立在这种继承条件上。

### 留出集实测（同一批 20 篇）

`docs/evaluation/2026-11-13-p5-contradiction.md` 有完整数字。

| 指标 | 值 |
| --- | --- |
| 进入级联的候选对 | 1049 |
| 产出判定 | 30 |
| 真矛盾 / 实验不可比 / 范围不同 / 互补 / 证据不足 | **0** / 2 / 18 / 5 / 5 |
| 因缺 dataset / 缺 metric 跳过 | 917 / 102 |
| `self@` 预过滤丢弃 | 6601 |

**真矛盾为 0 是预期结果，不是失败。** 留出集 1075 条支撑主张里，只有 16 条 `DOWN`
+ 2 条 `LEVEL`（1.7%）构成负向或持平信号；其余 98.3% 是 `UP`（声称提升）或 `None`
（只报数值、不声称方向），方向对立对结构性不存在。这个类型只在构造夹具上验证
（`tests/fixtures/contradiction/`，26 对，12 对取自真实论文原句）。

## 已知限制（截至 P5）

- **真矛盾在真实语料上不可观测**：它是 P5 唯一不能靠真实论文验收的类型。夹具的标注又是
  照规则推的，所以那个 100% 准确率只能证明"实现和规则一致"，不能证明"规则是对的"。
  独立标注仍未做（`tests/fixtures/contradiction/ANNOTATION.md` 的 pass 2 缺）。
- **条件大多是继承来的**：留出集里没有一对主张在两边都于句子里明写设置，
  所以「设置相同」永远带着 provenance 标签，最多只能是 `heading` 级。
- **18% 的主张有 dataset**，导致可比对的候选对里 87% 在判定前就被跳过。
  补这块是 P4 抽取问题，不是放宽 P5 门槛的理由。
- **P5 的天花板是 P4 的召回**：它只读 `identity_key`，不读原文，`identity_key` 抽错的字段
  它会原样继承。


- 发现层只保证**身份可核验**，不保证**主题相关**：查询由确定性关键词生成，相关性判断留给后续阶段。
- 预印本与正式版按 DOI / arXiv id / 标题+作者合并；作者元数据缺失时不判为冲突（宁可合并）。
- 证据**位置缺失即拒收**（记 `CITATION_LOCATION_MISSING` 事件），不做降级保留。
- 证据必须是**完整句子**（以 `.`/`?`/`!` 结尾）：网页里成串的导航标签因此不会混进证据；
  代价是分页/分块处被截断的半句会丢弃（宁可漏收，不可错收）。
- 仍是完整句子的站点说明文案（如 arXivLabs 段落）会入证据；区分它需要主题相关性，属 P7。
- 参考文献章节已整节剔除（否则占 28% 证据），但**正文里提到的他人工作**仍会入证据
  （这类句子靠 `THIRD_PARTY` 词表排除推断主语，不保证全拦）。
- 定量抽取是启发式：只覆盖 lexicon 内的数据集与指标（PSNR/SSIM/LPIPS/FID/MAE/MSE），
  单位只看数值紧邻 6 字符。**HTML 表格已单独按行解析**：每个数据行是一条证据，
  保留表号、行/列、单位与脚注 marker；表格单元格不会再被平铺成正文证据。
  arXiv 的 LaTeXML 页面把多数结果表放在 `span.ltx_tabular` 而不是 `<table>` 里，
  两种承载都覆盖（行 `span.ltx_tr`、单元格 `span.ltx_td`/`ltx_th`）。
- 表格行只提供数值，不从行文反推条件：`Params 3.46 M` 不会被当成 `scale=3.46m`
  继承给整节（这一点同时修在 claim identity 与 section scope 两处）。
- 表格解析目前**只做 HTML**，不覆盖 PDF 表格、`rowspan`、超过两级表头或图注中的数值；
  两级表头（组名 + 子列名）与 `colspan` 已按逻辑列展开。
  数据集优先由列头给出（如 `Snow100K` / `Average`），列头不是数据集时再查 caption 的 lexicon。
- 78% 的数值句不写指标词，只能记成 `delta` + 单位；这类行无法与有指标词的行直接比较。
- **dataset 仍是主要瓶颈**：82% 的正文主张拿不到 dataset（论文用"this dataset"/"Table 2"指代），
  合并门槛满足率 7%。表格行能从 caption 拿到一部分，但覆盖不到正文指代。
- 44% 的主张主语是 `self`，其中 89% 是推断（`subject_inferred`）；抽样 12 条里只有 2 条
  真的是 `our method`，其余是机理描述和图注。flag 让下游能区分，但没减少误判本身。
- 跨源合并在真实语料上**不触发**：20 篇里 73 个可合并键，跨文档命中 0 组。
  它的验收证据来自构造夹具（`tests/fixtures/claim_merge/`），不是真实论文。
- 句子切分按 `[.!?]` + 空白，但已保护 `Fig.` / `Table` / `Eq.` / `Sec.` / `e.g.` / `i.e.` / `et al.` 等常见缩写后的句点；`et al.` 后接大写新句仍会断，未登记的缩写仍可能过切。过切不影响偏移正确性（宁可切碎不可错位）。
- 只处理文本层，未做 OCR；扫描版 PDF 无文本则无证据。


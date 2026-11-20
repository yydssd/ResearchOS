# P3c Held-out 盘点与成本估算（W3 第一步 · 0 API）

- HEAD：`8c55d63`（`git log --oneline -5` 复核）
- 生成时间：2026-11-20 13:58 (+08:00)
- 纪律：**0 API**——未读 key、未设 key、未联网、未调用任何模型；证据库以 `sqlite mode=ro` 只读打开；未改任何 prompt、未改 83 条 dev 包、未 commit。
- 配套机器可读数据：`docs/evaluation/p3c_heldout/inventory.json`。
- 口径：标注“实测”的数字来自仓库台账/既有 summary；标注“估算”的条目在文中写明依据，未冒充实测。

---

## 0. 结论摘要

1. **本地只有 5 个 task seed（aioir_001…005），全部已被 83 条 dev 覆盖；没有未使用的新任务种子。** round4 库 5 个 run、5,627 条 evidence、1,004 条台账 claim；dev 只引用其中 58 个 evidence_id（1.03%）。
2. **历史每篇报告 claim 产出**（`judge_report_support.parse_report_markdown` 实测解析）：extractive/offline 桥接 12 条/篇；llm 合成 5–8 条，均值 7.0；Baseline A 记录 6 条/篇；Baseline B 记录 4–6 条，均值 5.4。
3. **8 篇不能保证产出 ≥100 条新唯一 claim。** 原始 Finding 上限 96（extractive）；去重后预计新唯一 67–86（extractive）/ 45–53（llm 合成）。llm 路线 8 篇原始仅约 56 条。
4. 目标 100–120 条：extractive 约需 11–13 篇，llm 合成约需 17–20 篇；目标 150–200 条：extractive 约需 16–21 篇，llm 合成约需 25–33 篇。
5. **建议**：按原计划先跑第一批 8 篇作为 gate；若新唯一 <100，停下报告，不直接扩到 15 篇。稳定支撑 150–200 条需要新增 task seed 与本地语料——重复跑同一 15 份文档只会让新增事实递减。
6. 建包器草稿 `scripts/p3c_heldout_build.py` 已存在（未跟踪），离线单测 **21/21 通过**；支持 context window、risk tags、12% 盲重复、text/evidence_id 双重去重与防泄漏扫描。

---

## 1. 生成链路是否可用（Q1）

仓库内与“报告生成”相关的入口共四个，分两层：先由 Supervisor/基线模型产出台账或 JSON 报告，再由渲染器产出 jrs 可解析的 Finding 行。

### 1.1 入口清单（源码核对，参数名未猜）

| 入口 | 脚本 / 模块 | 作用 | 凭据 | 产出 Finding 行 |
|---|---|---|---|---|
| supervisor-bench | `src/research_os/cli.py`（`bench` 子命令）→ `benchmark/runner.py` | 本地竖切：读本地语料、抽台账 claim/evidence、写新 DB、出 memo/scorecard | 需配置 LLM provider（`Settings`，env 前缀 `RESEARCHOS_`；`llm_provider` 默认 `none` 时零调用） | 否（台账在 DB 内，需再渲染） |
| baseline-one-shot | `scripts/run_baseline_api.py` → `benchmark/baseline_runner.py` | Baseline A 全语料 / Baseline B chunk 检索 one-shot 报告 | env `RESEARCHOS_LLM_API_KEY` 或 `DEEPSEEK_API_KEY`；无 key 写 NOT_MEASURED、退出码 3、不联网 | 否（JSON 只有 source_key+quote） |
| render-extractive-bridge | `scripts/render_p8_reports.py` | 离线把 DB 台账渲染成逐字桥接报告（p2 口径） | 不需要，0 API | 是 |
| render-synthesis | `scripts/render_p3_synthesis.py` | 从 DB 图合成短报告：`offline` 确定性改写（0 API）/ `llm` 一次 JSON 调用 | llm 模式必须有 key 或 `--api-key-file`；缺 key 直接报错，不静默回退 offline | 是 |

### 1.2 CLI 参数（源码逐字核对）

**`research-os bench`**（`cli.py` L332–338，`runner.py::run_benchmark`）

- `--tasks`：任务目录，默认 `benchmarks/tasks`
- `--task` / `--task-id`：重复传入，只跑指定 task id
- `--out`：scorecard 与 memo 目录，默认 `reports/bench`
- `--db`：DB URL 或路径，默认 `<out>/bench.db`
- `--controls`：同时跑抽取式对照（无模型改写）
- 输入：`benchmarks/tasks/*.json` + task 内 `path` 指向的本地 PDF/HTML（`sha256` 钉死）
- 输出：`<out>/memos/<task_id>/`、`<out>/bench.db`、`<out>/scorecard.json`、`<out>/scorecard.md`

**`scripts/run_baseline_api.py`**（L36–44）

- `--task`：重复传入选择 task；省略为全部
- `--variant`：`baseline_a` | `baseline_b` | `all`，默认 `all`
- `--out`：输出目录，默认 `reports/p8-baseline-full`
- `--model`：默认 `deepseek-flash`
- `--base-url`：默认 `https://api.deepseek.com`
- `--runs`：完整重复次数，默认 1
- 输出：`<out>/<variant>/<task_id>.json`（`claims: text/source_key/quote`）+ `<out>/scorecards.json`；`--runs>1` 时落在 `runN/` 子目录
- 注意：基线 JSON **没有 evidence_id 与偏移**，与 report-level packet 字段口径不同，不能直接喂给 `judge_report_support` 解析器。

**`scripts/render_p8_reports.py`**（L27–31）

- `--db`（默认 round4/bench.db）、`--tasks`、`--scorecard`、`--out`（默认 `p8-closeout-p2`）
- 输出：`<out>/<task_id>.md` + `<out>/summary.json`；task→run 映射读自 scorecard.json。

**`scripts/render_p3_synthesis.py`**（L34–49）

- `--db`、`--tasks`、`--scorecard`、`--out`（默认 `p8-closeout-p3`）
- `--mode`：`offline` | `llm`，默认 `offline`
- `--model`（默认取 `settings.llm_model`，否则 `deepseek-flash`）、`--base-url`、`--api-key-file`
- `--max-claims`：单篇 claim 上限，默认 12；`--task`：只渲染单 task（冒烟）
- 输出：`<out>/<task_id>.md` + `summary.json` + `scorecard.json`

### 1.3 链路可用性判断

- 离线渲染链路（p2 桥接、offline 合成）**随时可跑，0 API**，但都从既有 DB 图取句，确定性输出见 §4。要产生“新报告”，两条 API 路径：① supervisor-bench 跑新 run 写新 DB 再渲染；② baseline one-shot 直接出 JSON（字段口径不同，需另做证据解析）。
- 合成侧 prompt 规则（`synthesis.py` L69–86）：要求 12–45 词完整句、3–8 条、不得逐字照抄；校验器 `validate_synthesis` 截断到 12 条，剔除无证据 id、无 claim id、数值不在证据内、逐字证据与重复句。

---

## 2. 可用 task / seed 清单（Q2）

### 2.1 round4 证据库规模（只读查询实测）

库：`reports/bench-p8-round4/bench.db`

| 表 | 行数 | 表 | 行数 |
|---|---:|---|---:|
| runs | 5 | chunks | 5,915 |
| questions | 5 | evidence | 5,627 |
| source_versions | 15 | claims | 1,004 |
| works | 15 | claim_evidence_relations | 1,007 |
| quantitative_evidence | 163 | claim status | SUPPORTED 921 / UNSUPPORTED 83 |

### 2.2 逐 task 占用与剩余（实测计数）

| task_id | run_id | evidence | 台账 claim | 关联 | dev 引用 evidence | dev claim 数 | evidence 未被 dev 用 | 可入选 claim | 文本未撞 dev | evidence 未撞 dev |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| aioir_001 | run_c73e173328ae | 1,232 | 217 | 211 | 12 | 19 | 1,220 | 138 | 118 | 142 |
| aioir_002 | run_ee66b753d8b7 | 1,064 | 182 | 188 | 12 | 19 | 1,052 | 119 | 95 | 114 |
| aioir_003 | run_88805275c16f | 1,121 | 243 | 246 | 11 | 14 | 1,110 | 147 | 120 | 147 |
| aioir_004 | run_751a7f63e3ae | 1,146 | 180 | 174 | 12 | 16 | 1,134 | 124 | 107 | 121 |
| aioir_005 | run_827b7e8e326b | 1,064 | 182 | 188 | 11 | 15 | 1,053 | 119 | 95 | 115 |
| **合计** | — | **5,627** | **1,004** | **1,007** | **58** | **83** | **5,569** | **647** | **535** | **639** |

- “可入选 claim”口径：`status=SUPPORTED`、类别 ∈ {finding, quantitative, method}、≥5 词（复用 `artifacts.is_report_eligible` 同类规则）。dev 包 83 条 = ledger 44 / llm 35 / offline 4；58 个 evidence_id 全部在 round4 库内解析成功，无缺失。
- **5 个 task 全部已被 dev 消耗；仓库内未发现其他任务种子 JSON**（`benchmarks/tasks/` 仅 5 个文件）。

### 2.3 其他轮次 DB 快照（实测）

| DB | runs | evidence | claims | 说明 |
|---|---:|---:|---:|---|
| `reports/bench-p8/bench.db` | 10 | 11,254 | 2,008 | 同一 5 问两遍抽取，evidence 为 round4 两倍 |
| `reports/bench-p8/bench-final.db` | 5 | 5,627 | 1,004 | round4 同构快照 |
| `reports/bench-p8-dryrun/bench.db` | 1 | 1,232 | 217 | 单 task 试跑 |
| `reports/bench-p8-round2/bench.db` | 5 | 5,627 | 1,004 | round4 同构快照 |
| `reports/bench-p8-round3/{run1,run2,final-a,final-b,final2-a,final2-b}/bench.db` | 5/库 | 5,627 | 1,004 | 6 份同构快照 |
| `reports/bench-p8-round4/bench.db` | 5 | 5,627 | 1,004 | dev 包解析所用库 |

结论：除 `bench-p8/bench.db` 的第二遍抽取外，其余 DB 都是同一批 5 run 的快照；**没有独立于 dev 的新图可用**。

### 2.4 语料可用性

5 个 task 的本地 PDF/HTML 均在位（`data/pdfs/`、`data/html/`，无 `missing`）；语料按 `sha256` 钉死，新 run 只能重读这 15 份文档，不会引入新外部文献。

---

## 3. 每篇报告预计 claim 数（Q3）

### 3.1 历史实测（jrs 解析口径）

| 报告模式 | 篇数 | 各篇 claim 数 | 均值 | 中位数 | 区间 |
|---|---:|---|---:|---:|---:|
| ledger extractive（p2） | 5 | 12, 12, 12, 12, 12 | 12.0 | 12 | 12 |
| llm 合成（p3） | 5 | 5, 7, 7, 8, 8 | 7.0 | 7 | 5–8 |
| offline 合成 | 5 | 12, 12, 12, 12, 12 | 12.0 | 12 | 12 |
| Baseline A（记录 run1） | 5 | 6, 6, 6, 6, 6 | 6.0 | 6 | 6 |
| Baseline B（记录 run1） | 5 | 4, 6, 5, 6, 6 | 5.4 | 6 | 4–6 |

原始 Finding 复核：p2 60、p3 35、offline 60，合计 **155**；跨模式重复簇 22 个（本脚本重算；dev 自记 inventory 为 42 簇 / 59 个共享 evidence_id，口径含簇内多记录）。

### 3.2 8 篇原始产出估算

| 路线 | 8 篇原始 Finding | 估算依据 |
|---|---:|---|
| extractive / offline | **96** | 12.0 × 8 |
| llm 合成 | **56**（区间 40–64） | 7.0 × 8，区间 5–8 × 8 |
| Baseline A | 48 | 6.0 × 8 |
| Baseline B | 43（区间 32–48） | 5.4 × 8，区间 4–6 × 8 |

> 注意：原始 Finding 不等于新唯一 claim。真正进入 held-out 包的数字要再过 §4 双重去重。

---

## 4. 重叠风险（Q4）

### 4.1 去重判据（与建包器草稿一致）

- **双重去重、并集排除**：归一化 `claim_text` 命中 dev，**或** `evidence_id` 命中 dev，即剔除并记入 `overlap_report.json`。
- 归一化口径：小写 → 去 hedge 前缀（`the cited evidence indicates that`）→ 仅保留 `[a-z0-9]` 词元；与 `p3c_expand_build.normalize_text` 兼容，保证 dev 侧判重一致。
- 包内再做一次归一化文本聚簇，剔除同包重复句；盲重复条目单独打 `dup:` 前缀与 `duplicate_of` 回指，不计入独立样本。

### 4.2 实测占用与命中基线

| 指标 | 数值 | 来源 |
|---|---:|---|
| dev  distinct evidence_id | 58 | `p3c_expand/packet.json` |
| round4 evidence 总数 | 5,627 | DB 只读查询 |
| evidence 级 dev 占比 | **1.03%** | 58 / 5,627 |
| dev 归一化 claim 文本 | 83（全唯一） | packet 解析 |
| 两遍抽取旧 DB（`bench-p8/bench.db`）evidence 句文本撞 dev | 224 / 11,254（**2.0%**） | 归一化文本比对 |
| round4 evidence 句文本撞 dev 证据句 | 112 / 5,627 | 同上 |

### 4.3 主要重叠来源

1. **同一 evidence 被不同报告复用（首要来源）**：dev 的 58 个 evidence_id 来自既有 5 run；新报告若复用同一 DB/同一图，抽出的 claim 直接引用同一 evidence_id，按判据整句剔除。
2. **同语料二次抽取的句子复发**：新 run 重读同 15 份本地文档，evidence_id 虽为新生成，但证据句子来自同一原文；extractive/offline 近逐字照抄，句子级文本撞车概率高于 llm 改写。
3. **llm 改写的残余重叠**：文本改写更多、文本撞车较低，但实体、数值、比较对象仍与证据重合；判据只挡整句/同 evidence，不挡事实层重合——这由后续判官一致性评估覆盖。

### 4.4 新唯一比例估算（假设，未实测）

- 依据：dev 155 原始 → 83 唯一（跨三模式同图池化，53.5%）；evidence 级 dev 占比 1.03%；两遍 DB 文本命中 2.0%。报告表面优先选高显著度定量/finding 句，复发率高于 evidence 均值。
- 保留率区间假设：extractive/offline 70–90%；llm 合成 80–95%；Baseline A/B 75–90%。
- 8 篇新唯一估算：

| 路线 | 原始 | 保留率假设 | 新唯一区间 |
|---|---:|---|---:|
| extractive / offline | 96 | 70–90% | **67–86** |
| llm 合成 | 56 | 80–95% | **45–53** |
| Baseline A | 48 | 75–90% | 36–43 |
| Baseline B | 43 | 75–90% | 32–39 |

---

## 5. 成本估算（Q5）

> 抽取 / 建包 / 去重 / context window / risk tag / 盲重复全部 **0 API**。以下为报告生成阶段成本；判官成本属第三阶段，仅列实测参考。

### 5.1 实测台账（round4 既有 usage 记账）

**Supervisor 竖切 pipeline（每 run，`runs.budget` JSON）**

| 指标 | min | mean | max |
|---|---:|---:|---:|
| LLM 调用次数 | 3 | 3 | 3 |
| input tokens | 6,552 | 6,705 | 6,787 |
| output tokens | 10,310 | 20,985 | 32,497 |
| **total tokens** | **17,006** | **27,690** | **39,273** |

**llm 合成渲染（每篇，`p8-closeout-p3/summary.json`）**

| 指标 | min | mean | max |
|---|---:|---:|---:|
| claim 数 | 5 | 7.0 | 8 |
| prompt tokens | 1,267 | 1,353 | 1,444 |
| completion tokens | 1,956 | 2,828 | 3,847 |
| **total tokens** | **3,278** | **4,180** | **5,159** |

**offline 渲染**：0 token（确定性改写，无模型调用）。

### 5.2 估算（本地无 usage 记账，依据写明）

**Baseline A 单篇**（估算）：prompt_audit 全语料 179,121–216,678 字符；按 ~4 字符/token 折 input ≈ 44.8k–54.2k；输出 ~6 claim × ~70 token ≈ 0.42k；**合计约 45.2k–54.6k token/篇**。

**Baseline B 单篇**（估算）：检索 9,600 字符 ≈ 2.4k input；输出 ~5 claim × ~70 token ≈ 0.35k；**合计约 2.75k token/篇**。

### 5.3 8 篇报告生成总成本

| 路线 | 8 篇合计 token | 区间 | 依据 |
|---|---:|---|---|
| 新 Supervisor run + llm 合成 | **≈255k** | 162k–355k | 8 × (27,690 + 4,180)；区间取 8×(min+min) 与 8×(max+max) |
| 仅对既有图重跑 llm 合成 | ≈33.4k | 26.2k–41.3k | 8 × 4,180；区间 8 × min/max |
| Baseline A | ≈362k–437k | — | 8 × A 单篇估算 |
| Baseline B | ≈22k | — | 8 × B 单篇估算 |
| 建包/抽取/去重 | **0** | — | 全部离线 |

### 5.4 判官阶段参考（第三阶段，本阶段不跑）

dev n=83 实测：判官 A 合计 50,026 token（≈602/条），判官 B 合计 39,465 token（≈475/条）。建包器常量：边际 331 token/claim、固定 1,541 token/次调用、分组 12 条/次。held-out 判官成本待样本量确定后再按此常数复算。

---

## 6. 结论与建议（Q6）

### 6.1 能否 8 篇产出 ≥100 条新唯一 claim

**不能保证。**

- 原始 Finding 上限：**96**（extractive/offline，12×8），已低于 100；llm 合成原始仅约 56。
- 去重后预计新唯一：extractive **67–86**，llm **45–53**；两条主线都落在 100 以下。
- 即便取最乐观假设，8 篇也摸不到 100 条新唯一；这是产出上限问题，不是标注损耗问题。

### 6.2 缺口与所需篇数（估算）

| 目标 n | extractive/offline | llm 合成 | Baseline A | Baseline B |
|---:|---:|---:|---:|---:|
| 100 | 11 篇 | 17 篇 | 21 篇 | 23 篇 |
| 120 | 13 篇 | 20 篇 | 25 篇 | 27 篇 |
| 150 | 16 篇 | 25 篇 | 31 篇 | 34 篇 |
| 200 | 21 篇 | 33 篇 | 41 篇 | 45 篇 |

- 唯一/篇折算：extractive 9.6、llm 6.1、A 4.95、B 4.46（mean yield × 保留率中值）。
- 按任务书 gate：**先跑 8 篇第一批；若新唯一 <100，停下报告，不直接扩到 15 篇。**

### 6.3 结构性限制

1. 本地仅 **5 个 seed / 15 份语料**；重复跑同一批文档，新增事实递减，evidence 句子反复复发。
2. 要稳定支撑 150–200 条 held-out，应先**新增 task seed 与 hash-pinned 本地语料**；单纯重复既有 5 问，篇数再多也会撞上同句复发天花板。
3. 0 API 后备池：既有 round4 库第二梯队尚有 **535** 条文本未撞 dev 的可入选 claim、**639** 个未撞 dev 的 evidence_id；可离线切片补充，但必须再过双重去重与复发检查，且与 dev 同图同语料，样本独立性弱于新 run。

### 6.4 建议路线

- 第一批 8 篇，优先 extractive/offline 口径抬高单篇产出；严格执行 text OR evidence_id 双重去重。跑完报告原始 Finding 数、去重后新唯一数、risk/minority 候选数、与 83 条重叠明细，再决定是否加报告、加 seed。
- 本阶段不跑 A/B 判官，不用 83 条 dev 评分；G1 gate 只认 A v3，A V2 对照，B 诊断；最终 κ 只在 held-out 上算。

---

## 7. 建包器现状（步骤 1.5 对齐）

- 草稿：`scripts/p3c_heldout_build.py`；单测：`tests/unit/test_p3c_heldout_build.py`（**21/21 通过**，`pytest -q`，纯 fixture、0 API；文件未跟踪、未 commit，本阶段未改其逻辑）。
- 已实现：14 个 dev 字段原样保留；`context_before/context_sentence/context_after` 窗口；risk tags（`footnote` / `trade-off` / `qualifier` / `table` / `cross-source` / `verbatim`）+ `risk_score`；12% 盲重复（`dup:` id、`duplicate_of` 回指、CSV 掩码）；text OR evidence_id 双重去重；防泄漏扫描（禁键名 + 禁标签字面量）。
- CLI：`python scripts/p3c_heldout_build.py build --report-dir <dir> --db <bench.db> --out docs/evaluation/p3c_heldout [--dup-ratio 0.12] [--seed 20261120]`

## 8. 复算命令与证据清单

```text
git log --oneline -5                                   # HEAD=8c55d63
sqlite3 (mode=ro) bench.db: 表计数 / runs.budget / claims.status
scripts/p3c_expand_build.py inventory                  # dev 池盘点（既有脚本）
judge_report_support.parse_report_markdown             # 解析 p8-closeout-p{2,3,-offline}/*.md
reports/bench-p8-round4/scorecard.json                  # task_id -> run_id
reports/p8-closeout-p3/summary.json                     # synthesis prompt/completion token
reports/p8-baseline-full-mock/prompt_audit.json         # 语料/检索字符数
reports/p8-baseline-full/run1/{a,b}/*.json              # 基线记录 claim 数
pytest tests/unit/test_p3c_heldout_build.py -q          # 21 passed
```

盘点工作区脚本（未入库）：`inventory_calc.py`（DB/产出/成本快照）、`eligible_pool.py`（可入选后备池）、`scan_dbs.py`（全库扫描）、`overlap_scan.py`（文本重叠）、`inspect_db.py`（schema 探查）。

## 9. 不确定项与口径声明

- 保留率（70–95% 分路线）为**区间假设**，依据见 §4.4；8 篇新唯一数未经实测，以第一批真实去重为准。Baseline A/B 单篇 token 为字符折算估算，本地无 usage 记账，实际 input 取决于端点分词器。
- “可入选 claim”复用 `artifacts.is_report_eligible` 类别与长度规则，未接入完整 `RunGraph`，与渲染器最终选择可能有少量出入。dev 自记重复簇 42、共享 evidence 59 来自 `p3c_expand/inventory.json`；本脚本重算跨模式簇 22，差异来自簇内多记录口径，来源已在 `inventory.json` 标注。

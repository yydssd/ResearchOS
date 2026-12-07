# MVP-1 §36 完成核对（2026-12-06）

> 目的：按计划 §36 的 Definition of Done，逐项核对“一条命令 → 计划/来源/证据/claims/
> 支持与反证/范围差异/不确定性/memo”是否真的存在、可复查；并给出一份**可不依赖
> 人工读数**的验收脚本。结论分两层：**备忘录可交付**与**效果结论可发布**，不混写。

## 1. 规范命令实跑

用 §36 的原命令（不带 `--live`，不带 `--source`），只把搜索预算压到 5 个候选、读 2 篇：

```powershell
$env:PYTHONPATH='src'
$env:RESEARCHOS_DATABASE_URL='sqlite:///D:/ResearchOS/reports/mvp1-final/live.db'
$env:RESEARCHOS_LLM_PROVIDER='openai'
$env:RESEARCHOS_LLM_BASE_URL='https://api.deepseek.com/v1'
$env:RESEARCHOS_LLM_MODEL='deepseek-flash'
$env:RESEARCHOS_LLM_API_KEY=(Get-Content D:\whale.txt -TotalCount 1).Trim()
D:\Anaconda\python.exe -m research_os.cli run `
  --question "Do all-in-one image restoration models reduce parameters while keeping PSNR competitive?" `
  --max-candidates 5 --max-sources 2
```

结果（`run_eb1d2de9aff9`）：

- 搜索：3 个 provider（arxiv / crossref / openalex），2 条 query，5 候选 → 5 works（5 verified）。
- 读取：2 篇全文成功、0 失败；memo 写明“most-readable-first”选择规则。
- 产物：`reports/run_eb1d2de9aff9.md`、`.brief.md`。
- 成本：2 次 LLM 调用，4,773 input / 14,769 output tokens；未配置价目，`cost_usd` 记录为 0（占位，不是免费证明）。
- 断言：`run.status = COMPLETED`，`current_phase = completed`。

## 2. 逐项核对

验收脚本：

```powershell
$env:PYTHONPATH='src'
D:\Anaconda\python.exe scripts\mvp1_acceptance.py --db reports\mvp1-final\live.db
```

输出 12/12：

| §36 要求 | 本次实跑 | 核对方式 |
|---|---|---|
| research plan | Scope and Search Strategy 379 字符，含 provider/query/读取规则 | 章节存在且非套话 |
| verified sources | 5 个 version，5 个 verified 标记 | `graph.sources` |
| structured evidence | 894 条 evidence | `graph.evidence` |
| claims | 352 supported / 361 total | `claim.status` |
| supporting evidence | 352/352 supported claim 都有 evidence | `graph.supports` |
| contradicting evidence / scope differences | 15 条判定：5 scope / 6 complementary / 4 insufficient；0 true | `graph.assessments` |
| uncertainty | 1,711 字符 | memo 章节 |
| Markdown memo | 26,138 字符，14 个一级章节 | 渲染结果 |
| evidence → chunk | 894/894 偏移逐字切回 | `verify_run_traceability.check_traceability` |
| claim → evidence → source location | 12/12 report claim 有完整链 | `select_report_claims` + `supports` |
| benchmark tasks | 20 个任务（≥5） | `benchmarks/tasks` |
| 总判定 | 12/12 PASS | 脚本退出码 0 |

反例保护：如果某次运行没有可比的 claim 对，memo 必须出现
`No comparable claim pair` / `No contradiction assessment was run`，不能以空白章节
冒充“没有矛盾”；脚本把这两种写法都算作“诚实为空”。

## 3. §36 要求报告的五项指标（五题基准）

来源：`reports/bench-p8-ros5-cmp3/`（2026-12-06 当前代码，五任务）、
`2026-12-04-mvp5-panel.md`、`2026-12-05-bench-cost.md`。

| 指标 | 数值 | 状态 | 边界 |
|---|---|---|---|
| citation correctness | 全量 P1 全文 A_v6 **167/175（95.4%）**；最新 30 条盲审 exact **70%**、κ **-0.1157**、PABAK **0.40** | `NOT_MEASURED`（门禁失败） | 只能作筛查；不是“引用正确率” |
| unsupported claim rate | 五题 major claims **0/111**；report claims **0/60** | `MEASURED`（构造性） | major 由规则挑选、report 只选 SUPPORTED，0 不代表语义支持 |
| source coverage | `report_source_coverage` **13/15**（002/004 各缺 transweather）；citation locatability **2,234/2,234**、report 60/60 | `MEASURED` | locatability 只证明“找得到”，不证明“支持” |
| contradiction recall | **0 条 true contradiction**；20 篇留出集 102 条判定中 0 条走到“方向相反” | `NOT_MEASURED` | 语料没有“同方法同基准的两次独立 prose 读数”，无分母（见 P5 §2.20/2.21） |
| cost | A：272,144 prompt / 17,288 completion / 77.0 s；B：11,019 / 11,231 / 49.1 s；ROS：0 / 0 / 45.4 s（3 轮） | `MEASURED` | 固定 5 任务；未折算美元（无价目表） |

## 4. 结论

- **备忘录可交付：PASS。** 上面 12 项全部存在且可复查；证据偏移 100% 切回原文；
  12 条 report claim 全部有 `claim → evidence → chunk → source version` 链。
- **效果结论可发布：不通过（按计划自身的口径）。** `citation_support` 与
  `contradiction_recall` 仍是 `NOT_MEASURED`；不能对外宣称“引用更正确”或“能发现矛盾”。
  这不是链路缺口，而是缺少合格的人工校准集/语料分母，已在文档里显式登记。

## 5. 本轮配套改动

- 新增 `scripts/mvp1_acceptance.py`：单次 run 的 §36 机械核对，PASS/FAIL + `--json`，
  退出码可进脚本；回归 `tests/integration/test_mvp1_acceptance.py`（真实小 run + 章节解析）。
- 新增 `requirements.lock`（`uv pip compile pyproject.toml --extra dev --python-version 3.12`），
  CI 改为按 lock 安装依赖，再 `pip install -e . --no-deps`；不再依赖浮动下界。
- 本文；README 的快速开始补验收入口。

验证（PDF 表格行 schema 前）：本机全量 `pytest` 为 **1168 passed / 25 skipped / 2 xfailed，exit 0**
（497.34 s，含 10 条归属/数值/表格隔离回归）；无 `data/` 的新克隆会 skip 8 条
Baseline B retrieval 用例，CI 不再因缺语料变红。PDF 表格行 schema 引入后的
全量尚未跑完，见 `docs/handover/2026-12-07-pdf-table-row-schema.md`。

## 5.1 流程复测（2026-12-06）

用同一规范问题、`--max-candidates 5 --max-sources 2` 做独立复测，连续暴露并修掉两处
发现层问题：

- `run_c7f1dadad7f8` FAILED：Crossref 把表格/图注册成独立 `component` 作品，占满 5 个
  候选名额，OpenAlex 还没被查询就停止；5 条 verified 里可抓的 2 条都没有 PDF，0/2 读取。
- 过滤非文献类型后 `run_f800af792be3` 仍 FAILED：Crossref 的正常元数据记录同样能占满
  5 个名额，而默认 provider 顺序是 `arxiv,crossref,openalex`，OpenAlex 永远轮不到。
- 修复：Crossref 解析跳过 `component/dataset/peer-review/grant`；默认 provider 顺序改为
  `arxiv,openalex,crossref`，优先让带直接 PDF 路由的源进入候选；两条单测锁定这两个行为。
- 复跑 `run_4bc26c11dbb2` COMPLETED：5 candidates → 5 works（5 verified），2 篇读取、
  0 失败；`scripts/mvp1_acceptance.py` **12/12 PASS**。memo 25,940 字符，361 claims /
  352 supported，15 条 assessment（5 SCOPE / 6 COMPL / 4 INSUFF）。

该复测只验证流程可跑通与产物可查，不改变第 3 节的效果指标口径。

## 5.2 全量读取复测：5/5 全文与两处假冲突修复（2026-12-06）

同一问题把 `--max-sources` 从 2 提到 5，先用 `run_29e583873f8c` 重跑：

- 5 candidates → 5 works（5 verified）；3 篇全文读取成功，2 篇失败，状态仍 `COMPLETED`。
- 相比 2 篇版本：claims **361 → 413**（supported **352 → 401**）、evidence
  **894 → 1,102**、memo **25,940 → 27,912** 字符；§36 验收仍 **12/12 PASS**。
- 未读的两篇有明确失败原因，不是静默丢弃：WaveDM 34.6 MB 在早期速率窗口被估算为
  约 1,484 s，超过 900 s 预算；Learning Continuous 44.8 MB，超过 40 MB 单文件上限。
  两条都写入 `FAILURE` 事件与 memo 的 “Sources that could not be read”。
- 该轮还触发 2 条 L3 方法描述拒绝（`METHOD_POINT_UNLOCATABLE` /
  `METHOD_DESCRIPTION_REJECTED`），是定位/支持校验拦截，不是供应商失败。

实测同一 arXiv 链接当前可达约 400–900 KB/s，说明 20 s 窗口的 ETA 外推会把可读大 PDF
误杀。用 50 MB / 1,800 s 的临时预算把两篇 PDF 显式抓入 `data/pdfs` 缓存并校验
（WaveDM 34,611,746 B、Learning Continuous 44,844,344 B），再跑 `run_202b8ea3c75f`：
缓存命中，**5 fetched / 0 failed**，claims **718 / 697 supported**、evidence **1,990**、
memo **61,742** 字符、49 条判定、§36 验收 **12/12**。这 49 条里有 2 条
`EXPERIMENTAL_INCOMPATIBILITY`，逐条回原文后确认都是**假冲突**：

- `c_6b6cabd07e35` 原文是 “noise level σ=50 … 28.44 dB on Set12”，但 `Set12` 不在数据集
  词表，identity 继承了章节的 `urban100`，于是和 Urban100 的 30.22 dB 被当成同基准比较。
- `c_962c4d16d24f` 原文是 “0.53 dB and 0.65 dB”，`c_1cf189710735` 是 “gains of 1.08 dB
  and 1.33 dB … under three- and five-degradation settings”；后者是设置级平均增益，却
  继承了章节的 `rain100l,sots`，被当成同一数据集读数。

修复：`lexicon.py` 的 `DATASETS` 增加 `Set12`；`claims.py` 新增 `_SETTING_LEVEL`，在句子
没有显式数据集时清空设置级句子的继承数据集（有显式数据集仍以显式为准）。补 3 条回归
测试（Set12 识别、设置级不继承、显式数据集优先）。用同一 5 篇缓存重跑
`run_5d5a25522b97`：

- 5 fetched / 0 failed；claims **718 / 697 supported**、evidence **1,990** 不变。
- 判定 **49 → 48**，`EXPERIMENTAL_INCOMPATIBILITY` **2 → 0**；分布为
  **30 SCOPE / 12 COMPLEMENTARY / 6 INSUFFICIENT**。原来的一条假实验冲突归入
  COMPLEMENTARY，另一条不再构成可比对。
- memo **63,692** 字符（判定文案随分布变化），§36 验收 **12/12 PASS**
  （1,990/1,990 偏移切回、12/12 report claim 链完整）。

边界：5/5 全文仍是缓存辅助下的结果，产品默认 `MAX_BYTES=40 MB`、`MAX_SECONDS=900`
未改；真实网络下 40 MB 以上的 PDF 仍可能被预算拒绝。`citation_support` /
`contradiction_recall` 的状态不因读取篇数增加而改变。

## 5.3 再扩 3 篇：8/8 全文与两类假冲突修复（2026-12-06）

把 `--max-candidates` / `--max-sources` 提到 8，在原有 5 篇外新增 ClusIR、ImIR、
Uformer。首轮 `run_97d89ed168b8` 读入 7 篇、ClusIR 失败（33.2 MB，早期速率窗口估算
约 1,494 s，超过 900 s 预算）；7 篇仍产出 **2,667 evidence / 937 claims（908
supported）**，§36 验收 **12/12**，但出现 1 条假冲突：

- ImIR 的 “17.7 dB zero-shot and 24.7 dB after adaptation”（dehazing）与
  “21.3 against 16.3 dB”（low-light）是两个任务的绝对分数，却被 `_delta_facts` 仅凭
  句中的 “improves/margin” 读成 `psnr_delta=17.7` 与 `16.3`，配成同基准。

先修 `quantitative.py` 的 delta 单值回退：数字必须紧邻 “by / gain is / gain of” 等
delta 语境，句中出现 gain 词不再足以把附近绝对分数标成 delta；补 1 条回归测试
（gain 词不污染绝对分数）。用 50 MB / 1,800 s 预算把 ClusIR 抓入缓存
（33,190,351 B，sha256
`57a90e43c498c17986a7e5bc4eef915fa7123e66d9d423e40557c9e8fc9e601a`），
`run_1505a9d0a4d7` 做到 **8 fetched / 0 failed**，但 81 条判定里仍有 1 条假冲突：

- ClusIR 的 “best SSIM (0.919)”与 “gains … attaining +0.015 and +0.024 SSIM”被读成
  `ssim=0.919` 与 `ssim=0.024`；后者是带符号的增益，且继承了章节的 CBSD68。

再修：把显式带 `+/-` 的数字识别为 delta；补 1 条回归测试（带符号 SSIM 增益）。
最终复跑 `run_4e5c90b987d2`：

- **8 fetched / 0 failed**；claims **1,080（1,050 supported）**、evidence **3,084**、
  memo **76,079** 字符，§36 验收 **12/12 PASS**（3,084/3,084 偏移切回、12/12 report
  claim 链完整）。
- 判定 **81** 条：**55 SCOPE / 16 COMPLEMENTARY / 10 INSUFFICIENT / 0
  EXPERIMENTAL_INCOMPATIBILITY**；两类假冲突均已消失。
- 新增 3 篇带来的证据与 claims 全部进入同一 `claim → evidence → chunk → source
  version` 链；来源读取失败不再静默，仍写入 `FAILURE` 事件与 memo。

边界同 5.2：8/8 仍是缓存辅助结果，产品默认 40 MB / 900 s 未改；这次扩容只增加证据
覆盖，不改变 citation_support / contradiction_recall 的 `NOT_MEASURED` 状态。

## 5.4 数值硬约束与表格截图复核（2026-12-07）

在提取层增加硬约束：PSNR 绝对值 5–100、SSIM 0–1、PSNR delta ≤ 50、SSIM delta ≤ 1；
`t=` / `σ=` / `level` / `step` / `scale` 等上下文数字不作为指标值；一个 evidence 中
只要出现一个不可能值，整条 facts 丢弃；`PSNR/SSIM of 32.68/0.922` 按两个指标拆开。
用 8 篇缓存 PDF 复跑 `run_adc2b5b5ce02`：claims **1,081 / 1,051 supported**、
evidence **3,084**、判定 **72** 条（48 SCOPE / 16 COMPL / 8 INSUFF / 0 EXP）、
memo **70,009** 字符；§36 **12/12**。硬约束前该版本命中 **15 条**不可能数值
claim，硬约束后 **0 条**。

随后把 PDF 整表文本隔离出 prose claim（`looks_like_table_dump` → TABLE
evidence），复跑 `run_a6a8be909fc0`：

- **19 个** flattened table chunk 被隔离，表格 evidence 的 claim 数为 **0**；
  claims **1,062 / 1,032 supported**、memo **57,261** 字符、判定仍 **72** 条
  （48 SCOPE / 16 COMPL / 8 INSUFF / 0 EXP），§36 **12/12**。
- 硬约束后不可能数值仍为 **0**；72/72 判定仍是同源配对，跨来源 0；因此
  `contradiction_recall` 仍是 `NOT_MEASURED`，不能把“0 EXP”升级成跨论文
  矛盾能力。
- 表格型 claim 的原始页面截图包：
  `reports/mvp1-flowtest-15-hygiene-local/table-screenshot-review.html`（15 条，
  来自隔离前 run，本地 gitignored）；复核记录见
  `2026-12-06-mvp1-eight-source-audit.md`。截图是审验材料，不是行级解析。
- 实时检索在此期间两次返回 0 candidates，本轮 8/8 是缓存 PDF 的本地复跑，
  不代表实时发现链已恢复。

## 5.5 PDF 表格行 schema（第一版，2026-12-07）

`pymupdf4llm` 的页级 markdown 先恢复 pipe grid；`documents/pdf_tables.py`
只在表头能给出“一列一个指标”、数据行有明确方法列、行值与列数对齐时生成
`TableBlock` / `TableRow`。8/8 复跑 `run_d8cd44eb896a`：

- **22 行 / 116 条 table facts**：Uformer Table 1（SIDD/DND，9 行）、Table 2
  （GoPro/HIDE/RealBlur-R/RealBlur-J，11 行）、Table 8（window shift，2 行）。
- evidence **3,106**（19 隔离 TABLE + 22 结构化 TABLE 行 + 3,065 TEXT）；
  claims 仍 **1,062 / 1,032 supported**、72 判定（48/16/8/0）、memo **67,812**
  字符、§36 **12/12**。
- 表格行只进 evidence / quantitative facts，不生成 claim；`claim → evidence`
  链没有因表格行改变。
- 明确拒绝：ClusIR Table 3 的“逐列最优方法”排行榜（一行不是同一方法）、
  Uformer Table 5/6/9 的转置表、WaveDM / Learning Continuous / ImIR 等跨行
  合并表头。它们保留整表文本与截图审验，不猜行。
- 因此这一步是“可对齐表开始有行级 facts”，不是“PDF 表格语义完成”。剩余
  表需要专用表格 OCR/视觉模型，或逐表人工 ground truth。

## 6. 复现

```powershell
# 机械核对（任意 COMPLETED run）
$env:PYTHONPATH='src'
D:\Anaconda\python.exe scripts\mvp1_acceptance.py --db reports\mvp1-final\live.db
D:\Anaconda\python.exe scripts\mvp1_acceptance.py --db reports\bench-p8-ros5-cmp3\bench.db

# 五题基准
$env:RESEARCHOS_DATABASE_URL='sqlite:///D:/ResearchOS/reports/bench-p8-ros5-cmp3/bench.db'
D:\Anaconda\python.exe -m research_os.cli bench --task aioir_001 --task aioir_002 `
  --task aioir_003 --task aioir_004 --task aioir_005 --out reports\bench-p8-ros5-cmp3
```

## 7. 不能说什么

- 不能说 12/12 等于“系统结论正确”：它只核对产物存在与证据定位，不判语义支持。
- 不能说 95.4% 是 citation correctness：它来自全文判官，最新人工盲审门禁失败。
- 不能说 contradiction recall 是 0%：本语料没有可判的正例，指标是 `NOT_MEASURED`，
  不是 0 召回。
- 第 1 节的规范 live run 只读了 5 篇中的 2 篇，`max-sources` 是人为压小的预算；
  第 5.2–5.4 节的 5/5、8/8 是缓存命中后的补证复测，不要混为同一个成本/覆盖口径。

# ResearchOS 运行逻辑审验与问题清单

审验日期为 2026-11-29，基于本地工作树及其 `80b708f` 基线。以下六项均为待修复问题。v3.6 的评分口径、规则冲突和复现入口需要在定稿重测前解决。CLI 退出码问题会影响日常批处理，可独立修复。

## 当前运行逻辑

- 本地 `run --source` 与 FastAPI `POST /research` 走同一条执行链。文档加载后分块入库，系统抽取带原文偏移的证据，构建主张与支持关系，评估矛盾并生成 Markdown memo。`inspect-claim` 可按主张查回原文、字符范围和内容哈希。 [CLI](../../src/research_os/cli.py#L29) · [FastAPI](../../src/research_os/main.py#L62) · [执行链](../../src/research_os/orchestration/supervisor.py#L491)
- 在线 `run --live` 先检索、合并、核验并保存来源，再按预算下载和解析可读 PDF，最后接入同一条证据链。HTML 预览单独记录，PDF 解析成功才计入深读。 [深读实现](../../src/research_os/orchestration/supervisor.py#L867)
- `bench` 用任务清单和固定语料运行主链并生成 scorecard。报告合成脚本另行读取已有 run，默认离线，可显式启用 LLM。P3c v3.6 通过独立的标注、裁决和评分流程验证证据支持规则。 [基准入口](../../src/research_os/cli.py#L274) · [报告合成](../../scripts/render_p3_synthesis.py#L33) · [v3.6 运行记录](p3c_heldout_v35/v36_protocol/RUN_LOGIC_v36.md)

## 待修复问题

### 1. 高 · v3.6 评分器沿用旧门槛，且未校验交付条件

**触发与实测。** 用同一份历史 AG2 作答复算，评分器报告对旧 retest 的 κ 为 **0.8913**，对当前 context rev3.1 的 κ 为 **0.5812**，分处 0.6 两侧。定稿要求以 context 基准判过线，评分报告仍写“对 retest κ ≥ 0.6”。另外，把临时作答的 30 条标签全部改为 `cannot_determine` 并去掉 `sheet_sha256`，评分器仍正常生成结果。 [定稿规则 §4](../../reports/p3c-human-blind-v35/v36_protocol/BOUNDARY_RULES_v36_final.md#L132) · [评分脚本](p3c_heldout_v35/v36_protocol/score_calibration30_v2.py#L27)

**影响。** 旧口径分数容易被用来放行定稿重测。当前脚本只计算统计量，全文预读记录、fact card、表哈希及无法判断条数等交付要求仍依赖人工核验。缺少 rev3 基准文件时，脚本还会回退到旧口径。

**修复验收。** 用同一份已明确版本的 context 基准计算过线结果，旧 retest 作为诊断列保留。过线判定同时检查 κ ≥ 0.6、D1 错误为零及 `cannot_determine ≤ 8`。缺基准、缺表哈希或缺 SOP 要求的交付材料时，给出明确错误。复用上述两份作答，分别验证新旧分数分处门槛两侧以及不合格输入被拒收。

### 2. 高 · CAL2-03 的定稿示例与裁决冲突

**触发与实测。** `CAL2-03` 的 evidence 描述 D4RL 任务如何组合次优轨迹，claim 断言 CQL 的阈值取值和调参范围。定稿 C3 用同节上下文给出可判 `supported` 的示例，2b 按独立命题错位判 `unsupported`，最终裁决也判 `unsupported` 并引用 Table 7 的反证。 [定稿 2b](../../reports/p3c-human-blind-v35/v36_protocol/BOUNDARY_RULES_v36_final.md#L45) · [C3 示例](../../reports/p3c-human-blind-v35/v36_protocol/BOUNDARY_RULES_v36_final.md#L112) · [最终裁决](../../reports/p3c-human-blind-v35/calibration/v2/adjudication/adjudication_13_sp_final.md#L14)

**影响。** 标注者沿定稿的不同段落执行就能得出不同答案，分歧会被混入重测的一致性统计。

**修复验收。** 在规则、SOP、示例与冻结基准里统一该案例。让标注者能从规则判断何时上下文补充的是同一结论，何时只是在论文别处找到独立命题。

### 3. 高 · v3.6 复现入口依赖本机目录和未纳管文件

**触发与实测。** 运行记录列出的 `docs/evaluation/p3c_heldout_v35/v36_protocol/` 下缺少规则和 SOP，现存副本位于 Git 忽略的 `reports/`。评分器把根目录固定为 `D:\ResearchOS\reports\p3c-human-blind-v35`，rev3.1 基准和当前 v3.5 参考包也在该目录下。 [复现入口](p3c_heldout_v35/v36_protocol/RUN_LOGIC_v36.md#L151) · [忽略规则](../../.gitignore#L23) · [评分脚本路径](p3c_heldout_v35/v36_protocol/score_calibration30_v2.py#L13)

**影响。** 在其他 checkout 中按交接文档找不到定稿文件，也无法直接调用同一版评分流程。

**修复验收。** 记录实际可取用的规则、SOP、评分器和冻结输入来源。评分入口从调用方指定或仓库派生路径。在另一个目录按交接说明完成一次离线复算，核对基准版本、输入哈希与统计量。作答、评分键和其他材料仍按既有标注隔离要求提供。

### 4. 中 · rev3.1 逐条标签来源被统一误写

**触发与实测。** `_sync_rev31.py` 在第二轮遍历时复用上一轮留下的 `src`，使 13 条 `expect_source` 都成为 `ai_adjudicated_owner_adopted`。逐条核对后，实际只有 6 条为用户采纳 AI 建议后的标签覆盖，另 7 条保留用户原判。现有 `owner_override` 标记仍只出现在 6 条上。 [同步逻辑](../../reports/p3c-human-blind-v35/calibration/v2/_sync_rev31.py#L56) · [基准 JSON](../../reports/p3c-human-blind-v35/calibration/v2/_v36_expect_rev3.json) · [裁决总表](../../reports/p3c-human-blind-v35/calibration/v2/adjudication/adjudication_13_sp_final.md#L9)

**影响。** 按来源字段追溯时会把保留用户原判的项也统计成 AI 裁决覆盖。该字段错误未改变标签和本次复算分数。

**修复验收。** 同步时按当前 `cal_id` 取来源，核对每条标签和步骤与裁决 JSON 一致。复算后确认仍为 6 条覆盖、7 条保留，30 条基准标签及相应分数一致。

### 5. 中 · 本地 CLI 失败时返回退出码 0

**触发与实测。** 在临时 SQLite 数据库下，执行 `research-os run --question "What results does the evaluation report?" --source missing.md`，其中 `missing.md` 不存在。输出为 `status: FAILED`、`report: (none)`，进程退出码为 **0**。本地分支打印状态后落到公共的 `return 0`。 [CLI 返回逻辑](../../src/research_os/cli.py#L70) · [主流程失败分支](../../src/research_os/orchestration/supervisor.py#L528)

**影响。** 依赖退出码的脚本会把载入失败当成成功，后续可能读取不存在的 memo。

**修复验收。** 所有本地源均无法载入时，保留明确的失败状态并返回非零退出码。用有效文件验证成功返回 0。另验只创建 run 的调用仍按现有接口返回。

### 6. 低 · README 的五任务命令实际选择二十个任务

**触发与实测。** README 在“五个 AIOIR 任务”下给出 `bench --tasks benchmarks/tasks --out reports/bench --controls`。调用同一任务选择函数确认，它会加载目录里的全部 **20** 个任务，其中核心任务是 `aioir_001` 至 `aioir_005`。 [README](../../README.md#L74) · [任务选择](../../src/research_os/benchmark/runner.py#L232)

**影响。** 读者照示例会运行更大的批次，产物规模和指标分母可能与五任务历史记录不同。

**修复验收。** 五任务示例通过重复 `--task` 显式选中五个核心任务，或将章节和示例说明改为实际覆盖的二十任务口径。

## 修复状态（2026-11-29 本轮）

1. **评分器（高）**：已改为 `docs/evaluation/p3c_heldout_v35/v36_protocol/score_calibration30_v2.py`（`--base` 可移植）。只对 rev3.1 判过线：context κ ≥ 0.6、已知 D1 三例 3/3 `unsupported`、`cannot_determine ≤ 8`；旧 retest 仅诊断。缺基准、缺 `sheet_sha256`、缺 `paper_read`/`fact_card`、作答不全直接报错。实测 AG2：context **0.5812 FAIL** / retest 0.8913（旧口径过线）；AG3：0.5745 FAIL / 0.7778；合成 rev3.1 作答 κ=1.0 PASS。
2. **CAL2-03 示例（高）**：`BOUNDARY_RULES_v36_final.md` 的 C3 已改为 `unsupported` 定例：上下文只给 threshold 定义/取值，属另一命题；Table 7 反证。§0.0、修订 3 与 SOP §4 第 2 条统一为「2b 证据错位」；rev3.1 基准该条为 `unsupported`。
3. **复现入口（高）**：规则、SOP、评分器已落到 `docs/.../v36_protocol/`；新增 `REPRO_MANIFEST_v36.md` 记录冻结输入哈希。`--base` 指向复制出来的 `reports/p3c-human-blind-v35`，在临时目录复算 AG2 得 context 0.5812 / retest 0.8913，与仓库内一致。
4. **rev3.1 来源（中）**：`_sync_rev31.py` 改为逐条取 `FINAL[cid]` 的标签来源与步骤来源；重新从 rev3.0 同步。13 条现为 **6 条 owner 覆盖 / 7 条保留用户标签**；标签与修复前完全一致，30 条分数不变（retest 22/30、κ 0.5789）。
5. **CLI 退出码（中）**：`_cmd_run` 本地分支在 `status != COMPLETED` 时返回 1；仅创建 run 仍返回 0。实测缺失文件 `status: FAILED` + `exit=1`，有效文件 `status: COMPLETED` + `exit=0`；新增回归用例，CLI + vertical slice 共 6 tests passed。
6. **README 五任务（低）**：示例改为重复 `--task aioir_001…005`；`select_tasks` 实测只加载 5 个任务。

## 已核验的结果与状态

同一份 A_v6 判官输出在两个参考集上的离线复算如下。标签分布依次为 `supported / partial / unsupported`。 [历史验收](2026-11-22-p8-p3c-v35-acceptance.md) · [当前参考集与复现探针](p3c_heldout_v35/v36_protocol/RUN_LOGIC_v36.md#L125)

| 参考集 | 标签分布 | 一致项 | κ | `unsupported` 召回 |
|---|---|---|---|---|
| v3.5 历史共识（原门禁） | 44 / 23 / 13 | 75/80 | 0.8952 | 11/13 |
| v3.5 重跑参考（三代理共识 + 用户签核） | 39 / 13 / 28 | 64/80 | 0.6846 | 14/28 |

历史 v3.5 `PASS` 对应原参考集。30 条单人复现探针对重跑参考为 **19/30、κ 0.4608**。rev3.1 与旧 retest 的 **22/30、κ 0.5789** 衡量参考集之间的差异。v3.6 的 13 条验证只有 AG3 提交了完整作答，定稿后的 30 条重测尚未启动。报告引用支持仍处于筛查口径，P8 仍为 `PARTIAL`。 [HD-046](../../human_decision.md#L561) · [架构快照](../../architect.md#L9) · [运行状态](p3c_heldout_v35/v36_protocol/RUN_LOGIC_v36.md#L115)

本轮在临时目录完成本地 CLI 与引用追溯实跑，**64 项定向离线测试通过**。全量测试在受限环境中停于 Windows `asyncio` 的本机回环初始化，README 的 **982 passed / 2 skipped** 为历史验收结果。此次审验依据本地代码、离线夹具和已有标注产物。

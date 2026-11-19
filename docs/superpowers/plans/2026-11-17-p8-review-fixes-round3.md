# P8 审验修复（第三轮）：计划与处置记录

- **基线**：HEAD `c3db117`；工作树携带 round2 的未提交改动（本轮在其上继续，不 commit）
- **解释器（唯一验收证据）**：`D:\Anaconda\envs\reOS\python.exe`（3.12.15，pytest 9.1.1）
- **分工**：测试子任务（红用例）→ 编码子任务（`src/`）→ 独立验证子任务（只读主仓库，变异/红重现只在 `.pytest_tmp_p8mut3/` 副本）；本轮因 `memo_chars` 两次不等，测试与编码各追加了两批补丁，共 3 轮红→绿，验证方复验 3 次
- **不 commit、不改审验报告既有结论、不动 `data/`、不动 `reports/bench-p8` 与 `reports/bench-p8-round2`**

---

## 1. 范围与不做清单

**改**：`memo` 的矛盾段/定位/方法段的跨运行确定性；`documents_read` 不再把目录计为文档；`runner` 批次隔离边界覆盖 `create_run`/`score_run`；CLI `--task-id` 别名；一处测试的可移植性与全局状态；过期文档数字。

**不改**（仍为未测，不产生数字）：Baseline A/B 真实执行、`citation_support` 人工判定、`method_acquisition` L1–L4、`contradiction_recall`、token 成本、`conclusion→claim` 一跳。

**不碰**：`reports/bench-p8`（27 个受保护文件哈希/mtime 全等）、`reports/bench-p8-round2`、`data/`、`benchmarks/tasks/*.json`、审验报告既有结论。无新依赖/表/列/迁移（`git diff -- pyproject.toml src/research_os/storage/ src/research_os/domain/` 为空）。

---

## 2. 逐项处置与证据

### 2.1 P1 `memo_chars` 跨运行不可复现（本轮主项）

**现象**：同一任务两次 bench，001 `203035 → 203159`、003 `233063 → 233611`。差异集中在 Contradictions 段（001 18,938→19,062；003 19,916→20,464）；001 Scope 27 条、003 Scope 31 / Complementary 22 / Insufficient 87 条，均超过 20 条展示上限。

**根因（逐层挖出，非一次到位）**：
1. `_render_contradictions` 按 `graph.assessments` 原序累积后 `items[:20]` 直接截断 → 选中集合随输入顺序漂移。
2. `_claim_location` 取 `supports[0]` → supports 存储顺序决定展示哪条证据。
3. `assess_pair` 的 A/B 方向由 `pair_candidates` 按 claim uuid 排序决定 → 跨运行翻转，`explanation`（"dataset differs: X vs Y"、"direction not stated on side A"）与 location 行镜像，两侧长度不同 → 字数漂移。
4. 内容完全并列的 assessment 在 cap 边界仍由 claim uuid 兜底 → 子集漂移。
5. `identity_key` 的 subject 为 `self@sv_<uuid4 hex[:12]>`（`models.py:36-37`），排序首位含每轮新 hex → 来源簇顺序跨运行翻转（001 残余 251 字符的直接原因）。
6. Methods 段按 `source_version_id` 顺序渲染 → 跨运行置换（字数守恒，但不可复现）。

**处置**（全部在 `src/`，显示文案与 cap 均未放宽）：

| 位置 | 改动 |
|---|---|
| `src/research_os/research/contradiction.py:62-78` | 新增 `_claim_order_key = (identity_key, scope, conditions, text, id)`；id 只对完全同内容 claim 兜底 |
| `src/research_os/research/contradiction.py:196` | `assess_pair(a,b)` 入口按该键规范化 A/B 后再进级联，`explanation` 与存储端点永久一致；**未改** `pair_candidates:96` 的 id 排序（既有测试锁定） |
| `src/research_os/reporting/memo.py:420-476` | `_SOURCE_ID_RE` / `_stable_source_key`（title/doi/arxiv_id/url/local_path/version）/ `_stable_source_string`（sha1 前 12 hex，等宽）/ `_normalize_identity_key`（排序用归一化，展示原串不动） |
| `memo.py:479-491` | `_claim_content_key` = (归一化 identity_key, text) |
| `memo.py:493-509` | `_support_location_key(graph, ev)` = (rank, section, char_start, char_end, text, 稳定来源串)；`_claim_location_key` 与 `_claim_location` 共用同一把尺（`memo.py:524`、`:592`） |
| `memo.py:435-470` | `_ordered_endpoint_ids`：按内容→位置阶梯规范化展示端点，不回写存储 |
| `memo.py:475-503` | `_assessment_content_key`：pair 内容 → explanation → confidence → 两端 location 键 → claim id（仅最后兜底） |
| `memo.py:550` + `:556` | 同类型先排序再 `[:20]`；`… N more` 行保留 |
| `memo.py:272-286` | Methods 段按 `(title, name, 稳定来源)` 排序，仅改顺序 |

**测试（`tests/`，逐条给行号）**：

| 测试 | 文件:行 | 锁什么 |
|---|---|---|
| `test_contradiction_rendering_is_identical_for_reversed_input` | `tests/unit/test_memo_contradictions.py:87` | 25 条同类型正序/反序渲染逐字一致；截断仍在 |
| `test_claim_location_is_stable_when_supports_are_reordered` | `…test_memo_contradictions.py:121` | 两条 support 反序 → A 行 location 逐字相同 |
| `test_claim_location_single_support_is_unchanged` | `…test_memo_contradictions.py:140` | 单 support 输出不变（防回归） |
| `test_capped_ties_are_broken_by_location_not_by_claim_id` | `…test_memo_contradictions.py:218` | 内容并列时按端点证据位置选出同一 20 条（两套等宽 id 模拟两轮） |
| `test_capped_subset_is_stable_when_source_ids_are_regenerated` | `…test_memo_contradictions.py:319` | `identity_key` 内嵌的 `sv_<hex>` 重生成、字典序倒置时 cap 子集不变 |
| `test_assessment_orientation_is_content_canonical` | `tests/unit/test_contradiction_cascade.py:242` | `assess_pair(a,b)` 与 `(b,a)` 的 `claim_a_id/claim_b_id/explanation` 全等 |

**bench 证据**：`reports/bench-p8-round3/final2-a` 与 `final2-b` 两次独立 run，5 任务 `memo_chars` **逐任务差值 0**（见 §4）。

### 2.2 P2 `documents_read` 把目录计成文档

- `src/research_os/benchmark/metrics.py:518-532` `_reachable_local_path` 由 `exists()` 改为 `is_file()`，docstring 写明"A directory is not a document"；note 文案未动（仍写明 local 是供料数、不是 discovery）。
- 测试：`tests/unit/test_benchmark_round3_fixes.py:135 test_documents_read_does_not_count_a_directory`（目录 → 0，红转绿）；`:148 test_documents_read_counts_a_real_file`（真实文件 → 1，防 `is_file` 恒 False 的绕过）。

### 2.3 P2 测试可移植性与全局状态

- `tests/integration/test_benchmark_run.py:290 test_bench_cli_defaults_to_out_scoped_db_and_never_writes_repo_db` 重写：目标库改用 `from research_os.benchmark.tasks import REPO_ROOT` 定位，不再硬编码 `D:\ResearchOS`；CLI 改为**子进程**运行（`sys.executable -m research_os.cli`，cwd=REPO_ROOT，`PYTHONPATH=REPO_ROOT/src`），彻底不触碰本进程全局引擎，删除 finally 里的 `init_db` 回切。
- 断言保留：`returncode == 0`、`out/bench.db` 存在、stdout 含 `scorecard:`、仓库库 `(存在性, st_size, st_mtime_ns)` 前后全等。

### 2.4 P1 文档解释器证据错误（已更正）

- `docs/superpowers/plans/2026-11-17-p8-review-fixes-round2.md` §1 解释器行、§5 全量命令/计数注记、§5 bench 注记：改以 `D:\Anaconda\envs\reOS\python.exe`（3.12.15 / pytest 9.1.1）为验收证据，注明初版 `D:\Anaconda\python.exe`（3.13.5）证据链作废；`600 passed / 602 collected / 2 skipped` 的结论在 reOS 上复核成立。

### 2.5 P2 文档数字过期（已更新）

| 文件 | 更新 |
|---|---|
| `docs/evaluation/2026-11-17-p8-benchmark.md` | 测试基线 571 → **613 collected / 611 passed / 2 skipped**（reOS）；§2 表 5 任务 memo chars 换成 round3 值、合计 **900,355**；"899,872 / 10.6%" → "900,355 / 约 10.7%"；wall clock 列保留首跑值并加注"受负载影响，round3 复跑 4.10/1.22/4.22/1.02/1.25，不作稳定性指标" |
| `architect.md:12` | "571 passed / 2 skipped" → "611 passed / 2 skipped / 613 collected（reOS 3.12.15 / pytest 9.1.1）" |
| `architect.md:227` | 该行 P8 记录里 571/573、899,872 同步为 611/613、900,355，并指向 round3 文档 |
| `human_decision.md:274/280/283` | 同上（1,004 claims、900,355 memo 字符；532 → 611/613） |

### 2.6 P2 批次隔离边界不完整

- `src/research_os/benchmark/runner.py:64-95`：`create_run` → `run_vertical_slice` → `score_run` 纳入**同一个** try/except；`stage` 记录阶段，任一抛出 `session.rollback()` 并返回 `RUN_FAILED`，`error = f"{stage}: {ExceptionType}: {message}"`。
- **判断说明**：按主审要求把 `score_run` 也纳入隔离（批次不因单任务评分异常中断）。未静默吞掉：错误串带阶段前缀，能把"评分器 bug"与"任务失败"在产物里区分开。
- 测试：`tests/unit/test_benchmark_round3_fixes.py:166 test_create_run_failure_is_isolated_to_the_task`、`:205 test_score_run_failure_is_isolated_to_the_task`，均断言第一个任务 `RUN_FAILED` 且 error 含阶段名与异常文本、第二个任务 `MEASURED`。

### 2.7 P2 可选：`--task-id` 别名（已做）

- `src/research_os/cli.py:333`：`--task` 与 `--task-id` 共用 `dest="task"`，保留 `--task` 兼容，`--tasks` 未动。
- 测试：`tests/unit/test_benchmark_round3_fixes.py:245 test_bench_cli_accepts_task_id_alias`（红：argparse `unrecognized arguments` → 绿）。

---

## 3. 红 → 绿记录（三轮，命令与结果）

解释器统一 `D:\Anaconda\envs\reOS\python.exe`，`--basetemp` 均落在仓库内，未覆盖 `pyproject.toml` 的 addopts。

**第一轮（memo 排序/定位 + benchmark 三处）**

```
pytest -q --basetemp=.pytest_tmp_r3memo tests/unit/test_memo_contradictions.py
→ 2 failed, 4 passed
  · test_contradiction_rendering_is_identical_for_reversed_input
    At index 10 diff: '- variant 25' != '- variant 01'
  · test_claim_location_is_stable_when_supports_are_reordered
    '- A: `c1` — sv_b · 7.2 · chars 120-260' vs 'sv_a · 4.1 · chars 0-80'

pytest -q --basetemp=.pytest_tmp_r3bench tests/unit/test_benchmark_round3_fixes.py tests/integration/test_benchmark_run.py
→ 4 failed, 17 passed
  · test_documents_read_does_not_count_a_directory  assert 1 == 0（metrics.py:531 exists）
  · test_create_run_failure_is_isolated_to_the_task   RuntimeError 穿透批次（runner.py:66）
  · test_score_run_failure_is_isolated_to_the_task    RuntimeError 穿透批次（runner.py:84）
  · test_bench_cli_accepts_task_id_alias              SystemExit 2（cli.py:333）
```
修复后：三文件 **27 passed**；全量 **608 passed / 2 skipped**。

**第二轮（A/B 方向与并列键；复验发现 001 仍差 251）**

```
pytest -q --basetemp=.pytest_tmp_r3b tests/unit/test_contradiction_cascade.py tests/unit/test_memo_contradictions.py
→ 2 failed, 30 passed
  · test_assessment_orientation_is_content_canonical   assert 'claim-rain100h' == 'claim-sidd'
  · test_capped_ties_are_broken_by_location_not_by_claim_id
    At index 11: 'sv_a · 4.01 · chars 10-30' != 'sv_a · 4.30 · chars 300-320'
```
修复（`contradiction.py:196` 内容规范化；memo 端点 location 键与展示端点规范化）后：**610 passed / 2 skipped**。

**第三轮（`identity_key` 内嵌 `sv_<hex>`）**

```
pytest -q --basetemp=.pytest_tmp_r3c tests/unit/test_memo_contradictions.py
→ 1 failed, 7 passed
  · test_capped_subset_is_stable_when_source_ids_are_regenerated
    At index 11: 'sv_a · 4.01 · chars 10-30' != 'sv_a · 4.26 · chars 260-280'
```
修复（来源内容身份归一化、`_support_location_key` 稳定来源串、Methods 内容排序）后：**611 passed / 2 skipped**；两次 bench `memo_chars` 全 0 差值。

---

## 4. 全量与 bench（reOS）

**全量**：`& D:\Anaconda\envs\reOS\python.exe -m pytest`
- **613 collected / 611 passed / 2 skipped / 0 failed / 0 error**，退出码 0，约 31–40 s
- 2 条 skipped 为既有网络用例 `tests/integration/test_live_providers.py:29`、`:35`

**两次 `bench --controls`**（`reports/bench-p8-round3/final2-a` / `final2-b`，各自独立 `bench.db`）：

| task | memo a | memo b | a−b | round2 | facts a/b | unsup(major) a/b | citations a/b | docs | claims | trace | wall a/b (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 001 | 203313 | 203313 | **0** | 203159 | 3/3 · 3/3 | 0/24 · 0/24 | 211/211 · 211/211 | 3 · 3 | 217 | 195/195 | 4.10 / 3.98 |
| 002 | 158637 | 158637 | **0** | 158637 | 3/3 · 3/3 | 0/19 · 0/19 | 188/188 · 188/188 | 3 · 3 | 182 | 169/169 | 1.22 / 1.30 |
| 003 | 233268 | 233268 | **0** | 233611 | 3/3 · 3/3 | 0/28 · 0/28 | 246/246 · 246/246 | 3 · 3 | 243 | 223/223 | 4.22 / 3.74 |
| 004 | 146463 | 146463 | **0** | 146463 | 3/3 · 3/3 | 0/20 · 0/20 | 174/174 · 174/174 | 3 · 3 | 180 | 165/165 | 1.02 / 1.03 |
| 005 | 158674 | 158674 | **0** | 158674 | 3/3 · 3/3 | 0/19 · 0/19 | 188/188 · 188/188 | 3 · 3 | 182 | 169/169 | 1.25 / 1.24 |
| **合计** | **900355** | **900355** | **0** | 900544 | **15/15** | **0/110** | **1007/1007** | 15 | **1004** | **921/921** | — |

- 五格全 `MEASURED`；两 run 的 facts/unsup/citations/docs/claims/trace 分母逐项相同
- 掩码 `sv_<hex>` 与 claim id 后，5 任务 memo **有序逐行 diff 0 行**（不仅多重集一致）
- 与 round2 差 −189 字符：来自超 cap 分类排序后选中的 20 条与排列顺序变化，claims/citations 逐项相同，**非内容丢失**
- 对照未受影响：`control_concat` 15/15、5,632 claims、813,057 chars；`control_rag` 1/15、60 claims、12,270 chars
- 隔离：主库 `research_os.db` 跑前后 len 4,116,480 / mtime / sha256 `6C032D03…8150C4CC` 全等；`bench-p8`、`bench-p8-round2` 共 27 个文件哈希/mtime 全等

---

## 5. 变异探针（最终代码副本，固定集基线 67 passed）

| 探针 | 结果 | 失败清单 |
|---|---|---|
| 删 `verified` 检查 | 1 failed / 66 passed | `test_citation_locatability_requires_verified_source`（`test_benchmark_metrics.py:150`，断言 :155） |
| local `source_coverage` 恒 `MEASURED 1.0` | 2 failed / 65 passed | `test_source_coverage_na_in_local_mode`（`:248`）+ 第二证人 `test_run_local_task_scores_tiny_corpus`（`test_benchmark_run.py:72`） |
| `citation_completeness` 的 no-candidates 也算覆盖 | 1 failed / 66 passed | `test_critical_fact_missing`（`:220`，断言 :231） |

**3/3 killed**；每次恢复后复跑回 67 passed。探针 2 历来有第二证人（同一 local-NA 不变量的集成用例），非假探针。

---

## 6. 未完成项与风险（如实记档）

1. **第三条红线的红证据需细粒度变异**：`test_capped_subset_is_stable_when_source_ids_are_regenerated` 在"整文件回退 HEAD 版 memo.py"时不红——该夹具用固定 claim id（`c01…cN`），HEAD 的 id 兜底位在两次输入下恰好稳定；用**绕过 `_normalize_identity_key`、直连原始 `identity_key`** 的细粒度变异才红（1 failed）。因此它的红证据是"变异后红"，不是"HEAD 版红"。
2. **memo 逐字仍未跨运行相同**：claim id 与 `source_version_id` 是每轮新 uuid，memo 正文里的标识必然不同；本轮达成的是 **`memo_chars` 一致 + 掩码 id 后逐行一致**，不是字节级相同。不要把它写成"memo 完全可复现"。
3. **wall clock 不作稳定性指标**：两次 001 差 0.12 s、003 差 0.48 s，属机器负载。
4. **未测项一律保持未测**：Baseline A/B、`citation_support`、L1–L4、`contradiction_recall`、token 成本、`conclusion→claim` 一跳；本轮未为其产生任何数字。
5. **`data/` 不入版本库**：复现 bench 需先备 6 篇一手文件，否则 `CORPUS_MISSING`。
6. **未 commit**：`git status` 为 6 个 `src/` 修改、5 个测试文件修改、2 个新增测试文件与本轮文档；提交与否由主审决定。

---

## 7. 本轮文件清单

- `src/research_os/reporting/memo.py`、`src/research_os/research/contradiction.py`、`src/research_os/benchmark/metrics.py`、`src/research_os/benchmark/runner.py`、`src/research_os/cli.py`
- `tests/unit/test_memo_contradictions.py`、`tests/unit/test_contradiction_cascade.py`、`tests/unit/test_benchmark_round3_fixes.py`（新增）、`tests/integration/test_benchmark_run.py`
- `docs/superpowers/plans/2026-11-17-p8-review-fixes-round3.md`（本文件）、`docs/superpowers/plans/2026-11-17-p8-review-fixes-round2.md`（解释器更正）、`docs/evaluation/2026-11-17-p8-benchmark.md`、`architect.md`、`human_decision.md`
- 证据：`reports/bench-p8-round3/verification-round3.md`、`verification-summary.json`、`final2-a/`、`final2-b/`

**本文件不宣布"审验通过"**：判定权在主审。

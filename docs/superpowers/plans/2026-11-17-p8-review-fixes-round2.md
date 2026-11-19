# P8 审验修复（第二轮）：计划与处置记录

- **基线**：`master` @ `c3db117`（`feat(benchmark): add P8 offline evaluation harness with review fixes`），工作树在本轮开始前干净
- **审验依据**：`docs/superpowers/plans/2026-11-17-p8-evaluation-review.md`（13:02 打回）与主审给定的 7 条验收项
- **本轮定位**：只修报告中**仍可离线复核**的代码与测试缺口；不重开任何未测项。所有改动**未 commit**，主审复核后再决定提交
- **分工**：两个测试子任务（红用例 8 条 / 覆盖用例 21 条）→ 一个编码子任务（`src/research_os/benchmark/` 两文件）→ 一个独立验证子任务（只读主仓库，变异与红重现都在 `.pytest_tmp_p8mut2/` 副本）
- **解释器（2026-11-17 更正）**：项目指定解释器 `D:\Anaconda\envs\reOS\python.exe`（3.12.15，pytest 9.1.1）。本文件初版误写 `D:\Anaconda\python.exe`（3.13.5，pytest 8.3.4）为验证证据，属错误记录；`600 passed / 602 collected / 2 skipped` 的结论已在 reOS 上复核成立，`D:\Anaconda\python.exe` 只作辅助排查，不作为验收证据。`pyproject.toml` 的 `--basetemp=.pytest_tmp` 必须保留，用 `-o addopts=""` 会因系统 temp 目录拒写导致 `tmp_path` 集体报错

---

## 1. 范围与不做清单

**改**：`documents_read` 的相对路径口径、`citation_locatability` 的外层空白归一化、矛盾探针的未知指纹键校验、`method_acquisition` 的语料计数注释、`traceability` 的未测一跳说明；补审验报告 §6 的测试缺口。

**不改**（本轮不重开，也不假装已测）：
- Baseline A/B 的真实执行（无 LLM 凭据、无录制报告）
- `citation_support` 的人工/模型语义判定（仍 `NOT_MEASURED`）
- `method_acquisition` L1–L4（缺 6 篇 × 4 层冻结标注）
- `contradiction_recall`（缺冻结矛盾标注集）
- token 成本（`ResearchBudget` 无 token 字段）
- 表/列/迁移与依赖（`git diff -- pyproject.toml`、`src/research_os/storage/`、`src/research_os/domain/` 均为空）

**不碰**：`reports/`（既有 `bench-p8` 19 个文件哈希与 mtime 未变）、`data/`、审验报告既有结论、`benchmarks/tasks/*.json`。

---

## 2. 逐项处置（对应 7 条验收项）

| # | 验收项 | 改动位置 | 测试证据 |
|---|---|---|---|
| 1 | `documents_read` 相对 `local_path` 按仓库根解析、不可达不计、note 仍写 local 是供料数 | `src/research_os/benchmark/metrics.py:518-531` `_reachable_local_path`（528-530 相对路径拼 `REPO_ROOT`；526-527 空/不可达返回 False）；计数 `:563-565`；note `:567-570`（含 "supplied corpus … not a discovery outcome"） | `tests/unit/test_benchmark_review_fixes.py:84`（`monkeypatch.chdir(tmp_path)` 后仍计 1）、`:101`（不可达 → 0，note 含 "supplied corpus"）、`:114`（绝对路径 → 1，防回归） |
| 2 | citation 两侧同一外层归一化，内部仍逐字 | `metrics.py:225-233` `_span_text_matches`（`chunk_text[start:end].strip() == evidence_text.strip()`）；调用点 `:252-255`。`normalize_match_text` 未被引入 span 判定 | 正例 `test_benchmark_review_fixes.py:132`（首尾带空白的 span → passed 1/1）；负例 `:162`（内部 NBSP `\u00a0` 不放宽 → reason `offset text mismatch`） |
| 3 | "15 seed papers" 纠正为 5 任务共 6 篇 | `metrics.py:588-594`（`:592` "the six papers the five seed tasks share"）；`src/` 内已无 "15 seed" 字样 | `test_benchmark_metrics.py:319 test_method_acquisition_is_not_measured`（状态仍 `NOT_MEASURED`） |
| 4 | §6 测试缺口（逐条见 §4） | 新增 `tests/unit/test_benchmark_review_fixes.py`（8 条）；追加 `tests/unit/test_benchmark_metrics.py`（11 条）、`tests/unit/test_benchmark_tasks.py`（3 条）、`tests/integration/test_benchmark_run.py`（7 条） | 见 §4 映射表 |
| 5 | PDF 后端声明 + `traceability` 缺"结论→claim"一跳不得写成已测 | 文档见 §7；`metrics.py:682-686` note 明写 `the conclusion->claim hop is not tested (memo conclusion sentences carry no claim id)` | `test_benchmark_metrics.py:295 test_traceability_only_counts_supported`（分母行为不变） |
| 6 | 全量 pytest 通过；5 任务 `bench --controls` 不回退 | 见 §5 | 见 §5 |
| 7 | 三条变异探针仍可杀；本轮修复先红后绿 | 见 §3、§6 | 见 §3、§6 |

顺带补的一处（属验收项 4 的"tasks.py 校验"）：`src/research_os/benchmark/tasks.py:31-43` 新增单一来源白名单 `IDENTITY_FIELDS`（七个身份槽位），`tasks.py:88-101` 的 `ContradictionProbe._validate` 对 a/b 中任何非白名单键（含 `source_key`、`colour`）报 `ValueError` 并点名未知键；`metrics.py` 改为从 `tasks.py` 导入同一元组（`:21-27`、`:412-415`），避免任务加载与评分两份白名单漂移。

---

## 3. 红 → 绿记录（修复先行）

**红**（`src/` 保持 HEAD 版；在 `.pytest_tmp_p8mut2/repo` 副本上把两份 src 用 `git show HEAD:` 写回后实跑）：

```powershell
cd D:\ResearchOS\.pytest_tmp_p8mut2\repo
& D:\Anaconda\python.exe -m pytest -q --basetemp=.pytest_tmp_p8mut2\bt tests/unit/test_benchmark_review_fixes.py
```

结果：**4 failed / 4 passed**，退出码 1。失败项与断言原文：

| 测试 | 断言原文 |
|---|---|
| `test_documents_read_counts_relative_path_against_repo_root` | `:97 assert entry["value"] == 1` → `assert 0 == 1` |
| `test_citation_span_matches_after_outer_whitespace_strip` | `:157 assert check.passed == 1` → `assert 0 == 1`（reason `offset text mismatch`） |
| `test_probe_rejects_unknown_fingerprint_key` | `:199 Failed: DID NOT RAISE` |
| `test_probe_rejects_unknown_source_key_field` | `:208 Failed: DID NOT RAISE` |

**绿**（恢复当前版两份 src，同一命令）：**8 passed / 0 failed**，退出码 0。

其余 4 条在 HEAD 上即绿，作为边界锁：不可达不计入（`:101`）、绝对路径不回归（`:114`）、内部字符不放宽（`:162`）、合法身份字段不被误拒（`:216`）。

---

## 4. §6 测试缺口映射（测试名 / 文件:行）

| 缺口 | 测试名（文件:行） |
|---|---|
| citation 失败原因：无 `chunk_id` | `test_citation_fails_without_chunk_id`（`test_benchmark_metrics.py:343`） |
| chunk 不存在 | `test_citation_fails_when_chunk_not_stored`（`:354`） |
| 跨 source version | `test_citation_fails_across_source_versions`（`:365`） |
| 无偏移 | `test_citation_fails_without_char_offsets`（`:388`） |
| 越界 | `test_citation_fails_when_offsets_out_of_range`（`:408`） |
| source 不在 run | `test_citation_fails_when_source_not_in_run`（`:428`） |
| `RUN_FAILED`：run 不存在 | `test_score_run_run_failed_when_run_absent`（`test_benchmark_run.py:208`，断言 `metrics == {}` :213） |
| `RUN_FAILED`：非 COMPLETED | `test_score_run_run_failed_when_not_completed`（`:216`，notes 含 "not COMPLETED" :223） |
| 任务隔离：一个任务异常不中断批次 | `test_one_failing_task_does_not_abort_the_batch`（`:226`，第二个任务 MEASURED :248） |
| forbidden 正常命中 / 零违规 / 零分母 | `test_forbidden_claim_rate`（`metrics.py:305`）、`test_forbidden_claim_rate_zero_when_no_violation`（`:446`）、`test_forbidden_claim_rate_not_applicable_without_claims`（`:463`） |
| zero-claim / 无 facts / 无 probes / 无 supported | `test_unsupported_claim_rate_not_applicable_without_claims`（`:480`）、`test_citation_completeness_not_applicable_without_facts`（`:487`）、`test_contradiction_recall_without_probes_is_not_measured`（`:260`）、`test_traceability_not_applicable_without_supported_claims`（`:496`） |
| tasks.py：跨文件重复 task id | `test_load_tasks_rejects_duplicate_task_id_across_files`（`test_benchmark_tasks.py:127`；src `tasks.py:186`） |
| tasks.py：question 过短 | `test_task_question_too_short`（`:138`） |
| tasks.py：重复 fact id | `test_task_rejects_duplicate_fact_id`（`:148`） |
| tasks.py：探针引用未知键 | `test_probe_rejects_unknown_fingerprint_key` / `..._source_key_field`（`test_benchmark_review_fixes.py:198`/`:207`；src `tasks.py:94-101`） |
| memo 路径 `<out>/<task_id>/<run_id>.md` | `test_memo_lands_under_per_task_directory`（`test_benchmark_run.py:252`，`parent.name == task.id` :258） |
| CLI stdout 稳定子串 | `test_bench_cli_prints_stable_substrings`（`:262`，`task:`/`status: MEASURED`/`scorecard:` :282-284） |
| DB 隔离：不写默认 `research_os.db` | `test_bench_cli_defaults_to_out_scoped_db_and_never_writes_repo_db`（`:287`，`out/bench.db` :311，库文件前后快照一致 :315） |
| Baseline A 的 JSON 契约 | `test_baseline_a_prompt_json_contract`（`:318`，roles :321-323，必填键 `claims/text/source_key/quote` :325-326，"JSON only" :327） |

新增用例合计 **29 条**（8 + 21）。

---

## 5. 全量与 bench 证据

**全量 pytest**（主仓库，保留 addopts）：

```powershell
cd D:\ResearchOS; & D:\Anaconda\envs\reOS\python.exe -m pytest
```

- **collected 602 / passed 600 / skipped 2 / failed 0 / error 0**，退出码 0（reOS 3.12.15 / pytest 9.1.1 复核；汇总行正常回显）
- 对照基线 571 passed / 2 skipped / 573 collected：**+29 条新用例，零新失败**
- 2 条 skipped 为既有网络用例（`tests/integration/test_live_providers.py:29`、`:35`）
- 注记（2026-11-17 更正）：初版本段用 `D:\Anaconda\python.exe`（3.13.5）执行并以"progress marker 反推计数"作证据，该证据链作废；上述计数以 reOS 实跑为准

**5 任务 `bench --controls`**（写新目录，不动 `reports/bench-p8`）：

```powershell
cd D:\ResearchOS; $env:PYTHONPATH="D:\ResearchOS\src"
& D:\Anaconda\python.exe -m research_os.cli bench --tasks benchmarks/tasks --out reports\bench-p8-round2 --controls --db reports\bench-p8-round2\bench.db
```

注记（2026-11-17 更正）：该 bench 当日用辅助解释器执行，聚合数字不受解释器影响；round3 已用 reOS `D:\Anaconda\envs\reOS\python.exe` 重跑并复核（见 `2026-11-17-p8-review-fixes-round3.md`）。

| task | status | facts | unsupported(major) | citations | documents_read |
|---|---|---|---|---|---|
| aioir_001 | MEASURED | 3/3 | 0/24 | 211/211 | 3 |
| aioir_002 | MEASURED | 3/3 | 0/19 | 188/188 | 3 |
| aioir_003 | MEASURED | 3/3 | 0/28 | 246/246 | 3 |
| aioir_004 | MEASURED | 3/3 | 0/20 | 174/174 | 3 |
| aioir_005 | MEASURED | 3/3 | 0/19 | 188/188 | 3 |

- 聚合：**facts 15/15、unsupported(major) 0/110、citations 1007/1007**，五格全部 `MEASURED`，退出码 0，26.8 s
- 与 `reports/bench-p8/scorecard.md` 程序化比对 15 行（含两条对照）的 facts / unsupported / citations / status：**0 处差异**
- `documents_read` 口径变化**未改变 bench 数字**：任务 JSON 写相对路径，`runner.py:68` 经 `resolved(REPO_ROOT)` 转成绝对路径后才入图，故 `cost_report` 收到的仍是绝对路径；新口径只影响直接构造 `RunGraph` 的评分路径（例如真实库里 4 条不可达的相对 `local_path`，现在会被正确排除）
- 隔离：主库 `research_os.db` 跑前/跑后长度 4 116 480、sha256 `6C032D03…8150C4CC`、mtime `2026-11-17T03:51:04.6590558Z` 完全不变；`reports/bench-p8` 19 个文件哈希与 mtime 未变

---

## 6. 变异探针（副本，固定用例集 54 条 = metrics 30 + review_fixes 8 + run 16）

基线 54 passed；每条施加后立即统计失败清单，随后恢复。

| 探针 | 变异 | 结果 | 失败清单 |
|---|---|---|---|
| 1 | 删除 `if not source.verified: return "source not verified"` | 53 passed / **1 failed** | `test_citation_locatability_requires_verified_source`（`metrics.py:155`）✓ 唯一红 |
| 2 | `source_coverage` 的 local 分支恒 `MEASURED 1.0` | 52 passed / **2 failed** | `test_source_coverage_na_in_local_mode`（`:250`）＋`test_run_local_task_scores_tiny_corpus`（`test_benchmark_run.py:79`） |
| 3 | `citation_completeness` 的 no-candidates 分支也算覆盖 | 53 passed / **1 failed** | `test_critical_fact_missing`（`metrics.py:231`）✓ 唯一红 |

**3/3 killed**。与上一轮不同的一处偏差：探针 2 **不是唯一红**——integration 用例 `test_run_local_task_scores_tiny_corpus` 守的是同一条 local-mode NA 不变量，属"第二证人"，不是假探针；上一轮"唯一红"的表述在探针 2 上应更正为"同一不变量两处红"。

---

## 7. 文档口径（本轮确认，不冒充已测）

1. **PDF 后端只有 PyMuPDF**：`src/research_os/documents/loader.py:27` `import fitz`、`:31` `fitz.open`；全仓无 `pypdf`/`pdfplumber`/`pdfminer`/`PyPDF2` 导入；依赖仅 `pyproject.toml:13` `PyMuPDF>=1.24`。换后端会改变分页与字符偏移，需重钉语料并重跑。
2. **`traceability` 仍缺一跳**：实现的链路是 `claim → evidence → chunk → source`；§21 要求的 `conclusion → claim` 不在实现内（memo 结论句不带 claim id），scorecard note 已明写 `not tested`。**不得**按已测报告。
3. **`method_acquisition` 语料规模**：五个种子任务共用 **6 篇**语料（每任务 3 篇、有交叉），不是 15 篇不同论文；该格仍 `NOT_MEASURED`。
4. **`citation_support`**：仍是独立 `NOT_MEASURED` 格；`citation_locatability` 只证明"这句话确实在原文这个字符位"，不证明支持关系。
5. **`unsupported_claim_rate` 的 0/110** 仍是 status-agnostic 口径（P7 四元合取是选样门槛，不是本指标分母）；判别力来自合成红用例 `test_unsupported_claim_rate_uses_major_denominator`，不是真实语料的 0/110。

---

## 8. 未完成项与风险

1. **`memo chars` 运行间非确定性 —— 已在 round3 修复**（原文保留作历史）：001 `203035 → 203159`（+124）、003 `233063 → 233611`（+548）。根因是 contradiction 段 A/B 方向与 cap 子集由每轮 claim uuid 决定。round3 用内容键排序、A/B 内容规范化、端点 location 键与来源身份（`sv_<hex>` → 来源内容 sha1）归一化修复；两次 bench 5 任务 `memo_chars` 全 0 差值（001 203313、003 233268，合计 900,355），见 `2026-11-17-p8-review-fixes-round3.md`。
2. **pytest 汇总行不回显**：计数靠 collected 与进度标记交叉核对；若下游工具依赖 "N passed" 文本行，需要另加 `-rA` 或 pytest 插件配置（未做）。
3. **三条探针中探针 2 非唯一红**（见 §6），上一轮"唯一红"表述需按此更正。
   补充（round3 复核）：三条探针在最终代码上仍 **3/3 killed**；探针 2 的第二证人为 `test_run_local_task_scores_tiny_corpus`，属同一 local-NA 不变量的集成用例，不是假探针。
4. **未测项一律保持未测**：Baseline A/B、citation support 人工判定、L1–L4、contradiction recall、token 成本、结论→claim 一跳；本轮没有为它们产生任何数字。
5. **`data/` 不在版本库**：复现 bench 需先准备 6 篇一手文件，否则 `CORPUS_MISSING`；本轮未复核 `data/` 与 holdout 缓存哈希（不在允许改动范围）。
6. **未 commit**：`git status` 为 2 个 src 修改 + 3 个测试文件追加 + 1 个新测试文件；是否提交由主审复核后决定。

---

## 9. 交付状态

- 改动文件：`src/research_os/benchmark/metrics.py`、`src/research_os/benchmark/tasks.py`；`tests/unit/test_benchmark_review_fixes.py`（新增）、`tests/unit/test_benchmark_metrics.py`、`tests/unit/test_benchmark_tasks.py`、`tests/integration/test_benchmark_run.py`
- 本轮产物：本文件、`reports/bench-p8-round2/`（新目录，scorecard + memos + bench.db）
- 验证留痕：`.pytest_tmp_p8mut2/P8-verification-report.md`（副本变异与红/绿复现的原始证据；`.pytest_tmp*` 已被 gitignore）

**本文件不宣布"审验通过"**：记录的是修复范围、逐项证据与未完成项，判定权在主审。

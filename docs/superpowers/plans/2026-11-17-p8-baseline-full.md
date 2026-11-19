# P8 Baseline A/B 完整化（round5）：计划与验收记录

- **日期**：2026-11-17
- **基线**：HEAD `c3db117`，工作树携带 round2/round3/round4 未提交改动；本轮**未 commit**
- **解释器**：`D:\Anaconda\envs\reOS\python.exe`（3.12.15 / pytest 9.1.1），默认 addopts 未覆盖
- **分工**：测试 agent（写红）→ 编码 agent（只改 `src/` + 新增 `scripts/`）→ 独立验证 agent（只读主仓库，变异只在副本）
- **本轮判定**：**实现验收通过（红 12/12 → 绿 12/12；全量 623 passed / 2 skipped）**；真实 DeepSeek 两轮已由 MainAgent 跑完，20/20 `MEASURED`（结果见 §7 与 `docs/evaluation/2026-11-17-p8-baseline-ab.md` §8）。

---

## 1. 为什么改

审验报告（`docs/evaluation/2026-11-17-p8-baseline-ab.md`）判定旧实现不是完整基线：

- Baseline A：`_digest` 每篇取 `max_chars=1200`，3 篇共 3,600 字符，占全语料 **1.67%–2.02%**。
- Baseline B：`build_baseline_b_prompt` 调用 `build_rag_control(top_k=8)`，材料是 **8 条抽取句**，占 concat 文本 **0.84%–1.49%**，不是 chunk 级检索。
- 因此旧两轮数字只能算 **external proxy**，不能作为 Baseline A/B 的分数。

---

## 2. 冻结契约（测试与编码共同遵守）

`src/research_os/benchmark/baselines.py`

| 项 | 契约 |
|---|---|
| 预算常量 | `BASELINE_A_BUDGET_CHARS = 1_000_000` |
| A bundle | `build_baseline_a_bundle(task, *, root, max_chars=None) -> (messages, audit)`；audit 含 `budget_chars / total_chars / corpus_chars / corpus_share / per_source[{source_key,title,chars,truncated}] / truncated_sources` |
| A 默认 | 不按来源截断，每篇 `chars == 归一化正文长度`，`truncated_sources == []` |
| A 显式预算 | `max_chars < 总长` 时 `total_chars <= max_chars` 且记录被截断来源 |
| B bundle | `build_baseline_b_bundle(task, *, root, top_k=12, chunk_chars=800, stride=None) -> (messages, audit)`；audit 含 `total_chunks / retrieved[{chunk_id,source_key,section,char_start,char_end,score}] / retrieved_chars` |
| B 检索物 | **chunk**（`chk_<source_key>_<n>`，偏移可在归一化正文切出等长片段），不得调用 `controls.build_rag_control` |
| 评分 | `BaselineReport` schema 与 `score_recorded_baseline` 确定性语义不变 |

`src/research_os/benchmark/baseline_runner.py`（新增）：`run_baseline_batch(tasks, variants, *, out, model, base_url, api_key, transport=None, temperature=0.0, timeout=180.0)`；`api_key=None` 不发请求、全部 `NOT_MEASURED`（note 含 `no credential`）；单条失败 `RUN_FAILED` 且带阶段/异常类型，其余继续；落盘无 key。

`scripts/run_baseline_api.py`（新增）：`--task / --variant / --out（默认 reports/p8-baseline-full）/ --model（deepseek-v4-pro）/ --base-url（https://api.deepseek.com）/ --runs`；key 只读 `RESEARCHOS_LLM_API_KEY` → `DEEPSEEK_API_KEY`；无 key 打印 `NO_CREDENTIAL`、写 NOT_MEASURED 汇总、退出码 3。

---

## 3. 红（测试先行，12/12 真红）

命令：`pytest -q --basetemp=.pytest_tmp_bA tests/unit/test_baseline_full_prompts.py tests/integration/test_baseline_api_runner.py` → `12 failed`，退出码 1。

| # | 测试 | 红的原因 |
|---|---|---|
| 1 | `test_baseline_a_default_budget_constant_is_one_million` | `AttributeError: no attribute 'BASELINE_A_BUDGET_CHARS'` |
| 2 | `test_baseline_a_uses_full_corpus_without_truncation` | `ImportError: cannot import name 'build_baseline_a_bundle'` |
| 3 | `test_baseline_a_budget_caps_total_and_records_truncated_sources` | 同上 |
| 4 | `test_baseline_a_is_not_capped_at_1200_chars_per_source` | 同上 |
| 5 | `test_baseline_b_retrieves_chunks_and_ignores_rag_control` | `ImportError: cannot import name 'build_baseline_b_bundle'` |
| 6 | `test_baseline_b_prompt_contains_retrieved_chunk_text` | 同上 |
| 7–11 | `test_batch_happy_path…` / `no_credential…` / `http_500…` / `non_json…` / `schema_invalid…` | `ModuleNotFoundError: No module named 'research_os.benchmark.baseline_runner'` |
| 12 | `test_cli_without_key_exits_3_and_writes_not_measured_summary` | CLI 脚本不存在，`assert 2 == 3` |

---

## 4. 编码（只改 3 个文件）

| 文件 | 内容 |
|---|---|
| `src/research_os/benchmark/baselines.py:50` | 预算常量 1,000,000 |
| `baselines.py:105-172` | `build_baseline_a_bundle`：按预算顺序装入每篇**完整归一化正文**，逐篇记录 `chars/truncated`，audit 与 prompt 同源；`build_baseline_a_prompt` 委托 bundle |
| `baselines.py:179-295` | `_chunk_windows`（800/stride 400）+ 问题词元重叠打分；`build_baseline_b_bundle` 输出 chunk 级检索与偏移；`build_baseline_b_prompt` 用检索块，**无 controls 引用** |
| `src/research_os/benchmark/baseline_runner.py`（新） | httpx transport 注入、无 key 短路、失败隔离、落盘无 key |
| `scripts/run_baseline_api.py`（新） | CLI，默认写 `reports/p8-baseline-full`，无 key 退出 3 |

## 5. 绿

- 定向：`12 passed`（同上命令）
- 全量：`& D:\Anaconda\envs\reOS\python.exe -m pytest` → **623 passed, 2 skipped, 0 failed, 0 error**，退出码 0（611 + 本轮 12 条新用例）
- 两条 skipped 仍为 `tests/integration/test_live_providers.py:29`、`:35`

---

## 6. 独立验证（只读主仓库；变异只在 `.pytest_tmp_bV/repo/` 副本）

### 6.1 prompt 可审计性（5 任务，独立重载语料复核）

| task | 全语料（归一化正文） | A 装入字符 | A 覆盖率 | A prompt 字符 | B 总块数 | B 检索块 | B 检索字符 | B 来源覆盖 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `aioir_001` | 213,726 | 213,726 | 1.00 | 214,711 | 533 | 12 | 9,600 | 3/3 |
| `aioir_002` | 181,175 | 181,175 | 1.00 | 182,135 | 451 | 12 | 9,600 | 3/3 |
| `aioir_003` | 216,678 | 216,678 | 1.00 | 217,648 | 540 | 12 | 9,600 | 3/3 |
| `aioir_004` | 179,121 | 179,121 | 1.00 | 180,043 | 446 | 12 | 9,600 | 3/3 |
| `aioir_005` | 181,175 | 181,175 | 1.00 | 182,172 | 451 | 12 | 9,600 | 3/3 |

- 5/5 `truncated_sources == []`；每篇 `chars` 与独立复算的正文长度一致；每篇尾部 120 字符都在 prompt 里。
- B 的 12 块均为 `chk_*`，偏移切出的片段与记录等长，`all_chunks_offset_ok = true`。
- 对照旧实现：A 从 3,600 字符（1.67%–2.02%）→ **全语料 100%**；B 从 8 条抽取句（1,658 字符）→ **12 块 chunk（9,600 字符）**。

### 6.2 变异反证（证明新测试确实钉住修复）

| 变异（副本） | 结果 |
|---|---|
| A 预算 1,000,000 → 1,200 | **3 failed / 3 passed**：常量断言、全语料无截断断言、非 1200 上限断言 |
| B 回退调用 `controls.build_rag_control` | **1 failed / 5 passed**：`test_baseline_b_retrieves_chunks_and_ignores_rag_control` 抛 "must not call build_rag_control" |

两次恢复后均回绿，副本与主仓库 `baselines.py` 无差异。

### 6.3 mock 端到端（真实 CLI + 只监听 `127.0.0.1` 的假服务）

- 5 任务 × A/B = **10/10 `MEASURED`**，落盘 `reports/p8-baseline-full-mock/{baseline_a,baseline_b}/<task>.json` + `scorecards.json`
- 每条 2 claims、unsupported 0.0、locatability/traceability 1.0、completeness 0.0（占位文本未命中 critical fact）
- **这 10 条是 plumbing 验收，不是 Baseline 分数**：mock 的 claim/quote 由假服务硬编码，不能读成模型能力
- 无 key 路径：真实 CLI → 退出码 3、`NO_CREDENTIAL`、10 条 NOT_MEASURED、未发请求

### 6.4 凭据与隔离

- 递归扫描输出目录、runner、CLI、新增测试：无 mock key 字面值、无 `sk-` / `Authorization` 回显
- 108 个保护文件（`reports/p8-baseline`、`reports/p8-baseline-run1`、`reports/bench-p8*`）哈希/长度/mtime 前后一致
- 主库 `research_os.db`：len 4,116,480、sha256 `6C032D03…8150C4CC` 未变
- `docs/` 本轮未被验证方写入；`git status` 改动面与开工基线一致

---

## 7. 真实两轮结果与边界

1. **真实 DeepSeek 两轮已跑完**（MainAgent 执行，20/20 `MEASURED`）：`reports/p8-baseline-full/scorecards.json`，`run1/`、`run2/` 各 10 条；命令：

   ```powershell
   $env:RESEARCHOS_LLM_API_KEY = "<新key>"   # 或 DEEPSEEK_API_KEY
   & D:\Anaconda\envs\reOS\python.exe scripts\run_baseline_api.py --runs 2 --out reports\p8-baseline-full
   ```

   `--runs 2` 会生成 `out/run1`、`out/run2` 与顶层 `scorecards.json`，**不需要**再手工分目录。

2. **两轮结果**：A run1 `30 claims / 3/30 unsupported / 27/30 loc / 4/15 comp`，run2 `30 / 1/30 / 29/30 / 3/15`；B run1 `27 / 1/27 / 26/27 / 0/15`，run2 `28 / 1/28 / 27/28 / 1/15`。合并 A `4/60 / 56/60 / 7/30`，B `2/55 / 53/55 / 1/30`。
3. **旧两轮数字作废为"基线分数"**：6/25、5/26、0/25 等是旧 1,200 字符 / 8 抽取句 prompt 下的 external proxy，修复后 prompt 已不同，不能再引用为新基线。
4. **B 的检索相关性未评**：chunk 检索是词元重叠，不是 embedding/BM25 调优；top-12/9,600 字符是明确预算，不是"最佳检索"。A 的 completeness 反而高于 B，不能据此说 B 更强。
5. **`citation_support` 仍 `NOT_MEASURED`**：不得宣称三向对比完成；method acquisition 种子、contradiction recall、token、conclusion→claim 仍未测。
6. **未 commit**：HEAD 仍 `c3db117`，等用户审验。

---

## 8. 本轮文件清单

- 新增：`src/research_os/benchmark/baseline_runner.py`、`scripts/run_baseline_api.py`、`tests/unit/test_baseline_full_prompts.py`、`tests/integration/test_baseline_api_runner.py`、`reports/p8-baseline-full-mock/*`（mock 验收，标注 mock）
- 修改：`src/research_os/benchmark/baselines.py`
- 文档：本文件、`docs/evaluation/2026-11-17-p8-baseline-ab.md`（补 §7 状态）、`2026-11-17-p8-unmeasured.md`、`2026-11-17-p8-benchmark.md`、`architect.md`

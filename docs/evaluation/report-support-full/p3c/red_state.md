# P3c 红态记录（先红后绿）

- 仓库：`D:\ResearchOS`，HEAD `c3db117`，不 commit。
- 解释器：`D:\Anaconda\envs\reOS\python.exe`；`$env:PYTHONPATH="D:\ResearchOS\src"`。
- 纪律：每写完一批用例立即定向运行，失败断言原文逐字复制到本文件；捕获时已通过的用例如实记为 `already green at capture`，不伪造红态。
- 文件范围：仅 `tests/` 与本文件；未改 `src/`、`scripts/`、`benchmarks/`、其它 `docs/`、`reports/`。

## 0. 定向基线（改动前）

- 时间戳：2026-11-19T09:53:46+08:00
- 命令：

```powershell
Set-Location -LiteralPath "D:\ResearchOS"
$env:PYTHONPATH="D:\ResearchOS\src"
& "D:\Anaconda\envs\reOS\python.exe" -m pytest tests/unit/test_benchmark_tasks.py tests/unit/test_report_synthesis.py tests/unit/test_benchmark_metrics.py tests/unit/test_report_ledger_metrics.py --tb=short --disable-warnings
```

- 结果：**60 passed in 3.59s**（0 failed / 0 error）。

---

## 1. 批次 A：`tests/unit/test_benchmark_tasks.py`（T1 schema / 校验 / 语料锚词）

- 时间戳：2026-11-19T09:54:44+08:00
- 新增用例（5）：
  1. `test_real_tasks_all_facts_declare_loose_match`
  2. `test_loose_match_rejects_numbers_carrying_units_or_empty_string`
  3. `test_loose_match_rejects_spec_without_numbers_or_anchors`
  4. `test_loose_match_issues_empty_for_real_tasks`
  5. `test_fact_without_loose_match_still_loads_for_backward_compat`
- 命令：

```powershell
Set-Location -LiteralPath "D:\ResearchOS"
$env:PYTHONPATH="D:\ResearchOS\src"
& "D:\Anaconda\envs\reOS\python.exe" -m pytest tests/unit/test_benchmark_tasks.py --tb=short --disable-warnings
```

- 捕获结果：**already green at capture**。运行时并行编码侧已落地 `src/research_os/benchmark/tasks.py` / `metrics.py`（`LooseMatch`、`loose_match_issues` 等已存在），5 条新用例未出现 `AssertionError` / `ImportError` / `ValidationError` 失败原文。
- 退出输出原文：

```text
.................                                                        [100%]
17 passed in 5.05s
```

- 备注：基线 12 条 + 新增 5 条 = 17；本批未捕获到红态断言，按纪律不伪造失败原文。

---

## 2. 批次 B：`tests/unit/test_report_synthesis.py`（T2 匹配 / 指标 / 负例）

- 时间戳：2026-11-19T09:57:10+08:00
- 新增用例（5）：
  1. `test_loose_match_rejects_number_token_collisions_and_wrong_entity`（124.75 不命中 24.75；24.750 不命中 24.75；0.03 不命中 0.30；SSIM 不命中 PSNR）
  2. `test_loose_match_accepts_paraphrased_claim`（“a PSNR drop to 24.75 dB” 同义改写为 True）
  3. `test_loose_fact_details_require_named_source_for_coverage`（错误来源 False；来源匹配 True；10 键 details）
  4. `test_synthesis_metrics_expose_loose_metric_with_fixed_note`（loose 指标存在、note 固定句、MEASURED=1.0；exact 仍 1.0 不变）
  5. `test_synthesis_loose_metric_is_not_applicable_without_spec`（缺 spec → NOT_APPLICABLE，note 列出 cf1）
- 命令：

```powershell
Set-Location -LiteralPath "D:\ResearchOS"
$env:PYTHONPATH="D:\ResearchOS\src"
& "D:\Anaconda\envs\reOS\python.exe" -m pytest tests/unit/test_report_synthesis.py --tb=short --disable-warnings
```

- 捕获结果：**already green at capture**。运行时 `src/research_os/benchmark/metrics.py` 与 `src/research_os/reporting/synthesis.py` 的 loose 路径已落地，5 条新用例未出现失败断言原文。
- 退出输出原文：

```text
..........                                                               [100%]
10 passed in 0.17s
```

- 备注：基线 5 条 + 新增 5 条 = 10。

---

## 3. 批次 C：`tests/unit/test_report_coverage_recompute.py`（T3 离线复算脚本）

- 时间戳：2026-11-19T09:57:07+08:00
- 新增用例（2）：
  1. `test_recompute_writes_coverage_over_five_tasks_and_35_claims`
  2. `test_recompute_number_token_boundary_is_not_a_loose_hit`
- 命令：

```powershell
Set-Location -LiteralPath "D:\ResearchOS"
$env:PYTHONPATH="D:\ResearchOS\src"
& "D:\Anaconda\envs\reOS\python.exe" -m pytest tests/unit/test_report_coverage_recompute.py --tb=short --disable-warnings
```

- 捕获结果：**1 failed / 1 passed**。用例 2（helper 级数字 token 边界）随 `metrics.py` 已落地，记 **already green at capture**；用例 1 为真实红态。
- 失败断言原文（逐字）：

```text
================================== FAILURES ===================================
________ test_recompute_writes_coverage_over_five_tasks_and_35_claims _________
tests\unit\test_report_coverage_recompute.py:44: in test_recompute_writes_coverage_over_five_tasks_and_35_claims
    code = _run_recompute(packet, out_dir)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
tests\unit\test_report_coverage_recompute.py:32: in _run_recompute
    from scripts import recompute_report_coverage as script
E   ImportError: cannot import name 'recompute_report_coverage' from 'scripts' (unknown location)
=========================== short test summary info ===========================
FAILED tests/unit/test_report_coverage_recompute.py::test_recompute_writes_coverage_over_five_tasks_and_35_claims
1 failed, 1 passed in 5.52s
```

---

## 4. 批次 D：`tests/unit/test_annotator_labels.py`（T4 标注包 / κ 计算器）

- 时间戳：2026-11-19T09:57:49+08:00
- 新增用例（3）：
  1. `test_blind_pack_has_35_items_no_judge_trajectory_and_empty_sheet`
  2. `test_scorer_degenerate_all_supported_stays_screening_only_model`
  3. `test_scorer_below_30_labels_cannot_become_measured_candidate`
- 命令：

```powershell
Set-Location -LiteralPath "D:\ResearchOS"
$env:PYTHONPATH="D:\ResearchOS\src"
& "D:\Anaconda\envs\reOS\python.exe" -m pytest tests/unit/test_annotator_labels.py --tb=short --disable-warnings
```

- 捕获结果：**2 failed / 1 passed**。用例 1（标注包）随 `build_report_calibration_pack.py` 已落地，记 **already green at capture**；用例 2、3 为真实红态。
- 失败断言原文（逐字）：

```text
.FF                                                                      [100%]
================================== FAILURES ===================================
_______ test_scorer_degenerate_all_supported_stays_screening_only_model _______
tests\unit\test_annotator_labels.py:78: in test_scorer_degenerate_all_supported_stays_screening_only_model
    from scripts import score_annotator_labels as score_script
E   ImportError: cannot import name 'score_annotator_labels' from 'scripts' (unknown location)
________ test_scorer_below_30_labels_cannot_become_measured_candidate _________
tests\unit\test_annotator_labels.py:113: in test_scorer_below_30_labels_cannot_become_measured_candidate
    from scripts import score_annotator_labels as score_script
E   ImportError: cannot import name 'score_annotator_labels' from 'scripts' (unknown location)
=========================== short test summary info ===========================
FAILED tests/unit/test_annotator_labels.py::test_scorer_degenerate_all_supported_stays_screening_only_model
FAILED tests/unit/test_annotator_labels.py::test_scorer_below_30_labels_cannot_become_measured_candidate
2 failed, 1 passed in 0.71s
```

---

## 5. 批次 E：`tests/unit/test_report_hard_negatives.py`（T6 hard-negative 候选包）

- 时间戳：2026-11-19T09:58:24+08:00
- 新增用例（1）：`test_hard_negatives_flag_adjudication_and_share_at_least_two_terms`
- 命令：

```powershell
Set-Location -LiteralPath "D:\ResearchOS"
$env:PYTHONPATH="D:\ResearchOS\src"
& "D:\Anaconda\envs\reOS\python.exe" -m pytest tests/unit/test_report_hard_negatives.py --tb=short --disable-warnings
```

- 捕获结果：**1 failed**（真实红态，脚本尚未落地）。
- 失败断言原文（逐字）：

```text
F                                                                        [100%]
================================== FAILURES ===================================
_____ test_hard_negatives_flag_adjudication_and_share_at_least_two_terms ______
tests\unit\test_report_hard_negatives.py:39: in test_hard_negatives_flag_adjudication_and_share_at_least_two_terms
    from scripts import build_report_hard_negatives as script
E   ImportError: cannot import name 'build_report_hard_negatives' from 'scripts' (unknown location)
=========================== short test summary info ===========================
FAILED tests/unit/test_report_hard_negatives.py::test_hard_negatives_flag_adjudication_and_share_at_least_two_terms
1 failed in 0.66s
```

---

## 6. 最后一次定向运行（交接时点）

- 时间戳：2026-11-19T10:00:59+08:00
- 命令（基线四文件 + 本轮新增/修改三文件）：

```powershell
Set-Location -LiteralPath "D:\ResearchOS"
$env:PYTHONPATH="D:\ResearchOS\src"
& "D:\Anaconda\envs\reOS\python.exe" -m pytest `
  tests/unit/test_benchmark_tasks.py `
  tests/unit/test_report_synthesis.py `
  tests/unit/test_benchmark_metrics.py `
  tests/unit/test_report_ledger_metrics.py `
  tests/unit/test_report_coverage_recompute.py `
  tests/unit/test_annotator_labels.py `
  tests/unit/test_report_hard_negatives.py `
  --tb=short --disable-warnings
```

- 结果：**2 failed, 74 passed in 32.85s**（0 error）。
- 交接时点仍为红态的用例（失败原文逐字）：

```text
================================== FAILURES ===================================
________ test_recompute_writes_coverage_over_five_tasks_and_35_claims _________
tests\unit\test_report_coverage_recompute.py:44: in test_recompute_writes_coverage_over_five_tasks_and_35_claims
    code = _run_recompute(packet, out_dir)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
tests\unit\test_report_coverage_recompute.py:32: in _run_recompute
    from scripts import recompute_report_coverage as script
E   ImportError: cannot import name 'recompute_report_coverage' from 'scripts' (unknown location)
_____ test_hard_negatives_flag_adjudication_and_share_at_least_two_terms ______
tests\unit\test_report_hard_negatives.py:39: in test_hard_negatives_flag_adjudication_and_share_at_least_two_terms
    from scripts import build_report_hard_negatives as script
E   ImportError: cannot import name 'build_report_hard_negatives' from 'scripts' (unknown location)
=========================== short test summary info ===========================
FAILED tests/unit/test_report_coverage_recompute.py::test_recompute_writes_coverage_over_five_tasks_and_35_claims
FAILED tests/unit/test_report_hard_negatives.py::test_hard_negatives_flag_adjudication_and_share_at_least_two_terms
2 failed, 74 passed in 32.85s
```

### 6.1 中途演化的红态（已在交接前转绿，如实记录）

- 09:57:49 批次 D 首次捕获两条 `ImportError: cannot import name 'score_annotator_labels'`（脚本未落地）。
- 09:58:49 复跑时脚本已落地，但 `main()` 内 `score = score(...)` 变量名与可调用对象冲突，捕获到真实脚本缺陷（非测试侧问题，测试未改 `scripts/`）：

```text
scripts\score_annotator_labels.py:344: in main
    score = score(args.labels, args.packet_dir, args.annotator_kind)
            ^^^^^
E   UnboundLocalError: cannot access local variable 'score' where it is not associated with a value
```

- 10:00:04 复跑：`tests/unit/test_annotator_labels.py` **3 passed in 0.26s**，该缺陷已被编码侧修复；两条 κ 用例记为 **already green at capture（修复后）**。

### 6.2 already-green 清单（捕获时未出现失败断言原文）

| 用例 | 文件 | 备注 |
|---|---|---|
| `test_real_tasks_all_facts_declare_loose_match` | test_benchmark_tasks.py | 15/15 有 spec，数字 token 干净 |
| `test_loose_match_rejects_numbers_carrying_units_or_empty_string` | test_benchmark_tasks.py | 单位/空串被 ValidationError 拒绝 |
| `test_loose_match_rejects_spec_without_numbers_or_anchors` | test_benchmark_tasks.py | 空 spec 被 ValidationError 拒绝 |
| `test_loose_match_issues_empty_for_real_tasks` | test_benchmark_tasks.py | 5 真实任务 issues=[] |
| `test_fact_without_loose_match_still_loads_for_backward_compat` | test_benchmark_tasks.py | 缺 spec 向后兼容，`loose_match is None` |
| `test_loose_match_rejects_number_token_collisions_and_wrong_entity` | test_report_synthesis.py | 124.75/24.750/0.03/SSIM 四类负例 False |
| `test_loose_match_accepts_paraphrased_claim` | test_report_synthesis.py | 同义改写 True |
| `test_loose_fact_details_require_named_source_for_coverage` | test_report_synthesis.py | 错误来源 False；来源匹配 True |
| `test_synthesis_metrics_expose_loose_metric_with_fixed_note` | test_report_synthesis.py | loose 指标 + 固定 note；exact 不变 |
| `test_synthesis_loose_metric_is_not_applicable_without_spec` | test_report_synthesis.py | 缺 spec → NOT_APPLICABLE |
| `test_recompute_number_token_boundary_is_not_a_loose_hit` | test_report_coverage_recompute.py | helper 级 token 边界负例 |
| `test_blind_pack_has_35_items_no_judge_trajectory_and_empty_sheet` | test_annotator_labels.py | 35 条、无 A/B 字样、CSV 空 label/reason |
| `test_scorer_degenerate_all_supported_stays_screening_only_model` | test_annotator_labels.py | 退化 κ=null、gate=SCREENING_ONLY、model 不记 human（修复后转绿） |
| `test_scorer_below_30_labels_cannot_become_measured_candidate` | test_annotator_labels.py | n=20 不升级 MEASURED_CANDIDATE（修复后转绿） |

---

## 7. 契约歧义 / 待冻结接口点（测试侧未自行迁就）

1. **details 键数口径不一致**：契约卡 §2 称“11 键”，但枚举的标识符只有 10 个（`fact_id, covered, matched_claim_ids, numbers_required, numbers_found, numbers_missing, any_of, any_of_found, source_matched, reason`）；计划 §2.3 与 `metrics.py` 实现同为这 10 键。测试按枚举的 10 键断言子集，未写死“11”。
2. **hard-negative 条目容器键名未冻结**：契约 §4.4 顶层给了 `by_task`，但单条条目是挂在 `by_task` 各任务列表下，还是顶层另有 `hard_negatives`/`items` 列表，未写明；测试做了兼容收集（`by_task` 优先，回退顶层列表键）。建议冻结唯一容器键名。
3. **labels 输入 JSON 形状未冻结**：契约仅写“JSON 或 CSV：`claim_id` + `label`”；实现兼容 mapping `labels:{id:label}`、`items:[...]`、顶层 mapping、list 四种。测试用 CSV 规避形状歧义；建议冻结 JSON 顶层形状。
4. **`--labels` 是否必填**：实现为 `required=True`，契约 §4.3 未写明必填。
5. **`kappa.consensus` 定义**：契约门禁写 `kappa.consensus>=0.60`，未定义 consensus 聚合方式；实现取非 null κ 的最小值，全部为 null 时 consensus=None。建议在契约里写明 consensus=min(非 null κ)。
6. **`human_calibration` 取值语义**：契约写“非 human 一律 false”；实现为 `human_calibration = (gate == MEASURED_CANDIDATE)`，即 human 但退化 / n<30 时也为 false。行为一致，建议补一句“human 未达门禁时同样为 false”。
7. **`coverage.md` 文案**：契约要求表下注明“packet 只含报告实际印出的那一条引文”口径限制与 note 固定句；测试只断言 `coverage.md` 存在，未逐字断言文案，避免把实现措辞写进契约。

---

## 8. 第二轮补测：信封式 labels JSON（T5 实际产出形状）

- 时间戳：2026-11-19T10:09:50+08:00
- 背景：T5 实际产出 `labels_independent.json`，顶层为版本信封，`labels` 是 **list**（元素 `{claim_id, label, reason}`），形状：

```json
{"schema":"p3c-annotation-labels-v1","annotator":"model-annotated, annotator model identity unavailable","annotator_kind":"model","packet":"...","labels":[{"claim_id":"report:aioir_001:01","label":"supported","reason":"..."}]}
```

- 新增用例（1）：`tests/unit/test_annotator_labels.py::test_scorer_accepts_envelope_labels_json_shape`（自造 35 条临时信封 JSON：34 supported / 1 partial；断言 `n==35`、`label_dist` 与输入一致、`gate=="SCREENING_ONLY"`、`human_calibration is False`、`ids_unknown==[]`、`labels_missing==[]`）。
- 命令：

```powershell
Set-Location -LiteralPath "D:\ResearchOS"
$env:PYTHONPATH="D:\ResearchOS\src"
& "D:\Anaconda\envs\reOS\python.exe" -m pytest tests/unit/test_annotator_labels.py --tb=short --disable-warnings
```

- 捕获结果：**1 failed, 3 passed in 17.16s**（真实红态；脚本解析缺口由另一条线修复，测试侧未改 `scripts/`）。
- 失败断言原文（逐字）：

```text
_______________ test_scorer_accepts_envelope_labels_json_shape ________________
tests\unit\test_annotator_labels.py:181: in test_scorer_accepts_envelope_labels_json_shape
    assert score["n"] == 35
E   assert 0 == 35
```

- 同次运行捕获到的症状输出（与 Organizer 实测一致）：
  - `n`: `0`；`label_dist` 全 0；
  - `ids_unknown`: `["annotator", "annotator_kind", "labels", "packet", "schema"]`（5 个信封顶层键被当成 claim_id 遍历）；
  - `labels_missing`: 全部 35 条 `report:aioir_*`；
  - 三个对照 `kappa` 均为 `null`、`degenerate=true`；`gate=SCREENING_ONLY`、`human_calibration=false`（这两项在 n=0 下恰好未暴露问题）。
- 备注：捕获红态时 `parse_label_file` 只识别 `labels` 为 dict、`items` 为 list、顶层 dict mapping、裸 list；未覆盖“`labels` 为 list 的信封”这一 T5 冻结形状。
- **转绿记录**：2026-11-19T10:10:17+08:00 复跑同一文件，并行编码侧已在 `parse_label_file` 补上 `labels` 为 list 的分支（脚本第 57–61 行），用例转绿：

```text
collected 4 items
tests\unit\test_annotator_labels.py ....                                 [100%]
4 passed in 0.59s
```

  该用例记为 **already green at capture（修复后）**；红态断言原文以上面 10:09:50 那次为准，未伪造后续失败。

---

## 9. 第二轮交接时点全量定向统计

- 时间戳：2026-11-19T10:10:57+08:00
- 命令：基线四文件 + 本轮三新文件（同 §6）。
- 结果：**77 passed in 12.63s，0 failed / 0 error**。
- 较 §6 的变化：并行编码侧在此期间落地了 `recompute_report_coverage.py` 与 `build_report_hard_negatives.py`，原两条 ImportError 红态用例转绿（单独复跑 `test_report_coverage_recompute.py` 2 passed、`test_report_hard_negatives.py` 1 passed，非跳过）。
- 本轮测试侧累计新增用例 **17 条**：T1 5、T2 5、T3 2、T4 4（含信封形状补测 1）、T6 1。


---

## 10. 第三轮补测（契约卡 v3 §7–§11，含连字符规则细化）

- 时间戳区间：2026-11-19T14:41:44+08:00 ~ 2026-11-19T14:52:47+08:00
- 定向命令：

```powershell
Set-Location D:\ResearchOS
$env:PYTHONPATH="D:\ResearchOS\src"
& "D:\Anaconda\envs\reOS\python.exe" -m pytest tests/unit/<file> --tb=short --disable-warnings
```

- 文件范围：仅 `tests/unit/test_display_clean.py`（新建 9 条）、`tests/unit/test_annotator_labels.py`（6 条：改写 2 条 + 新增 2 条）、`tests/unit/test_report_hard_negatives.py`（3 条：改写 1 条 + 新增 2 条）；未改 `src/`、`scripts/`、`benchmarks/`、其它 `docs/`、`reports/`。

### 10.1 §7 display_clean / §8 clean views — already green at capture

- 2026-11-19T14:41:44+08:00 首次运行 `test_display_clean.py`：**6 passed in 0.15s**。
- 捕获时 `src/research_os/reporting/display_clean.py` 与 `scripts/build_annotation_views.py` 已由并行编码侧落地（clean 产物 mtime 13:39:45）：模块导入、CSV 7 列表头 / 35 数据行 / label-reason 空 / 无 `\sigma` / `2525` / `5050` / 无嵌入换行、clean pack 35 个 claim_id 与源 pack 对齐，均通过，记 **already green at capture**。
- 2026-11-19T14:45:29+08:00 连字符规则细化后复跑：**9 passed in 0.18s**；2026-11-19T14:52:47+08:00 补充 clean pack 冻结键集合断言后复跑：**9 passed in 2.11s**，均记 already green at capture（细化后）。

### 10.2 §9 κ v3 语义 — 1 条测试侧过度锁定失败（非 src 红态），修正后全绿

- 2026-11-19T14:43:30+08:00 运行 `test_annotator_labels.py`：**1 failed, 5 passed in 5.03s**。
- 失败断言原文（逐字）：

```text
_______________ test_scorer_accepts_envelope_labels_json_shape ________________
tests\unit\test_annotator_labels.py:203: in test_scorer_accepts_envelope_labels_json_shape
    assert score["consensus_kappa"] == 0.0
E   assert -0.0294 == 0.0
```

- 归因：该用例自造的 partial 落在最后一条 claim（`report:aioir_005:08`），与 judge_B 的 partial（`report:aioir_005:01`）不是同一条，故 B 对照 κ=-0.0294；按 §9 `consensus_kappa = min(kappa.A, kappa.B)`，脚本输出 -0.0294 符合契约。失败来自测试侧把 consensus 误锁为 0.0，**非 src 缺陷**。断言已改为按 `min(A,B)` 关系校验（A/B 任一为 null 时 consensus 为 null）。
- 2026-11-19T14:43:46+08:00 复跑：**6 passed in 0.26s**。
- v3 已锁断言：34 supported/1 partial 对全 supported 的 A 对照 `kappa.A == 0.0`（非 null）、`degenerate.A is True`；human + n=35 + A=0.0 / B=1.0 → `gate=SCREENING_ONLY`、`consensus_kappa=0.0`、`consensus_basis="min(kappa.A,kappa.B)"`；human + n=20 → `SCREENING_ONLY`；model → `SCREENING_ONLY`、`human_calibration is False`。

### 10.3 §10 hard-negative 缩写与真实文件锁 — already green at capture

- 2026-11-19T14:44:13+08:00 运行 `test_report_hard_negatives.py`：**3 passed in 1.23s**。
- 重建产物（脚本 `--out` 写 tmp_path，DB 只读 mode=ro）：`n=35`、`no_candidate=[]`；`report:aioir_004:02` 在 `items` 内，`hard_negative_evidence_id=e_1f17bc10356e`，候选 ≠ 被引 evidence（`e_1f40034235ed`）；共享词 `["dnd","sidd"]`，3 字母全大写缩写计入。记 **already green at capture**。

### 10.4 最终全量定向统计

- 时间戳：2026-11-19T14:50:58+08:00
- 命令：`& "D:\Anaconda\envs\reOS\python.exe" -m pytest tests/unit --tb=short --disable-warnings`
- 结果：**642 passed, 1 warning in 312.46s，0 failed / 0 error**。

### 10.5 契约歧义 / 需 Organizer 确认点

1. **hyphen_join 与 hyphen_compound 的判定启发式未写死**：`Spatial- Frequency`（两侧均字母）与 `Partic- ularly`（两侧均字母）词形同构；当前 src 以“右侧片段为小写字母才 join，否则保留连字符”区分。若后续出现两侧全大写的断词或复合词，归类可能不稳，建议契约补一条判定规则。
2. **§8 clean pack 的 `task_id` 派生来源未写死**：源 `annotation_pack.json` 的 item 无 `task_id` 字段；测试只锁 clean pack 的 9 键集合与 claim_id 序列对齐，未锁 `task_id` 由 claim_id 前缀解析还是回查 judge_A。
3. **§9 `consensus_kappa` 在 A/B 均 null 时取值**：契约写 null；subagent κ 不进 gate、不进 consensus（测试按此断言）。
4. 本轮未发现需要改 `src/` 迁就测试的接口；唯一一次失败为测试侧断言过度锁定，已在测试内修正。

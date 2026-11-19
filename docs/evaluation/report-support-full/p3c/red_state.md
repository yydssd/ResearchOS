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

---

## 11. 第四轮补测：judge-A strict-a 档位 / raw 落盘 / scorer `--judge-a`（T7）

- 时间戳区间：2026-11-19T18:37:25+08:00 ~ 2026-11-19T18:39:17+08:00
- 定向命令：

```powershell
Set-Location D:\ResearchOS
$env:PYTHONPATH="D:\ResearchOS\src"
& "D:\Anaconda\envs\reOS\python.exe" -m pytest tests/unit/test_citation_judge_api_profile.py tests/unit/test_annotator_labels.py --tb=long --disable-warnings --junitxml="$env:TEMP\researchos-junit-target.xml"
```

- 文件范围：新建 `tests/unit/test_citation_judge_api_profile.py`（11 条）；`tests/unit/test_annotator_labels.py` 追加 3 条 `--judge-a` 用例。未改 `src/`、`scripts/`、`benchmarks/`、其它 `docs/`、`reports/`；未 `git add` / commit。
- 初始读码时点：`scripts/run_citation_judge_api.py` 与 `scripts/score_annotator_labels.py` 均无新接口（无 `PROMPT_PROFILES` / `STRICT_A_PROMPT` / `--prompt-profile` / `--labels-out` / `--raw-out` / `--judge-a`）；首次 pytest 运行前，并行编码侧已落地 judge 脚本的 `PROMPT_PROFILES = {"baseline": SYSTEM_PROMPT, "strict-a": STRICT_A_PROMPT}`、4 元组 `_call_model(..., profile=...)`、`_resolve_labels_path`、`_append_raw` 与 scorer 的 `--judge-a`（`compute_score(..., judge_a_path=...)`，显式路径不存在返回 3）。

### 11.1 首次定向捕获：7 failed / 12 passed（真实红态）

- 汇总行（逐字）：

```text
..FF.FFFFF.........                                                      [100%]
7 failed, 12 passed in 6.77s
```

- 失败清单与异常原文（逐字）：

```text
FAILED tests/unit/test_citation_judge_api_profile.py::test_default_output_path_baseline_and_strict_a
FAILED tests/unit/test_citation_judge_api_profile.py::test_labels_out_overrides_default_path
FAILED tests/unit/test_citation_judge_api_profile.py::test_parser_rejects_missing_duplicate_invalid[missing_id-payload0]
FAILED tests/unit/test_citation_judge_api_profile.py::test_parser_rejects_missing_duplicate_invalid[duplicate_id-payload1]
FAILED tests/unit/test_citation_judge_api_profile.py::test_parser_rejects_missing_duplicate_invalid[invalid_label-payload2]
FAILED tests/unit/test_citation_judge_api_profile.py::test_parser_rejects_non_json_body
FAILED tests/unit/test_citation_judge_api_profile.py::test_raw_out_writes_json_records_without_credentials
```

1. 路径 / labels-out 两条（stub 三元组 vs 落地的四元组解包）：

```text
scripts\run_citation_judge_api.py:379: in _run_claims
    got, got_reasons, usage, meta = _call_model(
E   ValueError: not enough values to unpack (expected 4, got 3)
```

2. 解析器四条（`profile` 变为必填 keyword-only 参数）：

```text
tests\unit\test_citation_judge_api_profile.py:373: in test_parser_rejects_missing_duplicate_invalid
    script._call_model(
E   TypeError: _call_model() missing 1 required keyword-only argument: 'profile'
```

3. raw-out 一条（父目录未预创建，`_append_raw` 直接 append 打开）：

```text
scripts\run_citation_judge_api.py:200: in _append_raw
    with raw_out.open("a", encoding="utf-8") as handle:
E   FileNotFoundError: [Errno 2] No such file or directory: 'D:\\ResearchOS\\.pytest_tmp\\test_raw_out_writes_json_recor0\\raw\\judge_A.raw.jsonl'
```

- 归因：7 条均为测试侧 stub / 调用签名与落地实现的接口漂移（stub 返回 3 元组、未传 `profile`），外加 raw-out 父目录实现侧未做 `labels-out` 那样的预检；非脚本解析口径放宽。测试侧按落地实现对齐 stub（4 元组 + `meta={"response_content", "usage_raw"}`）、补传 `profile="baseline"`、raw-out 选用已存在的父目录。

### 11.2 对齐后复跑：already green at capture（对齐后）

- 2026-11-19T18:38+08:00 复跑两文件：**19 passed in 0.69s**。
- 补端到端“失败组不写标签文件”守卫后，2026-11-19T18:39+08:00 复跑：**20 passed in 0.66s**（11 条 profile + 9 条 annotator，非跳过）。

### 11.3 实现侧观察 / 待冻结点

1. **raw-out 父目录**：`--labels-out` 在父目录不存在时打印消息并返回 3；`--raw-out` 无同款预检，父目录缺失时 `_append_raw` 抛 `FileNotFoundError`。本轮测试按契约只断言“成功后追加一行合法 JSON”，raw-out 路径选用已存在父目录；是否要求 raw-out 自动建父目录或预检返回非 0，建议契约冻结。
2. **凭证不落地**：`_sanitize_content` 在落盘前从 `response_content` 中替换 key、base_url 与 `Bearer\s+\S+`；Authorization 头只进请求、不进 raw 记录。测试断言 raw 行不含 `"Bearer"` / `"sk-"` / `"Authorization"` / 占位 key 字面量，通过。
3. **解析器口径未放宽**：缺 id / 重复 id / 非法标签 / 非 JSON 四类坏响应仍 `raise RuntimeError`；失败组不写标签文件（tmp packet_dir glob 为空）。

---

## 12. 第五轮补测：`strict-a-holdout` 档位 + 目录行为统一（T7 续）

- 时间戳区间：2026-11-19T18:55+08:00 ~ 2026-11-19T18:59:19+08:00
- 定向命令：

```powershell
Set-Location D:\ResearchOS
$env:PYTHONPATH="D:\ResearchOS\src"
& "D:\Anaconda\envs\reOS\python.exe" -m pytest tests/unit/test_citation_judge_api_profile.py tests/unit/test_annotator_labels.py --tb=long --disable-warnings --junitxml="$env:TEMP\researchos-junit\target2.xml"
```

- 文件范围：仅改 `tests/unit/test_citation_judge_api_profile.py`（改写 1 条 labels-out 目录用例，新增 6 条：strict-a 哈希锁定、holdout 泄漏消除、holdout 分段组合、三档路径解析、choices/缺省 baseline、raw-out 父目录自动创建）；`tests/unit/test_annotator_labels.py` 本轮未再改。未改 `src/`、`scripts/`、`benchmarks/`、其它 `docs/`、`reports/`；未 `git add` / commit。
- 分段实测（以落地源码为准）：`STRICT_A_BODY` 3014 字符、`_STRICT_EXAMPLES_HEADER` = `"## Examples\n\n"` 13 字符、`_STRICT_EX1` 826、`_STRICT_EX2` 893、`_STRICT_EX3` 952；strict-a 合计 5698，holdout = body+header+ex3 = **3979**，删除 ex1+ex2 = **1719**。任务书一度写“3,969 / 1,732”，与分段长度算术不一致；测试按分段组合与差值 1719 锁定，绝对长度取分段推导值 3979。

### 12.1 首次定向捕获：2 failed / 24 passed（真实红态，实现线部分落地）

- 汇总行（逐字）：

```text
......F..F................                                               [100%]
2 failed, 24 passed in 1.93s
```

- 失败清单与异常原文（逐字）：

```text
FAILED tests/unit/test_citation_judge_api_profile.py::test_three_profile_default_output_paths
FAILED tests/unit/test_citation_judge_api_profile.py::test_labels_out_missing_parent_is_created_and_written
```

1. 三档路径解析：holdout 后缀尚未接入 resolver（落到 baseline 空后缀）：

```text
tests\unit\test_citation_judge_api_profile.py:387: in test_three_profile_default_output_paths
    assert resolved == packet_dir / name, profile
E   AssertionError: strict-a-holdout
E   assert WindowsPath('.../packets/judge_A_labels.json') == (... / 'judge_A_labels.strict-holdout.json')
```

2. labels-out 父目录仍走旧的“返回 3”分支，未统一为自动创建：

```text
tests\unit\test_citation_judge_api_profile.py:465: in test_labels_out_missing_parent_is_created_and_written
    assert code == 0
E   assert 3 == 0
---------------------------- Captured stdout call -----------------------------
labels-out parent directory does not exist: D:\ResearchOS\.pytest_tmp\test_labels_out_missing_parent0\nested\deep
```

### 12.2 实现补齐后复跑：already green at capture（补齐后）

- 并行编码侧随后落地 `PROFILE_SUFFIXES = {"baseline": "", "strict-a": ".strict", "strict-a-holdout": ".strict-holdout"}` 与共享 `_ensure_parent(path)`（`mkdir(parents=True, exist_ok=True)`）；labels-out（judge/contrast 两路）与 raw-out（`_append_raw`）行为一致。
- 复跑：**26 passed in 0.80s**（15 个 profile 测试函数，其中解析器 3 条参数化展开为 17 个用例；annotator 9 条；非跳过）。

### 12.3 冻结口径核对结果

1. **strict-a 逐字未变**：5698 字符，sha256 `ef61880c42ce3a69ea954701bbf8b85ef962aaed934bca65c2d73ee6db2b4dc2`，与锁定值一致。
2. **holdout 泄漏消除**：不含 `24.75`、`DeepUPE5`、两条 claim 原文（`Slightly degraded performance accompanies the approach…`、`MIRNet outperforms KinD by 3.27 dB…`）及两条 evidence 原句；保留 `SASFormer`、`### Example 3`（未重编号）、`## Mandatory checks`、`NOT automatically supported`、`footnote` 与四要素关键词。
3. **目录行为一致**：`--labels-out` 与 `--raw-out` 缺失父目录均自动 `mkdir(parents=True, exist_ok=True)` 后写入；不再有 labels-out 单独返回 3 的分支。

---

## 14. 第六轮补测：V2 档位 `strict-a-v2` / `strict-a-v2-holdout`（T7 续）

- 时间戳：2026-11-19T20:31:09+08:00
- 定向命令：

```powershell
Set-Location D:\ResearchOS
$env:PYTHONPATH="D:\ResearchOS\src"
& "D:\Anaconda\envs\reOS\python.exe" -m pytest tests/unit/test_citation_judge_api_profile.py tests/unit/test_annotator_labels.py --tb=long --disable-warnings --junitxml="$env:TEMP\researchos-junit\target3.xml"
```

- 文件范围：本轮仅改 `tests/unit/test_citation_judge_api_profile.py`（三档路径用例扩为五档 judge/contrast 同构；choices 用例扩为五档 + 非法档位退出码 2；新增 V2 结构组合、V2 规则文本与守卫不回退、full V2 保留 partial 示例、V2 holdout 无泄漏、V2 档目录自动创建共 7 条）。`tests/unit/test_annotator_labels.py` 本轮未改（其中第 10 条 markdown footer 用例为并行线新增）。未改 `src/`、`scripts/`、`benchmarks/`、其它 `docs/`、`reports/`；未 `git add` / commit。

### 14.1 源码重算基准（离线导入脚本，未发起网络调用）

| 档位 / 常量 | 长度 | sha256（前 16） |
|---|---:|---|
| `STRICT_A_PROMPT`（冻结） | 5,698 | `ef61880c42ce3a69…`（完整值与锁定值一致） |
| `STRICT_A_HOLDOUT_PROMPT` | 3,979 | `cb2682f8453a5b1d…` |
| `STRICT_A_V2_BODY` | 4,825 | `d1bc74d3338395b7…` |
| `STRICT_A_V2_PROMPT` | 7,509 | `687e7af86dbeeddc…` |
| `STRICT_A_V2_HOLDOUT_PROMPT` | 5,790 | `f8a0cef846202f97…` |

- `len(STRICT_A_V2_BODY) - len(STRICT_A_BODY) == len(_STRICT_V2_AMENDMENT) == 1811`；`STRICT_A_V2_PROMPT.count("## Output") == 1`；`len(V2) - len(V2 holdout) == 1719`（删除 ex1 826 + ex2 893，与 strict-a 档同口径）。
- 五档 `PROMPT_PROFILES` / `PROFILE_SUFFIXES`：`baseline`→``、`strict-a`→`.strict`、`strict-a-holdout`→`.strict-holdout`、`strict-a-v2`→`.strict-v2`、`strict-a-v2-holdout`→`.strict-v2-holdout`。

### 14.2 首次定向捕获：already green at capture

- 首跑即 **34 passed in 0.81s**（profile 24 用例 + annotator 10 用例，非跳过）；无红态需要修复。junit 计数：tests=34，failures=0，errors=0，skipped=0。
- 全量 `tests/unit`：**670 passed, 1 warning in 159.08s**；junit 计数：tests=670，failures=0，errors=0，skipped=0。

### 14.3 V2 契约核对结果

1. **规则文本逐串在位**：`Neighbouring sentences belong to the evidence`、`Normalise typography before any absence check`、`Background: `、`Load-bearing: `、`would a reader who saw only the claim draw a stronger or different conclusion`、`qualifier = dropped by the claim` 均在 V2 完整版与 V2 holdout 中。
2. **预 V2 守卫未回退**：`footnote invalidating the cited numbers`、`NOT automatically supported`、`## Three labels`、`## Four elements to compare` 均仍在 V2 全文。
3. **删示例只发生在 holdout 档**：full V2 仍含 `24.75`、`reducing the number of diffusion steps`、`DeepUPE5`、`[100] are incorrect`；V2 holdout 不含上述及两条 claim/evidence 原句，保留 amendment 标题 `## Qualifier scope`、`### Example 3`、`SASFormer`。
4. **目录行为不回退**：V2 档下 `--labels-out` 与 `--raw-out` 缺失父目录均自动创建并写入；raw 记录 `profile == "strict-a-v2"`，必需键齐全。
5. **非法档位**：argparse 拒绝未知 `--prompt-profile`，`SystemExit` 退出码 2，发生在凭据查询与模型调用之前。

### 14.4 工作树观察（非本轮测试产物，未触碰）

- `docs/evaluation/report-support-full/` 下存在并行线冒烟运行生成的未跟踪产物：`judge_A_labels.strict-v2.json`、`judge_A_strict_v2_raw.jsonl`、`p3c/strict_v2_score/`、`strict_v2_holdout/`、`strict_v2_smoke/`（mtime 20:25:36–20:26:53，早于本轮 pytest 运行）。单元测试 fixture 全部落在 `tmp_path`，未读写这些文件；冻结 JSON/CSV 无修改。

---

## 15. 第七轮补测：`b-strict-footnote` 档位（T7 续）

- 时间戳：2026-11-19T21:30:38+08:00
- 定向命令：

```powershell
Set-Location D:\ResearchOS
$env:PYTHONPATH="D:\ResearchOS\src"
& "D:\Anaconda\envs\reOS\python.exe" -m pytest tests/unit/test_citation_judge_api_profile.py tests/unit/test_annotator_labels.py --tb=long --disable-warnings --junitxml="$env:TEMP\researchos-junit\target4.xml"
```

- 文件范围：本轮仅改 `tests/unit/test_citation_judge_api_profile.py`（五档路径/choices 用例扩为六档；新增 baseline 冻结哈希、B footnote 结构组合与长度哈希、B 规则串、B 不克隆 V2、B 保留 lenient 主体、004:03 无泄漏、B 档目录自动创建共 7 条）。`tests/unit/test_annotator_labels.py` 本轮未改。未改 `src/`、`scripts/`、`benchmarks/`、其它 `docs/`、`reports/`；未 `git add` / commit。

### 15.1 源码重算基准（离线导入脚本，未发起网络调用）

| 档位 / 常量 | 长度 | sha256 |
|---|---:|---|
| `SYSTEM_PROMPT`（baseline 冻结） | 1,329 | `665d5a9e3823b48f87eaf7f72b16bf972f8ef3bcb42707b0b08f6dac44066047` |
| `STRICT_A_PROMPT`（冻结） | 5,698 | `ef61880c42ce3a69ea954701bbf8b85ef962aaed934bca65c2d73ee6db2b4dc2` |
| `B_STRICT_FOOTNOTE_PROMPT` | 2,260 | `afa9e49df01668d2d2f2be8f25b1ca08cad4002a8be98999df27f2e27d474581` |

- `_B_FOOTNOTE_AMENDMENT` 931 字符；`_B_FOOTNOTE_HEAD` 1,091、`_B_FOOTNOTE_TAIL` 204；`B_STRICT_FOOTNOTE_PROMPT.count("Return JSON only, with this shape:") == 1`。
- 六档 `PROMPT_PROFILES` / `PROFILE_SUFFIXES`：`baseline`→``、`strict-a`→`.strict`、`strict-a-holdout`→`.strict-holdout`、`strict-a-v2`→`.strict-v2`、`strict-a-v2-holdout`→`.strict-v2-holdout`、`b-strict-footnote`→`.strict-footnote`。

### 15.2 首次定向捕获：already green at capture

- 首跑即 **41 passed in 1.67s**（profile 31 用例 + annotator 10 用例，非跳过）；无红态需要修复。junit 计数：tests=41，failures=0，errors=0，skipped=0。
- 全量 `tests/unit`：**677 passed, 1 warning in 241.49s**；junit 计数：tests=677，failures=0，errors=0，skipped=0。

### 15.3 B footnote 契约核对结果

1. **结构**：`B_STRICT_FOOTNOTE_PROMPT == HEAD + AMENDMENT + "Return JSON only, with this shape:" + TAIL`；`startswith(HEAD)`；长度 2,260；输出块仅 1 处；sha256 与锁定值一致。
2. **规则串在位**：`footnote`、`incorrect, erroneous, retracted, superseded or otherwise invalid`、``return `partial` ``、`If no footnote, correction or caveat follows the cited sentence, label exactly as before`、`A note that only explains a definition` 均逐串出现。
3. **004:03 答案无泄漏**：prompt 不含 `MIRNet` / `KinD` / `Kind` / `DeepUPE5` / `3.27` / `0.69` / `Adobe-Fivek` / `LoL` / `[100]` / `[124]`；冻结 `judge_B.json` 中 004:03 的 `claim_text` 与 `evidence_text` 全文均不在 prompt 中。
4. **未克隆 V2**：不含 `Neighbouring sentences belong to the evidence`、`Background: `、`Load-bearing: `、`Separate background setting from a load-bearing operating point`、`## Four elements to compare`。
5. **保留 B lenient 主体**：`supported: the evidence directly entails`、`partial:`、`unsupported:`、`unclear:`、`not automatically "supported"` 均在位。
6. **路径与目录**：judge 侧 `judge_B_labels.strict-footnote.json`、contrast 侧 `contrast_B_labels.strict-footnote.json`；新档 `--labels-out` / `--raw-out` 父目录缺失仍自动创建，raw 记录 `profile == "b-strict-footnote"`，必需键齐全。

### 15.4 工作树观察（非本轮测试产物，未触碰）

- `docs/evaluation/report-support-full/b_strict_footnote_smoke/`（mtime 21:23:22–21:23:35）为并行线真实模型冒烟运行产物；单元测试 fixture 全部落在 `tmp_path`，未读写该目录；冻结 JSON/CSV 无修改。


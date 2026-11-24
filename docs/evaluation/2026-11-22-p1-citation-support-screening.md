# P1 · 5 任务 report-level citation support 筛查（2026-11-22）

> **2026-11-23 更新**：本页的 900 字窗口版已被全文复核取代。全文 A_v6 为 ResearchOS 95.0%、Baseline A 93.3%、Baseline B 98.2%；原 23 条异议在全文下 23/23 一致。见 `docs/evaluation/2026-11-23-p1-fulltext-support.md`。本页保留作历史对比，`support_score.json` 未改。

## 1. 状态

- **本轮产出的是筛查值，不是校准后的主指标**：`status=SCREENING_ONLY`、`human_calibration=false`。
- `report_citation_support` 仍不能升级为 `MEASURED`；5 任务面板的该格继续保留 `NOT_MEASURED`，本文件只作为独立的筛查证据。
- 两路判官是同一模型 `deepseek-flash` 的两套冻结 prompt（A_v6 / A_v2），不是两名独立人工标注者。

## 2. 为什么做

5 任务面板只能支撑“严格事实覆盖与来源完整性领先”，不能支撑“结论更正确”。本轮把 5 个 ResearchOS 报告与 20 份 Baseline 录制报告统一成 report-level support 包，直接判定“报告打印的引文是否支持该报告句”，不再拿 quote 命中冒充语义支持。

## 3. 材料与方法

| 系统 | 报告实例 | claim 数 | 来源 |
|---|---:|---:|---|
| ResearchOS | 5（001–005，每任务 1 份） | 60 | `reports/bench-p8-round4` 的 5 个旧 run，重渲染报告 |
| Baseline A | 10（5 任务 × 2 轮） | 60 | `reports/p8-baseline-full/run1|run2/baseline_a` |
| Baseline B | 10（5 任务 × 2 轮） | 55 | `reports/p8-baseline-full/run1|run2/baseline_b` |

- 每条 claim 只对照报告自己打印的 `evidence_text` / `quote`，并附局部 `source_excerpt`。
- 每条 claim 另配一条来自不同来源的错证据，要求判官判 `unsupported`；用于检测“见到引文就 supported”。
- 判官只看到 claim / evidence / excerpt，不看到系统名；A/B/C 三组分别独立成包。
- 主判 A_v6（`strict-a-v6`，P3c v3.5 180 条 packet gate PASS 的判官）；A_v2（`strict-a-v2`）只作敏感性。
- 模型 `deepseek-flash`，temperature 0；24 次调用 / 513,200 tokens（prompt 314,744 + completion 198,456）。

## 4. 结果

### 4.1 汇总（A_v6 主判）

| 系统 | n | supported | partial | unsupported | strict | lenient | Wilson 95% CI |
|---|---:|---:|---:|---:|---:|---:|---|
| ResearchOS | 60 | 56 | 3 | 1 | **93.3%** | 98.3% | 84.1%–97.4% |
| Baseline A | 60 | 54 | 6 | 0 | **90.0%** | 100.0% | 79.9%–95.3% |
| Baseline B | 55 | 49 | 5 | 1 | **89.1%** | 98.2% | 78.2%–94.9% |

三个区间大量重叠；不能从 93.3% / 90.0% / 89.1% 的排序读出显著差异，更不能写成“ResearchOS 引用更正确”。

### 4.2 敏感性（A_v2）

| 系统 | strict | lenient |
|---|---:|---:|
| ResearchOS | 93.3% | 98.3% |
| Baseline A | **71.7%** | 100.0% |
| Baseline B | 94.5% | 100.0% |

Baseline A 从 A_v6 的 90.0% 掉到 A_v2 的 71.7%，是最大的敏感性翻转；因此本页不给单一“共识支持率”。

### 4.3 两路一致性与错误证据对照

| 系统 | 一致 | κ | PABAK | A_v6 对照拒绝 |
|---|---:|---:|---:|---:|
| ResearchOS | 60/60 | 1.000 | 1.000 | 56/60 |
| Baseline A | 45/60 | 0.235 | 0.500 | 60/60 |
| Baseline B | 47/55 | 0.048 | 0.709 | 49/55 |

ResearchOS 的 κ=1.0 是 prevalence 退化（56/60 为 supported），不可解释为“判官稳定”；Baseline A/B 的 κ 很低，说明两路 prompt 对“部分支持”的边界分歧明显。

### 4.4 逐任务 A_v6 supported / n

| task | ResearchOS | Baseline A | Baseline B |
|---|---:|---:|---:|
| aioir_001 | 12/12 | 10/12 | 7/9 |
| aioir_002 | 11/12 | 10/12 | 11/12 |
| aioir_003 | 11/12 | 12/12 | 10/11 |
| aioir_004 | 11/12 | 11/12 | 9/11 |
| aioir_005 | 11/12 | 11/12 | 12/12 |

## 5. 怎么读

- **覆盖与支持是两个轴**：Baseline A 的严格事实覆盖只有 23.3%，但 A_v6 的引文支持率仍有 90.0%；报告可以“引文正确但只覆盖少量任务事实”，也可以“覆盖任务事实但引文只支持一部分”。
- **支持率高不等于报告正确**：本包只判断单条 claim 与它自己打印的引文，不判断报告是否覆盖任务、是否遗漏反证、是否结论过强。
- **不能把筛查值填进面板的主指标格**：面板的 `citation_support` 仍是 `NOT_MEASURED`；本文件只增加一层可复核的筛查证据。

## 6. 局限

1. 没有真人盲标；A_v6/A_v2 是同一模型的两套 prompt，不是独立标注者。
2. A_v6 的 P3c v3.5 gate PASS 建立在 `HUMAN_REVIEWED_AI_GOLD_V6_BOUNDARY` 上，不是独立人工 blind gold；不能把该 gate 当作本包的真人校准。
3. ResearchOS 报告为抽取式（`report_verbatim_rate=1.0`），支持率主要是“引文就是被引句”的构造性上限；Baseline 报告是模型改写，引用支持率不能与 ResearchOS 等同解释。
4. Baseline A/B 是 2026-11-17 `deepseek-v4-pro` 的录制输出；ResearchOS round4 的模型名未记录在 scorecard，不能视为同模型对比。
5. 分母按报告实例：ROS 5 份、A 10 份、B 10 份；不按任务平均。
6. Baseline 表格式 quote 有少量无法在源文中定位，`source_excerpt` 退化为 quote 本身（A 7/60、B 20/55）；判官仍只对照 quote，不使用退化 excerpt 作为额外证据。

## 7. 产物与复现

| 产物 | 路径 |
|---|---|
| 筛查报告（HTML） | `reports/full-paper-test-llm/p1_citation_support.html` |
| 筛查分数 JSON / Markdown | `reports/full-paper-test-llm/p1-support/support_score.json` / `.md` |
| ResearchOS 报告与 packet | `reports/full-paper-test-llm/p1-support/ros-reports/`、`ros-packet/` |
| Baseline A/B packet | `reports/full-paper-test-llm/p1-support/baseline_a/`、`baseline_b/` |
| 建包脚本 | `scripts/render_p8_reports.py`、`scripts/judge_report_support.py`、`scripts/build_p1_baseline_support_packet.py` |
| 判官与评分 | `scripts/run_citation_judge_api.py`、`scripts/score_p1_support.py` |
| 单测 | `tests/unit/test_benchmark_support.py` |

```powershell
cd D:\ResearchOS
$env:PYTHONPATH='D:\ResearchOS\src'

python scripts/render_p8_reports.py --db reports/bench-p8-round4/bench.db `
  --scorecard reports/bench-p8-round4/scorecard.json `
  --out reports/full-paper-test-llm/p1-support/ros-reports

python scripts/judge_report_support.py `
  --report-dir reports/full-paper-test-llm/p1-support/ros-reports `
  --db reports/bench-p8-round4/bench.db `
  --out reports/full-paper-test-llm/p1-support/ros-packet --expected-count 60

python scripts/build_p1_baseline_support_packet.py

# A_v6 / A_v2 各 3 个包；具体 labels-out 见脚本与 packet 目录
python scripts/run_citation_judge_api.py --judge A --packet-dir ... `
  --prompt-profile strict-a-v6 --api-key-file D:\whale.txt --labels-out ...
python scripts/run_citation_judge_api.py --judge B --packet-dir ... `
  --prompt-profile strict-a-v2 --api-key-file D:\whale.txt --labels-out ...
python scripts/run_citation_judge_api.py --contrast A --packet-dir ... `
  --prompt-profile strict-a-v6 --api-key-file D:\whale.txt --labels-out ...

python scripts/score_p1_support.py
```

## 8. 下一步

- 若要把 `report_citation_support` 从 `SCREENING_ONLY` 升级：抽 30–50 条（按系统/任务分层）做**真人盲标**，两人独立 + 第三裁决，先锁定 κ/agreement 门禁；本包的模型标签只能作为待比较的筛查值，不能当 gold。
- 在完成真人校准前，5 任务面板仍需保留 `citation_support=NOT_MEASURED`，不得用本页的 93.3% / 90.0% / 89.1% 替换。

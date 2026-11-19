# Report-level citation support（真实 `deepseek-flash`）

- **样本**：35 条合成报告 claim（5 个任务）
- **状态**：**SCREENING_ONLY**
- **A/B 原始一致率**：0.9714
- **Cohen κ**：0.0000
- **PABAK**：0.9429
- **A/B 严重错误证据对照**：A 35/35 unsupported，B 35/35 unsupported

## 标签分布

| judge | supported | partial | unsupported | unclear |
|---|---:|---:|---:|---:|
| A | 35 | 0 | 0 | 0 |
| B | 34 | 1 | 0 | 0 |

## 每任务

| task | n | A supported | B supported |
|---|---:|---:|---:|
| aioir_001 | 5 | 5 | 5 |
| aioir_002 | 7 | 7 | 7 |
| aioir_003 | 7 | 7 | 7 |
| aioir_004 | 8 | 8 | 8 |
| aioir_005 | 8 | 8 | 7 |

## 口径

- A strict = 1.0000；B strict = 0.9714
- A lenient = 1.0000；B lenient = 1.0000
- 不一致 id：report:aioir_005:01
- token：8 次调用，prompt 43402 / completion 13819 / total 57221

## 边界

Report-level citation-support rate on synthesized report sentences; each claim is judged against only the evidence citation printed in the report. Raw A/B agreement is 0.9714 (n=35); Cohen kappa is 0.0000. Small sample (n<200): prevalence is low; kappa is unstable and must not be read as a precise population estimate. Kappa <0.60: the report-level support metric is SCREENING_ONLY, not a calibrated main metric. Judge A used only 'supported', so kappa is prevalence-degenerate; PABAK and the contrast rejection rate are reported as diagnostics.

这不是把 `report_citation_support` 直接改成 100%；κ<0.60 时只能作为筛查值。

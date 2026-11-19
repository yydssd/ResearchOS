# P3c 标注者标签评分

- **样本 n**：35
- **标注者类型**：model
- **门禁**：**SCREENING_ONLY**；**human_calibration**：False

## 标签分布

| label | count |
|---|---:|
| supported | 34 |
| partial | 1 |
| unsupported | 0 |
| unclear | 0 |

## 与既有标注者对照

| comparator | agreement | kappa | PABAK | Wilson CI | degenerate |
|---|---:|---:|---:|---|---|
| A | 0.9714 | null | 0.9429 | [0.8547, 0.9949] | True |
| B | 1.0000 | 1.0000 | 1.0000 | [0.9011, 1.0000] | False |
| subagent | 0.9429 | -0.0294 | 0.8857 | [0.8139, 0.9842] | False |

## 异常记录

- labels_missing（0）：无
- ids_unknown（0）：无
- ids_duplicate（0）：无

## 备注

- n=35 paired labels; denominator = canonical packet ids carrying a non-empty allowed label in the input file.
- Annotator kind: model. Model annotator: human_calibration is always false; this run can evidence reproducibility between model annotators only.
- A: single-category distribution on one side; kappa is prevalence-degenerate and undefined. PABAK and raw agreement are reported as diagnostics only.
- Gate SCREENING_ONLY: annotator is not human; consensus kappa -0.0294 < 0.60.

κ 在退化分布下记为 null，不伪造 0.0；本评分只作筛查性证据，不构成人类校准结论。

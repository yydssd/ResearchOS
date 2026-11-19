# P3c 标注者标签评分

- **样本 n**：35
- **标注者类型**：human
- **门禁**：**SCREENING_ONLY**；**human_calibration**：False
- **consensus κ**（min(kappa.A,kappa.B)）：0.0000

## 标签分布

| label | count |
|---|---:|
| supported | 33 |
| partial | 2 |
| unsupported | 0 |
| unclear | 0 |

## 与既有标注者对照

| comparator | agreement | kappa | PABAK | Wilson CI | degenerate |
|---|---:|---:|---:|---|---|
| A | 0.9429 | 0.0000 | 0.8857 | [0.8139, 0.9842] | True |
| B | 0.9714 | 0.6535 | 0.9429 | [0.8547, 0.9949] | False |
| subagent | 0.9714 | 0.6535 | 0.9429 | [0.8547, 0.9949] | False |

## 异常记录

- labels_missing（0）：无
- ids_unknown（0）：无
- ids_duplicate（0）：无

## 备注

- n=35 paired labels; denominator = canonical packet ids carrying a non-empty allowed label in the input file.
- Annotator kind: human. Human calibration candidate only when n>=30, kappa.A and kappa.B are both defined, and their minimum >= 0.60.
- A computable kappa of 0.0 means no agreement beyond chance; it is not a missing-data or undefined result.
- `degenerate` marks a single-category prevalence on one side and is a diagnostic only; it does not mean kappa is incalculable.
- The gate uses the minimum of kappa.A and kappa.B; the subagent kappa is diagnostic only and does not enter the gate.
- A: single-category distribution on one side; degenerate is a prevalence diagnostic only and does not mean kappa is incalculable. PABAK and raw agreement are reported alongside.
- Gate SCREENING_ONLY: min(kappa.A,kappa.B) 0.0000 < 0.60.

κ 仅在无配对或期望一致率为 1 时记为 null（不伪造 0.0）；单侧常数的 degenerate 只是诊断。本评分只作筛查性证据，不构成人类校准结论。

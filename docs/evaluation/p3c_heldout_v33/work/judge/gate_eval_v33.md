# P3c v3.3 — Gate Evaluation

**Overall: `PROBE_ONLY`** (primary judge: A_v5)

Reasons:

- A_v5 metric failures: supported_specificity, partial_recall

## V layer

| Check | Value | Threshold | Pass |
|---|---:|---:|---|
| supported_rate | 1.0 | 1.0 | True |
| agreement | 1.0 | 0.98 | True |

## N layer

| Judge | Supported specificity | Partial recall | Unsupported recall | Balanced acc | Unclear |
|---|---:|---:|---:|---:|---:|
| A_v2 | 0.9722 | 0.7222 | 0.9444 | 0.8813 | 0.0 |
| A_v5 | 0.9444 | 0.5556 | 1.0 | 0.8519 | 0.0 |

## Coverage and structural trigger

- N labeled: 80/80 (unlabeled: none)
- Hardcase supported: 0.1 (4/40)
- N minority: 36 (threshold 20)

**A_v5 metric failures:** supported_specificity, partial_recall.

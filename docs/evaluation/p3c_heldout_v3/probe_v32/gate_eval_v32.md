# P3c v3.2 - Gate Evaluation

**Overall: `PROBE_ONLY`** (primary judge: A_v2)

Reasons:

- hardcase supported 13/31=41.9% > 20% pre-registered threshold
- hardcase all-31 supported floor 13/31=41.9% > 20%
- N minority 19 < 20 pre-registered minimum
- A_v2 metric failures: balanced_accuracy

## V layer

| Check | Value | Threshold | Pass |
|---|---:|---:|---|
| supported_rate | 1.0 | 1.0 | True |
| agreement | 1.0 | 0.98 | True |

## N layer

| Judge | Supported specificity | Partial recall | Unsupported recall | Balanced acc | Unclear |
|---|---:|---:|---:|---:|---:|
| A_v2 | 1.0 | 0.8889 | 0.8 | 0.7906 | 0.0 |
| A_v3 | 1.0 | 0.8889 | 0.8 | 0.7743 | 0.0 |
| B | 1.0 | 0.8889 | 0.2 | 0.5662 | 0.0 |

## Coverage and structural trigger

- N labeled: 60/60 (unlabeled: none)
- Hardcase supported: 41.9% (13/31)
- Hardcase all-31 supported floor: 41.9% (13/31)
- N minority: 19 (threshold 20)

**A_v2 metric failures:** balanced_accuracy

The hardcase ceiling is the binding failure; A_v2's remaining metric failures on the full 60 labels: balanced_accuracy.

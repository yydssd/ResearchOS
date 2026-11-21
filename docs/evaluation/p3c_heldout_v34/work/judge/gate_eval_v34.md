# P3c v3.4 — Provisional Gate Evaluation

**Overall: `PASS`** (primary judge: A_v6)

- Gold: provisional AI-consensus (`PROVISIONAL_AI_GOLD`, human_confirmed=false, effective=false); NOT a human blind label.
- Figures are **not equivalently comparable** to the v3.3 human-gold gate.

Reasons:

- none

## V layer

| Check | Value | Threshold | Pass |
|---|---:|---:|---|
| supported_rate | 1.0 | 1.0 | True |
| agreement | 1.0 | 0.98 | True |

## N layer

| Judge | Supported specificity | Partial recall | Unsupported recall | Balanced acc | Unclear |
|---|---:|---:|---:|---:|---:|
| A_v2 | 0.9429 | 0.7 | 1.0 | 0.8852 | 0.0 |
| A_v6 | 1.0 | 1.0 | 0.9333 | 0.963 | 0.0 |

## Coverage and structural trigger

- N labeled: 80/80 (unlabeled: none)
- Hardcase supported: 0.125 (5/40)
- N minority: 35 (threshold 20)

**A_v6 metric failures:** .

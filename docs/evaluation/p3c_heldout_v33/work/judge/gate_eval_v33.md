# P3c v3.3 — Gate Evaluation

**Overall: `PROBE_ONLY`** (primary judge: A_v5)

Reasons:

- A_v5 metric failures: supported_specificity, partial_recall

## 决策记录

- decision: `ACCEPT_PROBE_ONLY_A_V5`
- accepted_by: `user`
- accepted_at: `2026-11-21`
- gate_policy：primary_judge `A_v5`；secondary_role `A_v2 为同 packet 配对证据，不参与门禁判定`；post_hoc_changes `none`
- 结论维持 PROBE_ONLY，主判 A v5，A v2 仅作配对证据；未做 post-hoc 更换主判、未调阈值、未改标签。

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

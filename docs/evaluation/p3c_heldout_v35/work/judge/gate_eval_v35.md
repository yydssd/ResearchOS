# P3c v3.5 — Gate Evaluation (Human-Reviewed AI Gold)

**Overall: `PASS`** (primary judge: A_v6)

- Gold: human-reviewed AI consensus (`HUMAN_REVIEWED_AI_GOLD`, human_confirmed=true, effective=true); NOT an independent human blind label.
- Figures are **not equivalently comparable** to the v3.3 human-gold gate.

## User review acceptance

- 2026-11-22: user reviewed all 80 AI consensus labels and confirmed correct; accepted A_v6 `PASS`.
- `labels_ai_consensus_v35.json` changed metadata only; labels remain 44/23/13; gold sha `a94c252bae81d3661e439ada3849c2bdb18bc3f73406e0be0b4b28533e58cea5`.
- `effective=true`; comparability to v3.3 remains **false** (human-reviewed AI gold, not independent blind human labeling).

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
| A_v2 | 1.0 | 0.7826 | 0.3077 | 0.6665 | 0.0 |
| A_v6 | 1.0 | 0.9565 | 0.8462 | 0.9191 | 0.0 |

## Gold class counts

| Gold label | Count | Minimum | Pass |
|---|---:|---:|---|
| supported | 44 | 35 | True |
| partial | 23 | 20 | True |
| unsupported | 13 | 10 | True |

## Hash and coverage checks

| Check | Value | Pass |
|---|---|---|
| packet_matches_build_summary | True | True |
| gold_sha_present | a94c252bae81d3661e439ada3849c2bdb18bc3f73406e0be0b4b28533e58cea5 | True |
| v6_prompt_sha | True | True |
| v2_prompt_sha | True | True |
| judge A_v2 labeled 180/180 | 180 | True |
| judge A_v6 labeled 180/180 | 180 | True |

## Coverage and structural trigger

- N labeled: 80/80 (unlabeled: none)
- Hardcase supported: 0.1 (4/40)
- N minority: 36 (threshold 20)

**A_v6 metric failures:** none.

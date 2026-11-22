# P3c v3.5 — Provisional Gate Evaluation

**Overall: `PASS`** (primary judge: A_v6)

- Gold: provisional AI-consensus (`PROVISIONAL_AI_GOLD`, human_confirmed=false, effective=false); NOT a human blind label.
- Figures are **not equivalently comparable** to the v3.3 human-gold gate.

## User review acceptance

- 2026-11-22: user reviewed all 80 AI consensus labels and confirmed correct; accepted A_v6 provisional `PASS`.
- `labels_ai_consensus_v35.json` bytes unchanged (`98414e3b…b194be`); no v3.6 rerun.
- `effective=false`: this is user review of AI labels, not independent human blind labeling; the gate remains provisional.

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
| gold_sha_present | 98414e3ba3df7227ae9a5055ee06cd741811ae4fab096af64598efb4e8b194be | True |
| v6_prompt_sha | True | True |
| v2_prompt_sha | True | True |
| judge A_v2 labeled 180/180 | 180 | True |
| judge A_v6 labeled 180/180 | 180 | True |

## Coverage and structural trigger

- N labeled: 80/80 (unlabeled: none)
- Hardcase supported: 0.1 (4/40)
- N minority: 36 (threshold 20)

**A_v6 metric failures:** none.

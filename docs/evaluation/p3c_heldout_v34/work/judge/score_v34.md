# P3c Held-out v3.4 — Provisional Judge Score

**Gold:** `docs\evaluation\p3c_heldout_v34\labels_ai_consensus_v34.json` (status AI_CONSENSUS_PROVISIONAL, evidence_class PROVISIONAL_AI_GOLD, human_confirmed=False, effective=False).

> Provisional AI-consensus gold, NOT a human blind label. These figures are not equivalently comparable to the v3.3 human-gold results.

80 of 80 N claims scored; unlabeled: none. V=100 handled by the deterministic verbatim short-circuit.

Packet hash: `f056e09525d7916eef057bfb45d2947462477df0f49256d03cf32d104ef5d14d`

| Judge | Exact agree | κ | Balanced acc | Supported specificity | Supported recall | Partial recall | Unsupported recall |
|---|---:|---:|---:|---:|---:|---:|---:|
| A_v6 | 77/80 (0.9625) | 0.9368 | 0.963 | 35/35 | 43/45 | 20/20 | 14/15 |
| A_v2 | 72/80 (0.9000) | 0.8302 | 0.8852 | 33/35 | 43/45 | 14/20 | 15/15 |

## Hardcase vs natural

| Judge | Hardcase exact | Hardcase supported recall | Natural exact | Natural supported recall |
|---|---:|---:|---:|---:|
| A_v6 | 38/40 | 4/5 | 39/40 | 39/40 |
| A_v2 | 33/40 | 4/5 | 39/40 | 39/40 |

## Cross-judge agreement (N layer)

- A_v6_vs_A_v2: 73/80 = 0.9125

# P3c Held-out v3.5 — Judge Score (Human-Reviewed AI Gold)

**Gold:** `docs\evaluation\p3c_heldout_v35\labels_ai_consensus_v35.json` (status HUMAN_REVIEWED_AI_GOLD_V6_BOUNDARY, evidence_class HUMAN_REVIEWED_AI_GOLD, human_confirmed=True, effective=True).

> Human-reviewed AI-consensus gold, NOT an independent human blind label. These figures are not equivalently comparable to the v3.3 human-gold results.

80 of 80 N claims scored; unlabeled: none. V=100 handled by the deterministic verbatim short-circuit.

Packet hash: `b93ae5f4364e85f145e00168fdc93c9d026a16091511a99a42cdad94ebf151d9`

| Judge | Exact agree | κ | Balanced acc | Supported specificity | Supported recall | Partial recall | Unsupported recall |
|---|---:|---:|---:|---:|---:|---:|---:|
| A_v6 | 75/80 (0.9375) | 0.8952 | 0.9191 | 36/36 | 42/44 | 22/23 | 11/13 |
| A_v2 | 62/80 (0.7750) | 0.625 | 0.6665 | 36/36 | 40/44 | 18/23 | 4/13 |

## Hardcase vs natural

| Judge | Hardcase exact | Hardcase supported recall | Natural exact | Natural supported recall |
|---|---:|---:|---:|---:|
| A_v6 | 37/40 | 4/4 | 38/40 | 38/40 |
| A_v2 | 26/40 | 4/4 | 36/40 | 36/40 |

## Cross-judge agreement (N layer)

- A_v6_vs_A_v2: 65/80 = 0.8125

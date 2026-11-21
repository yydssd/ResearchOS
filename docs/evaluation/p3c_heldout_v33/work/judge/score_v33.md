# P3c Held-out v3.3 — Formal Judge Score

**Gold:** `docs\evaluation\p3c_heldout_v33\labels_effective_v33.json` (status FROZEN). 80 of 80 N claims scored; unlabeled: none. V=100 handled by the deterministic verbatim short-circuit.

Packet hash: `87092269317ddc6e4e207ba491c8abed40fc59c4bf7a29e609722c0bd5bed442`

| Judge | Exact agree | κ | Balanced acc | Supported specificity | Supported recall | Partial recall | Unsupported recall |
|---|---:|---:|---:|---:|---:|---:|---:|
| A_v5 | 72/80 (0.9000) | 0.83 | 0.8519 | 34/36 | 44/44 | 10/18 | 18/18 |
| A_v2 | 73/80 (0.9125) | 0.8532 | 0.8813 | 35/36 | 43/44 | 13/18 | 17/18 |

## Hardcase vs natural

| Judge | Hardcase exact | Hardcase supported recall | Natural exact | Natural supported recall |
|---|---:|---:|---:|---:|
| A_v5 | 32/40 | 4/4 | 40/40 | 40/40 |
| A_v2 | 34/40 | 4/4 | 39/40 | 39/40 |

## Cross-judge agreement (N layer)

- A_v5_vs_A_v2: 73/80 = 0.9125

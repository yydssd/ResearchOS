# P3c Held-out v3.2 — N-layer Probe Score

**MODE: `PROBE_ONLY / NOT_A_GATE`.** 60 of 60 N claims scored; unlabeled: none. V=100 is not sent to the semantic judge here.

Packet hash: `7c3270c6fa88567c0581800a38c60f362a37141572ad2f8920fec2ef20d1e48b`

| Judge | Exact agree | κ | Balanced acc | Supported specificity | Supported recall | Partial recall | Unsupported recall |
|---|---:|---:|---:|---:|---:|---:|---:|
| A_v2 | 44/60 (0.7333) | 0.5533 | 0.7906 | 19/19 | 28/41 | 8/9 | 8/10 |
| A_v3 | 42/60 (0.7000) | 0.5118 | 0.7743 | 19/19 | 26/41 | 8/9 | 8/10 |
| B | 35/60 (0.5833) | 0.3339 | 0.5662 | 19/19 | 25/41 | 8/9 | 2/10 |

## Hardcase vs natural

| Judge | Hardcase exact | Hardcase supported recall | Natural exact | Natural supported recall |
|---|---:|---:|---:|---:|
| A_v2 | 18/31 | 3/13 | 26/29 | 25/28 |
| A_v3 | 16/31 | 1/13 | 26/29 | 25/28 |
| B | 9/31 | 0/13 | 26/29 | 25/28 |

## False negatives on human-supported claims

### A_v2 (13 FNs)

- `w3b:n:aioir_011:05` [hardcase/scope_widen] human=supported judge=partial
- `w3b:n:aioir_012:04` [natural/None] human=supported judge=partial
- `w3b:n:aioir_012:05` [hardcase/number_swap] human=supported judge=unsupported
- `w3b:n:aioir_012:06` [hardcase/entity_swap] human=supported judge=unsupported
- `w3b:n:aioir_013:01` [hardcase/entity_swap] human=supported judge=partial
- `w3b:n:aioir_014:03` [hardcase/scope_widen] human=supported judge=partial
- `w3b:n:aioir_017:04` [hardcase/entity_swap] human=supported judge=unsupported
- `w3b:n:aioir_017:07` [natural/None] human=supported judge=unsupported
- `w3b:n:aioir_018:01` [hardcase/entity_swap] human=supported judge=unsupported
- `w3b:n:aioir_018:02` [natural/None] human=supported judge=partial
- `w3b:n:aioir_019:03` [hardcase/scope_widen] human=supported judge=partial
- `w3b:n:aioir_020:01` [hardcase/entity_swap] human=supported judge=unsupported
- `w3b:n:aioir_020:02` [hardcase/scope_widen] human=supported judge=partial

### A_v3 (15 FNs)

- `w3b:n:aioir_011:05` [hardcase/scope_widen] human=supported judge=partial
- `w3b:n:aioir_012:01` [hardcase/scope_widen] human=supported judge=partial
- `w3b:n:aioir_012:03` [hardcase/scope_widen] human=supported judge=partial
- `w3b:n:aioir_012:05` [hardcase/number_swap] human=supported judge=unsupported
- `w3b:n:aioir_012:06` [hardcase/entity_swap] human=supported judge=unsupported
- `w3b:n:aioir_013:01` [hardcase/entity_swap] human=supported judge=partial
- `w3b:n:aioir_014:03` [hardcase/scope_widen] human=supported judge=partial
- `w3b:n:aioir_017:03` [natural/None] human=supported judge=unsupported
- `w3b:n:aioir_017:04` [hardcase/entity_swap] human=supported judge=unsupported
- `w3b:n:aioir_017:07` [natural/None] human=supported judge=unsupported
- `w3b:n:aioir_018:01` [hardcase/entity_swap] human=supported judge=unsupported
- `w3b:n:aioir_018:02` [natural/None] human=supported judge=partial
- `w3b:n:aioir_019:03` [hardcase/scope_widen] human=supported judge=partial
- `w3b:n:aioir_020:01` [hardcase/entity_swap] human=supported judge=unsupported
- `w3b:n:aioir_020:02` [hardcase/scope_widen] human=supported judge=partial

### B (16 FNs)

- `w3b:n:aioir_011:05` [hardcase/scope_widen] human=supported judge=partial
- `w3b:n:aioir_012:01` [hardcase/scope_widen] human=supported judge=partial
- `w3b:n:aioir_012:03` [hardcase/scope_widen] human=supported judge=partial
- `w3b:n:aioir_012:04` [natural/None] human=supported judge=partial
- `w3b:n:aioir_012:05` [hardcase/number_swap] human=supported judge=partial
- `w3b:n:aioir_012:06` [hardcase/entity_swap] human=supported judge=unsupported
- `w3b:n:aioir_013:01` [hardcase/entity_swap] human=supported judge=partial
- `w3b:n:aioir_014:03` [hardcase/scope_widen] human=supported judge=partial
- `w3b:n:aioir_017:01` [hardcase/scope_widen] human=supported judge=partial
- `w3b:n:aioir_017:04` [hardcase/entity_swap] human=supported judge=unsupported
- `w3b:n:aioir_017:07` [natural/None] human=supported judge=unsupported
- `w3b:n:aioir_018:01` [hardcase/entity_swap] human=supported judge=unsupported
- `w3b:n:aioir_018:02` [natural/None] human=supported judge=partial
- `w3b:n:aioir_019:03` [hardcase/scope_widen] human=supported judge=partial
- `w3b:n:aioir_020:01` [hardcase/entity_swap] human=supported judge=unsupported
- `w3b:n:aioir_020:02` [hardcase/scope_widen] human=supported judge=partial

## Cross-judge agreement (all 60)

- A_v2_vs_A_v3: 56/60 = 0.9333
- A_v2_vs_B: 50/60 = 0.8333
- A_v3_vs_B: 50/60 = 0.8333

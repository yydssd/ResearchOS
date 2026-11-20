# Verbatim bypass score

- packet: `docs\evaluation\p3c_expand`
- human labels: `docs\evaluation\p3c_expand\labels_user.v2.json`
- originals: 83
- human distribution: {'supported': 77, 'partial': 5, 'unsupported': 1, 'unclear': 0}

| judge | before agreement | before κ | before FP | after agreement | after κ | after FP | changed |
|---|---:|---:|---:|---:|---:|---:|---:|
| A_v2 | 0.9639 (80/83) | 0.7111 | 1 | 0.9759 (81/83) | 0.7899 | 0 | 1 |
| A_v3 | 0.9880 (82/83) | 0.9175 | 1 | 1.0000 (83/83) | 1.0000 | 0 | 1 |
| B | 0.9277 (77/83) | 0.2350 | 1 | 0.9398 (78/83) | 0.2770 | 0 | 1 |

## Changed claims

### A_v2
- `exp:ledger:aioir_002:11`: partial -> supported

### A_v3
- `exp:ledger:aioir_001:03`: partial -> supported

### B
- `exp:ledger:aioir_004:09`: unclear -> supported


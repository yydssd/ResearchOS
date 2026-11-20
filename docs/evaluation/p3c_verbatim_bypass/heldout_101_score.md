# Verbatim bypass score

- packet: `docs\evaluation\p3c_heldout_v2`
- human labels: `docs\evaluation\p3c_heldout_v2\labels_user.v2_hardcase.json`
- originals: 101
- human distribution: {'supported': 98, 'partial': 1, 'unsupported': 2, 'unclear': 0}

| judge | before agreement | before κ | before FP | after agreement | after κ | after FP | changed |
|---|---:|---:|---:|---:|---:|---:|---:|
| A_v2 | 0.9802 (99/101) | 0.7433 | 2 | 1.0000 (101/101) | 1.0000 | 0 | 2 |
| A_v3 | 0.9703 (98/101) | 0.6572 | 3 | 1.0000 (101/101) | 1.0000 | 0 | 3 |
| B | 0.9505 (96/101) | 0.4868 | 4 | 0.9901 (100/101) | 0.8297 | 0 | 5 |

## Changed claims

### A_v2
- `ho2:aioir_006:08`: unclear -> supported
- `ho2:aioir_009:04`: partial -> supported

### A_v3
- `ho2:aioir_010:08`: partial -> supported
- `ho2:aioir_006:08`: unclear -> supported
- `ho2:aioir_009:04`: partial -> supported

### B
- `ho2:aioir_006:08`: unclear -> supported
- `ho2:aioir_007:27`: unclear -> supported
- `ho2:aioir_006:02`: partial -> supported
- `ho2:aioir_006:04`: unclear -> supported
- `ho2:aioir_007:24`: unclear -> supported


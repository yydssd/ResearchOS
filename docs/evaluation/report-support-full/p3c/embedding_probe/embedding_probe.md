# Judge-A embedding probe

- model: `sentence-transformers/all-MiniLM-L6-v2` (384d, mean pooling)
- n: **35** (supported 33 / partial 2)
- packet: `D:\ResearchOS\docs\evaluation\report-support-full\judge_A.json`
- labels: `D:\ResearchOS\docs\evaluation\report-support-full\p3c\labels_user.json`

## 1. Two partial claims vs the rest

| claim | cos(claim,evidence) | cos(claim,excerpt) | cos(evidence,excerpt) | PCA-5 distance |
|---|---:|---:|---:|---:|
| `report:aioir_004:03` | 0.8884 | 0.7767 | 0.8914 | 0.1288 |
| `report:aioir_005:01` | 0.9137 | 0.4822 | 0.4409 | 0.0795 |

| supported median | 0.9402 | 0.6647 | 0.7144 | 0.0797 |

## 2. Separability metrics

| score | direction | AUC | best in-sample kappa | LOO kappa | predicted partial (in-sample) |
|---|---|---:|---:|---:|---:|
| cos_ce (lower => partial) | lower is partial-like | 0.7576 | 0.2081 | 0.0633 | 12 |
| cos_cx (lower => partial) | lower is partial-like | 0.5909 | 0.2222 | 0.1797 | 5 |
| cos_ex (lower => partial) | lower is partial-like | 0.5303 | 0.6535 | 0.6535 | 1 |
| cos_cx - cos_ce (higher => partial) | claim is less like the cited sentence than the excerpt | 0.5303 | 0.2222 | 0.1797 | 5 |
| pca5_dist (higher => partial) | larger PCA distance | 0.6667 | 0.1797 | 0.1797 | 6 |
| pca10_dist (higher => partial) | larger PCA distance | 0.6818 | 0.1797 | 0.1797 | 6 |
| logistic LOO prob | higher => partial | 0.0000 | -0.1053 | n/a | 10 |
| logistic LOTO prob | higher => partial | 0.0455 | -0.0938 | n/a | 6 |

## 3. PCA explained variance

| component | explained | cumulative |
|---|---:|---:|
| PC1 | 0.1411 | 0.1411 |
| PC2 | 0.0967 | 0.2378 |
| PC3 | 0.0918 | 0.3296 |
| PC4 | 0.0857 | 0.4153 |
| PC5 | 0.0657 | 0.4810 |
| PC6 | 0.0522 | 0.5332 |
| PC7 | 0.0385 | 0.5717 |
| PC8 | 0.0344 | 0.6061 |
| PC9 | 0.0321 | 0.6382 |
| PC10 | 0.0288 | 0.6670 |

## 4. Notes

- `cos` is a continuous similarity; it is **not** a kappa. Kappa is computed only after thresholding.
- `best in-sample kappa` is optimistic: the threshold is chosen on the same 35 labels.
- `LOO kappa` chooses the threshold on the other 34 and predicts the held-out one; with only 2 partials it is still unstable.
- `PCA-5 distance` is the Euclidean distance between claim and evidence after PCA (5 components); it is a diagnostic, not a supervised support score.
- The logistic probe uses `[cos_ce, cos_cx, cos_ex, pca5_dist]` with leave-one-out and leave-one-task-out; it is a feature-level baseline, not a new judge.

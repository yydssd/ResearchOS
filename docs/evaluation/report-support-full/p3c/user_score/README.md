# P3c 用户真人标签评分（33 supported / 2 partial）

- **标签来源**：用户通读 35 条 claim 后确认选项 B——保留 `report:aioir_005:01`、`report:aioir_004:03` 的 `partial`，其余 33 条 `supported`。标签文件 `labels_user.json`，`annotator_kind=human`，`annotator=user`。
- **实测**（`score_annotator_labels.py --annotator-kind human`）：

| comparator | agreement | κ | PABAK | 说明 |
|---|---:|---:|---:|---|
| judge A | 0.9429 | **0.0** | 0.8857 | A 全 supported，单侧常数；κ 可算但为 0 |
| judge B | 0.9714 | **0.6535** | 0.9429 | 单独已过 0.60 |
| 既有子 agent | 0.9714 | 0.6535 | 0.9429 | 诊断，不进 gate |

- **gate**：`SCREENING_ONLY`；`consensus_kappa = min(κA, κB) = 0.0`；`human_calibration=false`。
- **结论**：瓶颈不是用户标签，而是 **judge A 退化**（35/35 supported）。下一步应修 judge A 的 prompt 后重跑 A；B 的 0.6535 已显示真人标签与 B 的一致性过线。
- **文件**：`annotation_score.json` / `annotation_score.md` 由评分脚本生成；本 README 补充解释，不要手改 JSON。`annotation_score.md` 末尾的“只作筛查性证据”是脚本通用脚注；本目录的 `annotator_kind=human`，但因 gate 未通过，仍不是已通过的校准结论。

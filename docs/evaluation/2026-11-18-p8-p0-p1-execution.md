# P8 P0/P1 执行记录

- **日期**：2026-11-18
- **范围**：P0 artifact 审计 + P1 citation 50 条互盲校准
- **API 调用**：0
- **未 commit**

## P0：artifact 审计

脚本：`scripts/audit_p8_artifacts.py`  
产物：`reports/p8-closeout-p8-real/artifact_audit.json`、`artifact_audit.md`

| 项 | 结果 |
|---|---:|
| memo | 5 |
| claim | 1,004（921 SUPPORTED + 83 UNSUPPORTED） |
| Finding | 1,004 |
| 总字符 | 915,012（平均 183,002/篇） |
| claim == evidence | **921/921 SUPPORTED；921/1,004 = 91.73% 全部 claim** |
| 重复 claim | 0 |
| 每 fact claim | 60–81 |
| 结论句 | 每篇 2 句，共 10 句 |

结论：round4 的 `memo` 是 **claim/evidence 账本**，不是 synthesized report；`memo_chars`、claim 数、completeness 都不能按“报告质量”读。

## P1：50 条 citation 互盲校准

- 包里：`docs/evaluation/citation-calibration-50/packet.json`（50 条，隐藏 judge 标签）
- 独立标注：`docs/evaluation/citation-calibration-50/labels_subagent.json`（子 agent，`blind_to_judge=true`）
- 对照：`reports/p8-closeout-p8-real/calibration_private_gold.json`
- 比较：`reports/p8-closeout-p8-real/calibration_comparison.json`
- 报告：`docs/evaluation/2026-11-18-p8-citation-calibration.md`

### 结果

| 指标 | 值 |
|---|---:|
| n | 50 |
| agreement | **68.0%** |
| Cohen's κ | **0.3025** |
| judge A | supported 30 / partial 8 / unclear 7 / unsupported 5 |
| 子 agent | supported 44 / partial 1 / unclear 0 / unsupported 5 |

混淆矩阵的关键格：

- judge A `partial` 8 条 → 子 agent **7 supported + 1 unsupported**；没有一条保留 partial。
- judge A `unclear` 7 条 → 子 agent **7 supported**。
- judge A `supported` 30 条、`unsupported` 5 条基本稳定。

### 门禁

按 P1 门槛，κ < 0.60：

- **不通过**；`citation_support` 不能作主质量指标，只能作筛查线索。
- round3 的 92.18% 保留为模型判官结果，但不得升级为“科学支撑率”。
- 不再为 round4 补 39 次判官调用；先修口径、做人工裁决。

### P1b：16 条分歧第三裁决

对 16 条 `judge A` 与子 agent 的分歧做了第三裁决（MainAgent，**非独立真人**，仅用于诊断）：

| 对比 | agreement | κ |
|---|---:|---:|
| judge A vs 第三裁决 | **10/16 = 62.5%** | **0.3143** |
| 子 agent vs 第三裁决 | **2/16 = 12.5%** | **0.0857** |

第三裁决分布：**partial 10 / unclear 5 / unsupported 1 / supported 0**。  
分歧构成：**14 条 claim 是片段/表格/图注拼接，2 条证据错配**；**16/16 都不是干净的 supported claim-evidence 对**。

因此 P1 低 κ 的主要原因不是 judge A 普遍判错，而是 **claim 构造失败 + 子 agent 把“逐字相同”当“语义支持”**。judge A 方向更接近第三裁决，但仍无真人验证，`citation_support` 仍只能 **SCREENING ONLY**。

## 当前状态

- P8 仍 **PARTIAL**。
- P0 已完成；P1 的“独立标注 + 一致性”已完成；P1b 诊断完成，但真人裁决 / 新口径仍未完成。
- P1 的 same-model baseline 尚未跑：需要 `deepseek-flash` key 和一次新的小 API 预算，本轮没有发起。
- `cost_usd` 仍是占位；未做代码语义修正。

## 下一步（建议）

1. 对 16 条分歧做**独立真人**裁决；当前第三裁决只是 MainAgent 诊断，不是 golden label。
2. 先清理 claim：表格/图注/截断句不得进入 support 分母；再重写 judge prompt 的标签定义，加入 10–20 个边界例子。
3. 至少再有一个独立标注者，目标 κ ≥ 0.60；只有过门后，才考虑 round4 citation 重跑。
4. 同步推进 P2：claim_ledger vs research_memo 分离、report-level 指标、hard negative。

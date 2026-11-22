# GOLD_AUDIT_ADDENDUM_V35 — post-freeze entity audit

> **2026-11-22 user review**：用户已人工审验 P3 AI 标注并确认标注正确，随后确认 `effective` 升级。按该审验结论，本文件两条 StarCoder natural 仍按 gold 的 `supported` 计入；本 addendum 仅保留为实体回指的审计记录，不作为缺陷阻塞，不触发 v3.6。gold 仅升级 metadata，标签 items 未改。

- 日期：2026-11-22
- 对象：`labels_ai_consensus_v35.json`（items 不改；metadata 按用户验收升级为 `effective=true`）
- 触发：P4 A_v6 在两条 natural supported 上判 unsupported，人工回看原文后发现 **claim entity 与 evidence 的实体不一致**。

## 1. 两条可疑项

| claim_id | claim | evidence 实际主体 | 问题 |
|---|---|---|---|
| `v35:n:starcoder:01` | “StarCoder achieves F1 scores above 90% on names, emails, and IP addresses, and 73.39% on passwords.” | 该段先写 “We fine-tune **StarEncoder** on the PII training set... We achieve F1 scores...”；指标属于 PII 分类器 StarEncoder，不是 StarCoder 代码模型 | entity swap（自然层把 `StarEncoder` 写成了 `StarCoder`） |
| `v35:n:starcoder:03` | “StarCoder's performance is comparatively low on keys and usernames, with F1 scores of only 56.66% and 59.39%.” | 同段紧接 “**The model's** performance is comparatively low on keys and usernames...”；仍是 StarEncoder PII 基线 | 代词回指被错误替换为 StarCoder |

两条的 A/B 标注均为 `supported`，说明两路标注器都未做实体回指核对；A_v6 判 `unsupported` 在规则上更接近正确。

## 2. 处理决定

- **不修改冻结 gold 字节**：`labels_ai_consensus_v35.json` 保持 44/23/13，sha 不变；这是 `gold_spec.freeze_rule` 的要求。
- 本文件只作为 addendum 记录审计结论，不参与 `gate_eval_v35.json` 的机械 PASS/FAIL。
- 下一轮（若启动 v3.6）应在**预注册前**修复 natural 构造器：PII 段落必须保留 `StarEncoder`，不得把第一人称或 `StarEncoder` 统一替换为 `StarCoder`；修复后重新盲标、重跑判官，不复用本轮 labels。

## 3. 敏感性复算（非正式 gold，仅供诊断）

假设仅把上述两条 gold 从 `supported` 改为 `unsupported`（其余不变）：

| 判官 | 分布 | Supported recall | Partial recall | Unsupported recall | Specificity | BA |
|---|---:|---:|---:|---:|---:|---:|
| A_v6 | 42 supported / 23 partial / 15 unsupported | 42/42 = 1.0000 | 22/23 = 0.9565 | 13/15 = 0.8667 | 38/38 = 1.0000 | 0.9411 |
| A_v2 | 42 / 23 / 15 | 40/42 = 0.9524 | 18/23 = 0.7826 | 6/15 = 0.4000 | 38/38 = 1.0000 | 0.7117 |

结论：A_v6 在敏感性口径下仍满足 0.95 specificity、0.60 partial recall、0.80 unsupported recall、0.85 BA；A_v2 仍因 unsupported recall 与 BA 不达标（配对诊断）。因此本轮机械 PASS **不因这两条 addendum 而翻转**，但这两条不应被记作 A_v6 的判官错误。

## 4. 对结论的约束

- `labels_ai_consensus_v35.json` 已按用户 2026-11-22 的确认升级为 `HUMAN_REVIEWED_AI_GOLD_V6_BOUNDARY` / `effective=true`；本次只改 metadata，标签仍为 44/23/13，items canonical sha `423da177…caff`。
- 这仍是 human-reviewed AI gold，不是独立人工 blind gold；不把 addendum 当作人工金标，也不触发 v3.6。
- 若未来要把这两条改判 unsupported，必须在新的预注册批次中先修正 natural 构造，再重跑；禁止事后回写本批标签。

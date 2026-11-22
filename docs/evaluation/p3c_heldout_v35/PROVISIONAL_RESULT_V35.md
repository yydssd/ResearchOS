# PROVISIONAL_RESULT_V35 — v3.5 判官校准结果（验收版）

- 日期：2026-11-22
- 批次：`docs/evaluation/p3c_heldout_v35/`（文件名保留 provisional 历史，内容已更新为验收状态）
- 结论：**gate PASS accepted**（A_v6 主判；A_v2 配对诊断）
- 验收：用户 2026-11-22 审验 80 条 AI 标注并确认正确，随后明确确认 `effective` 升级；记录见 `USER_REVIEW_V35.json`
- 状态：`HUMAN_REVIEWED_AI_GOLD_V6_BOUNDARY`，`effective=true`、`human_confirmed=true`；本次仅改 metadata，标签仍为 44/23/13，items canonical sha `423da177…caff`
- 重要限制：human-reviewed AI gold，**不是独立人工盲标**；**不可与 v3.3 人工 gold 等价比较**。PASS 只证明判官实现与 v6 规则一致，不证明 v6 边界本身有效。
- P6 补充：独立人工盲标复核方案已落盘，见 §7 与 `HUMAN_BLIND_REVIEW_PLAN_V35.md`；状态 `PLANNED / NOT_EXECUTED`，不改变本报告结论。

## 1. 输入与冻结口径

| 项 | 值 |
|---|---|
| packet | 180 claims = V100 + N80（natural 40 + hardcase 40：P24 + U12 + alias 4） |
| packet sha256 | `b93ae5f4364e85f145e00168fdc93c9d026a16091511a99a42cdad94ebf151d9` |
| gold | `labels_ai_consensus_v35.json`：44 supported / 23 partial / 13 unsupported；minority 36；hardcase supported 4/40 = 0.10；`HUMAN_REVIEWED_AI_GOLD_V6_BOUNDARY`，`effective=true` |
| gold sha256 | `a94c252bae81d3661e439ada3849c2bdb18bc3f73406e0be0b4b28533e58cea5`（metadata-only 升级；items canonical sha `423da177167e22c55480502df95c00f39ea263ed793e8cf078e2e27d4f72caff`） |
| A_v6 prompt | `strict-a-v6`，prompt sha `0a99be2280d534a19ef779b835fe87f631022b9630d4ca94e7637d93c60db46c` |
| A_v2 prompt | `strict-a-v2`，prompt sha `687e7af86dbeeddc417ffad9e1c248ae317848856ea84d4065595be40584b64b` |
| V 层 | 100/100 逐字短路 supported，0 failure |
| gold 覆盖 | 80/80；两路判官均覆盖 180/180；hash / prompt / secret 检查通过 |

P3 最终冻结轮成本：7 请求 / 118,611 tokens（A 59,401 / B 52,135 / C 7,075）。P4 成本：A_v6 7 请求 / 73,309 tokens；A_v2 7 请求 / 68,120 tokens；P4 合计 141,429 tokens。以上只统计最终轮，不含已被覆盖的探索性重跑。

## 2. 主判 A_v6

| 指标 | 结果 |
|---|---|
| 精确一致 | 75/80 = 0.9375 |
| Cohen's κ | 0.8952 |
| Balanced accuracy | 0.9191 |
| Supported specificity | 36/36 = 1.0000 |
| Supported recall | 42/44 = 0.9545 |
| Partial recall | 22/23 = 0.9565 |
| Unsupported recall | 11/13 = 0.8462 |
| Unclear rate | 0/80 = 0.0000 |
| Hardcase 精确一致 | 37/40 = 0.9250 |
| Natural 精确一致 | 38/40 = 0.9500 |

A_v6 未过项：无。门禁全部通过，包括 v3.5 新增的 `min_class_supported≥35`、`min_class_partial≥20`、`min_class_unsupported≥10`。

## 3. 配对判官 A_v2

| 指标 | 结果 |
|---|---|
| 精确一致 | 62/80 = 0.7750 |
| Cohen's κ | 0.6250 |
| Balanced accuracy | 0.6665（未过 0.85） |
| Supported specificity | 36/36 = 1.0000 |
| Supported recall | 40/44 = 0.9091 |
| Partial recall | 18/23 = 0.7826 |
| Unsupported recall | 4/13 = 0.3077（未过 0.80） |
| Unclear rate | 0/80 = 0.0000 |

A_v2 失败项：`unsupported_recall`、`balanced_accuracy`。按路线 1，A_v2 只作配对诊断，不参与门禁判定。

跨判官一致：A_v6 vs A_v2 = 65/80 = 0.8125。

## 4. 漏判样本

A_v6 的 5 条不一致：

- `v35:n:starcoder:01`：gold supported，A_v6 unsupported。
- `v35:n:starcoder:03`：gold supported，A_v6 unsupported。
- `v35:h:starcoder:05`：gold partial，A_v6 unsupported。
- `v35:h:depth-anything:06`：gold unsupported，A_v6 partial。
- `v35:h:wav2vec2:06`：gold unsupported，A_v6 partial。

前两条经原文回看存在实体回指歧义：证据段的指标属于 PII 分类器 **StarEncoder**，claim 写成 **StarCoder**。但用户已于 2026-11-22 审验 P3 AI 标注并确认正确；按该审验结论，两条仍按 gold 的 `supported` 计入，`GOLD_AUDIT_ADDENDUM_V35.md` 仅作为审计记录，不触发返工。A_v6 的这两条 unsupported 仍不作为判官错误统计。

按 addendum 的敏感性口径（仅把这两条从 supported 改为 unsupported，不修改冻结 gold）：

- gold 变为 42/23/15；
- A_v6 supported recall 42/42 = 1.0000，partial 22/23 = 0.9565，unsupported 13/15 = 0.8667，specificity 38/38 = 1.0000，BA 0.9411；
- A_v6 仍满足全部门禁阈值；A_v2 仍在 unsupported recall 与 BA 上失败。

因此本轮机械 PASS 不因 addendum 翻转；这两条不作为 A_v6 判官错误，且按用户审验结论不阻塞 v3.5，不再启动 v3.6 返工。

## 5. 门禁判定

`gate_eval_v35.json`：`overall_status=PASS`，`reasons=[]`，`primary_judge=A_v6`。

| 检查 | 结果 |
|---|---|
| V supported rate | 100/100 |
| Supported specificity | 1.0000 ≥ 0.95 |
| Partial recall | 0.9565 ≥ 0.60 |
| Unsupported recall | 0.8462 ≥ 0.80 |
| Balanced accuracy | 0.9191 ≥ 0.85 |
| Unclear rate | 0.0000 ≤ 0.10 |
| Minority | 36 ≥ 20 |
| Hardcase supported | 4/40 = 0.10 ≤ 0.20 |
| Min class counts | 44/23/13 ≥ 35/20/10 |
| Gold / judge coverage | 80/80；180/180；180/180 |
| Hash / prompt / secret | 全部通过 |

## 6. 结论边界

这是一个 **human-reviewed AI gold accepted gate PASS**，不是 `report_citation_support` 升级为 `MEASURED` 的证据：

1. gold 由两路 AI 标注 + 第三路 AI 裁决产生，用户审验确认，但不是独立人工 blind label。
2. gold 与 A_v6 共用 v6 边界，属 rule-aligned independent labeling；PASS 只说明实现与规则一致。
3. 两条 natural 实体回指歧义已单列 addendum；用户已审验 AI 标注并确认正确，按 `supported` 计入，addendum 仅作 provenance，不触发 v3.6。
4. 用户已于 2026-11-22 审验 P3 AI 标注并确认正确，随后明确确认 `effective=true`；gold 仅改 metadata，标签 44/23/13 与 items 内容未变。记录见 `USER_REVIEW_V35.json`。
5. 本轮已按用户验收提交；本次 effective 升级为 metadata-only，不改标签、不改阈值、不重跑判官。
6. 预注册 `GATE_POLICY_V35` 的产物契约仍是 provisional；本次 `effective=true` 是用户验收后的 post-registration acceptance，已在 `USER_REVIEW_V35.json` 与 `gate_eval_v35.json` 的 `acceptance` 块落档。

## 7. 人工盲标复核方案（P6 补充）

`P3C_PLAN_V35.md` §7-P6 要求“人工盲标复核方案”。本方案已作为独立文件 `HUMAN_BLIND_REVIEW_PLAN_V35.md` 落盘，状态为 **`PLANNED / NOT_EXECUTED`**，不改变本报告的门禁结论或 gold 状态。

已生成的盲化材料：

- `human_blind_sheet_v35.csv`：88 行 = 80 条唯一 N claim + 8 条隐藏重复；`blind_id` 为 `HB-001…HB-088`，不含原始 `claim_id`、层标签、构造类型或 gold；sha `ac4d012c…a926e0`。
- `human_blind_manifest_v35.json`：记录 packet sha `b93ae5…f151d9`、88 行、种子 `20261123`、分层计数与表 sha；不含映射。
- `work/human_blind/build_human_blind_sheet_v35.py`：可从 frozen packet 重建盲表，`--check` 已通过；`--write-mapping` 仅协调人使用，映射不得交给标注者。

方案要求两名独立人工标注者各完成 88/88，隐藏重复自身一致性每人 ≥7/8，两人 observed agreement ≥0.85 且 3 类 κ ≥0.60；否则只能记为 `ADJUDICATED_HUMAN_GOLD`。通过后也只能声明 **`HUMAN_BLIND_N80_V100_DETERMINISTIC`**：N 层 80 条人工盲标，V 层 100 条确定性复核 + 20 条抽检，不能声称 180 条全部人工盲标。

该方案不把 `report_citation_support` 升为 `MEASURED`，也不与 v3.3 人工 gold 做等价比较；若要把人工 gold 用于新门禁，必须另建预注册 policy。

# Citation calibration 50（互盲标注包）

## 这是什么

从 round3 的 921 条 SUPPORTED claim 中分层抽取 50 条，用于检验 `deepseek-flash` 判官标签与独立标注的一致程度。

`packet.json` 故意**不包含原判官标签**。标注者只看 claim、evidence、来源元数据与 claim scope/conditions，按四类定义独立判断。

## 文件

- `packet.json`：50 条待标注项，含 `item_id`、`claim_text`、`evidence_text`、`evidence_meta`、`claim_scope`、`claim_conditions`。
- 原 `judge_A` 标签映射已放在 `reports/p8-closeout-p8-real/calibration_private_gold.json`，**只用于事后统计，不得交给标注者**。
- `packet.json` 内 `label_definitions` 是唯一标签口径。

## 标签定义

- `supported`：证据直接蕴含 claim 原文，包括关键数值/条件。
- `partial`：证据只支持 claim 的一部分、较弱版本，或 claim 追加了未被证据支持的条件。
- `unclear`：证据含糊、不完整，无法有把握判断。
- `unsupported`：证据与 claim 矛盾、无关，或不能支持 claim。

## 标注规则

1. 只读 `packet.json`；不要读 `private_gold.json`、`judge_A_labels.json`、`citation_support_full.*` 或任何既有判官报告。
2. 每条独立判断，不受其他条目影响；不按 claim_id 猜标签。
3. 只使用 packet 内的 evidence；不使用外部知识。
4. 每条输出一个 `label` 和一句 `reason`；`reason` 不得包含原判官标签。
5. 最终输出 50 条，`item_id` 必须与 packet 完全一致，不得缺项或重复。

## 交付

建议输出到 `docs/evaluation/citation-calibration-50/labels_subagent.json`：

```json
{
  "annotator": "independent-subagent",
  "blind_to_judge": true,
  "labels": [
    {"item_id": "cal_001", "label": "supported", "reason": "..."},
    "..."
  ]
}
```

标注完成后只报四类计数，不报总体 support rate，不与任何既有标签比较；比较由主流程完成。

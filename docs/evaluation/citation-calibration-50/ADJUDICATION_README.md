# Citation adjudication 16

## 这是什么

`packet.json` 的 50 条互盲标注中，`judge A` 与独立子 agent 有 16 条分歧。本包只含这 16 条，用于第三裁决：

- 已知 `judge_a_label`
- 已知 `subagent_label`
- 已知 `subagent_reason`
- 不含任何“正确标签”

裁决者必须从 claim 与 evidence 的关系出发，而不是从两个标签投票。目标不是让 κ 变高，而是判断分歧主要来自“partial/unclear 的操作边界”还是“claim/evidence 关系判断错误”。

## 文件

- `adjudication_packet.json`：16 条，含 claim、evidence、元数据、两个既有标签与子 agent 理由。
- `label_definitions` 与 `instructions` 在 packet 内。
- 交付：`adjudication_labels.json`，结构：

```json
{
  "adjudicator": "third-adjudicator",
  "labels": [
    {"item_id": "cal_007", "label": "supported", "reason": "..."}
  ]
}
```

## 规则

1. 只读 `adjudication_packet.json`；不要读 `calibration_private_gold.json`、`judge_A_labels.json`、`citation_support_full.*`。
2. 每条独立裁决，不按两个标签“折中”。
3. 只允许 `supported / partial / unclear / unsupported`。
4. 每条给一句理由；理由要说明是“证据直接蕴含”“部分支持/追加条件未被支持”“信息不足”还是“无关/矛盾”。
5. 必须 16 条，item_id 与 packet 完全一致，无缺项、无重复。

裁决完成后只报四类计数和“与 judge A / 子 agent 各一致多少条”，不做总体 support rate。

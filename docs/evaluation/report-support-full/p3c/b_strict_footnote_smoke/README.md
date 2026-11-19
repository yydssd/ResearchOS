# b-strict-footnote smoke（5 条 + 1 条对照，**未通过**）

- **目的**：只给 B baseline 加脚注/更正检查，验证能否抓到 `004:03`，同时不误杀 supported 反例、不回退 `005:01`。
- **结果**：**未通过**——`004:03` 成功变为 `partial`，三条 supported 反例（`002:02`、`002:04`、`004:08`）零误杀，错证据对照 `001:01` 仍 `unsupported`；但 `005:01` 从 `partial` 回退为 `supported`。
- **诊断**：`005:01` 的回退不是新规则误杀，而是 baseline B 原本就靠单次采样的注意力偶然抓到；只加脚注段后该偶然未复现。`footnote-only` 与“稳定守住 `005:01`”在结构上不可同时满足。
- **处置**：按判据停止，**未跑全量 35 条**，未生成 `judge_B_labels.strict-footnote.json`；B baseline（34/1、κB=0.6535）保持不变，未推广该档位。
- **成本**：2 次调用、3,526 tokens（prompt 2,687 + completion 839）、0 重试/0 错误。
- **文件**：`labels.json`、`raw.jsonl`、`contrast.json`、`contrast_raw.jsonl`；raw 已扫描 `sk-` / `Bearer` / `Authorization` / `api_key`，命中 0。
- **prompt 哈希前缀**：`afa9e49df016…`；`b-strict-footnote` 2,260 字符。

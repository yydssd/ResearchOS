# strict-a-v2 smoke（7 条 + 1 条对照）

- **目的**：验证 V2 是否只修 `003:05`、`003:07` 两条误杀，同时保住 `005:01`、`004:03` 两条 partial。
- **结果**：**8/8 全过**；`003:05`、`003:07` 翻回 `supported`（reason 为 `qualifier=background(...)`）；`005:01`、`004:03` 仍 `partial`；`001:01` 对照仍 `unsupported`。
- **文件**：`labels.json`、`raw.jsonl`、`contrast.json`、`contrast_raw.jsonl`；raw 已扫描 `sk-` / `Bearer` / `Authorization` / `api_key`，命中 0。

# strict-a smoke（9 条 + 1 条对照）

- **目的**：在 35 条全量前，用 2 条 partial + 7 条 supported + 1 条错证据对照验证 `strict-a` prompt 是否真的能区分。
- **结果**：**9/9 与真人一致**；`005:01`、`004:03` 均判 `partial`；7 条 supported **0 误杀**；`001:01` 配 SASFormer 错证据判 `unsupported`。
- **文件**：`labels.json`、`raw.jsonl`、`contrast.json`、`contrast_raw.jsonl`。
- **审计**：raw 已扫描 `sk-` / `Bearer` / `Authorization` / `api_key`，命中 0；模型 `deepseek-flash`、`temperature=0`。

| claim | gold | strict-a | 结果 |
|---|---|---|---:|
| `report:aioir_005:01` | partial | partial | ✓ |
| `report:aioir_004:03` | partial | partial | ✓ |
| `report:aioir_001:02` | supported | supported | ✓ |
| `report:aioir_001:03` | supported | supported | ✓ |
| `report:aioir_002:02` | supported | supported | ✓ |
| `report:aioir_002:03` | supported | supported | ✓ |
| `report:aioir_003:01` | supported | supported | ✓ |
| `report:aioir_003:04` | supported | supported | ✓ |
| `report:aioir_004:02` | supported | supported | ✓ |
| `report:aioir_001:01`（对照） | — | unsupported | ✓ |

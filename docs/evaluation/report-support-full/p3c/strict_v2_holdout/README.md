# strict-a-v2-holdout（2 条，去掉 partial few-shot）

- **目的**：V2 的无泄漏 label check——去掉 `005:01`、`004:03` 两条 partial few-shot 后，两条是否仍判 `partial`。
- **结果**：`005:01=partial`、`004:03=partial`，**2/2 通过**。
- **口径**：n=2，**不计算 κ**，不并入全量指标。
- **文件**：`labels.json`、`raw.jsonl`；raw 已扫描 `sk-` / `Bearer` / `Authorization` / `api_key`，命中 0。
- **prompt 哈希前缀**：`f8a0cef84620…`（完整值见 raw 的 `prompt_sha256`）。

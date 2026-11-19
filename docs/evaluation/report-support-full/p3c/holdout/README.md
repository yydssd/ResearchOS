# strict-a-holdout（2 条，去掉 partial few-shot）

- **目的**：验证 `005:01`、`004:03` 的正确判定是否依赖 prompt 里的两条 partial few-shot。
- **设置**：`strict-a-holdout` = `strict-a` 去掉 Example 1（`005:01`）和 Example 2（`004:03`），3,979 字符；保留 unsupported 对照 Example 3。
- **结果**：`005:01=partial`、`004:03=partial`，**2/2 label check 通过**。
- **口径**：n=2，**不计算 κ**，也不并入全量指标；只作无泄漏 label check。
- **文件**：`labels.json`、`raw.jsonl`；raw 已扫描 `sk-` / `Bearer` / `Authorization` / `api_key`，命中 0。
- **prompt 哈希前缀**：`cb2682f8453a…`（完整值见 raw 的 `prompt_sha256`）。

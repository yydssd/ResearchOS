# P8 · deepseek-flash 20 题实跑

日期：2026-12-04
产物：`reports/bench-p8-flash/{bench.db,scorecard.json,scorecard.md,memos/}`（gitignored）
代码：`4632d8b`（L3 覆盖率 + billing/auth 熔断）

## 配置

- provider `openai` 兼容端点 `https://api.deepseek.com/v1`，模型 **`deepseek-flash`**（Baseline 录制用的是 `deepseek-v4-pro`，两者不可比）。
- `RESEARCHOS_MAX_LLM_CALLS=40`，local 模式，20 道 `aioir_001..020`。
- 默认 `bench` 不带 `--tasks` 时跑 20 题，不是五题面板；下表把前五题单独列出，便于和 `reports/bench-p8-tablefix/` 对照。

## 结果

| 口径 | 题数 | L3 覆盖率 | citation_completeness | LLM 调用 | 输入/输出 token | 墙钟 |
|---|---|---|---|---|---|---|
| 前五题（与旧面板同题） | 5 | 10/15 = 0.667 | 15/15 = 1.000 | 15 | 33,529 / 109,336 | 415 s |
| 全部 | 20 | 23/30 = 0.767 | 34/60 = 0.567 | 30 | 70,984 / 232,839 | 903 s |

- 20 题全部 `MEASURED`，没有 402、没有 timeout、没有 run 失败。
- 每题 `llm_calls` 等于该题论文数（前五题 3，其余 1），说明每次调用都真正发到了模型。
- `method_description_coverage` 的 7 个缺口全部来自**校验拒绝**（`METHOD_DESCRIPTION_REJECTED`，7 次），不是供应商错误：伴随 12 次 `METHOD_POINT_UNLOCATABLE` 和 1 次 `METHOD_STATEMENT_UNSUPPORTED`。即 flash 给出的点里有引文定位不上或陈述不被引文支持的情况，被四道防线拦下；这正是该拦的。
- 前五题 `citation_completeness` 仍是 15/15，与离线面板一致（离线是 0 模型调用）。006–020 合计 19/45：`aioir_012/013/016/018/020` 为 0/3，`006/011/017` 为 2/3，其余 1/3 或 3/3。低分题的事实分母由任务定义给出，说明这些题的必需事实没有被报告里的 SUPPORTED claim 覆盖，不能归因于 L3。

## 不能说的话

- `citation_support` 在 20 题上仍全部是 `NOT_MEASURED`：L3 描述通过的是“引文可定位 + 陈述不与引文冲突”的结构检查，不等于人工判定“引文支持结论”。DoD 的三方 `citation_support` 仍未成立。
- Baseline A/B 未在同一轮执行；模型也不同（flash vs pro），任何“优于 Baseline”的说法都没有分母。
- `cost_usd` 仍 `NOT_APPLICABLE`（未配置单价），只有 token 数，不能折算美元。

## 怎么复现

```powershell
$env:RESEARCHOS_LLM_PROVIDER='openai'
$env:RESEARCHOS_LLM_BASE_URL='https://api.deepseek.com/v1'
$env:RESEARCHOS_LLM_MODEL='deepseek-flash'
$env:RESEARCHOS_LLM_API_KEY=((Get-Content 'D:\whale.txt' -TotalCount 1).Trim())
$env:RESEARCHOS_MAX_LLM_CALLS='40'
python -m research_os.cli bench --out reports\bench-p8-flash
```

只跑前五题：加 `--tasks aioir_001,aioir_002,aioir_003,aioir_004,aioir_005`。

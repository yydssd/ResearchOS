# deepseek-flash 跑通 P8：20 题的真实模型数字

日期：2026-12-04
起点：`4632d8b`（L3 覆盖率 + billing/auth 熔断）
结论：flash 可用，20 题全 `MEASURED`，L3 覆盖率 23/30；`citation_support` 仍 `NOT_MEASURED`，三方 DoD 未成立。

## 做了什么

`D:\whale.txt` 第 1 行的 key 对 `deepseek-flash` 可用（`deepseek-v4-pro` 仍 402）。用默认 `bench`（20 题，local 模式，`MAX_LLM_CALLS=40`）跑了一遍，产物在 `reports/bench-p8-flash/`。

## 数字

| 口径 | L3 覆盖 | completeness | calls | tokens in/out | 墙钟 |
|---|---|---|---|---|---|
| 前五题 | 10/15 | 15/15 | 15 | 33,529 / 109,336 | 415 s |
| 20 题 | 23/30 | 34/60 | 30 | 70,984 / 232,839 | 903 s |

- 无 402、无 timeout、无失败 run；`llm_calls` 与论文数一一对应。
- 7 个 L3 缺口全是校验拒绝（12 次 `METHOD_POINT_UNLOCATABLE`、1 次 `METHOD_STATEMENT_UNSUPPORTED`），不是供应商失败；说明 flash 的点有真实的引文定位/支持问题，被防线拦下。
- 006–020 的 completeness 只有 19/45，其中 5 题 0/3：这些题的必需事实没被报告 claim 覆盖，与 L3 无关，是下一层要查的（claim builder / 事实匹配），不能拿 L3 覆盖率掩盖。

## 边界

- `citation_support` 20/20 仍 `NOT_MEASURED`；结构校验不等于语义支持，人工金标仍未做。
- Baseline A/B 未同轮执行，且 Baseline 录制是 `deepseek-v4-pro`，与 flash 不可比。
- `cost_usd` 未配置单价，只有 token。

## 复核

- `reports/bench-p8-flash/scorecard.md` 的 `method_description_coverage` 行与每题 `run_id`。
- 明细：`bench.db` 的 `events`（`METHOD_POINT_UNLOCATABLE` / `METHOD_DESCRIPTION_REJECTED`）。
- 复现命令与完整解读见 `docs/evaluation/2026-12-04-p8-flash-twenty.md`。

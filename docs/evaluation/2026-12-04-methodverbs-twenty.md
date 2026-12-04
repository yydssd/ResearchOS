# P8 20 题：方法句进 claim 后的整体变化

日期：2026-12-04
产物：`reports/bench-p8-methodverbs20/`（gitignored）
对照：`reports/bench-p8-flash/`（同日、同模型、同 20 题、`MAX_LLM_CALLS=40`）

## 配置

同一个 `deepseek-flash` 端点、同一批 `aioir_001..020`、local 模式。差别只有代码：`_CLAIM_MARKERS` 增加方法词干（introduc/propos/design/decoupl/leverag/learn 等），以及 `aioir_020` cf2 的任务短语改为原文的 `realistic noisy image pairs`。

## 结果

| 指标 | 改前 | 改后 |
|---|---|---|
| `citation_completeness` | 34/60 = 0.567 | **48/60 = 0.800** |
| `method_description_coverage` | 23/30 = 0.767 | 20/30 = 0.667 |
| LLM 调用 | 30 | 30 |
| 输入/输出 token | 70,984 / 232,839 | 68,276 / 207,544 |
| 墙钟 | 903 s | 952 s |
| memo 合计 | 2.39 MB | 3.95 MB |
| 报告 claim 数 | 12/题 | 12/题（无变化） |

逐题（只有变化的列出）：

| task | before → after |
|---|---|
| 010 | 1/3 → 2/3 |
| 012 | 0/3 → 2/3 |
| 013 | 0/3 → 3/3 |
| 014 | 1/3 → 2/3 |
| 015 | 1/3 → 2/3 |
| 016 | 0/3 → 2/3 |
| 018 | 0/3 → 2/3 |
| 019 | 1/3 → 2/3 |
| 020 | 0/3 → 1/3 |

其余 11 题不变，没有一题下降。

## 两个必须写明的边界

1. **L3 覆盖率下降不是这次改动造成的。** claim 过滤词与 L3 抽取互不相干；同一模型两次跑，20/30 与 23/30 的差异来自模型输出的随机性与校验拒绝（本次仍有 402 之外的 `METHOD_DESCRIPTION_REJECTED`）。这说明 L3 覆盖率本身不是稳定量，报数字时必须带 run id，不能把 76.7% 当成系统常数。
2. **completeness 仍是“短语覆盖”，不是语义支持。** 一条 fact 的短语出现在一条 SUPPORTED claim 里，不等于 claim 真的支持 fact；`citation_support` 20/20 依旧 `NOT_MEASURED`，三方 DoD 仍未成立。

## 代价

memo 从 2.39 MB 涨到 3.95 MB（+65%），最大单篇 569 KB（`aioir_003`），平均 198 KB。报告选 claim 数量恒为 12，说明扩词没有稀释选稿，但 **memo 把全部账本 claim 都展开渲染**，体积随 claim 数线性增长。下一步该改渲染（只展开 12 条报告 claim 与必要反证），而不是退回过滤词。

## 复核

- `reports/bench-p8-methodverbs20/scorecard.md`：每题 `citation_completeness` 与 `method_description_coverage` 行。
- 逐条任务：`benchmarks/tasks/aioir_0*.json` 的 `critical_facts`。
- 复现：同一 env，`python -m research_os.cli bench --out reports\bench-p8-methodverbs20`。

# 0/3 的五题：claim 覆盖归因与两处修复

日期：2026-12-04
起点：`42fee5f`（连字符与词干修复）
结论：方法动词已实施，五题 coverage 0/15 → 10/15；memo 变 1.8–2.4 倍，报告选 claim 仍 12 条。剩余 5 条见下。

## 改了什么

1. `benchmark/metrics.py` 新增 `phrase_in_text()`，`citation_completeness` 改用它：同一短语按“保留连字符”和“去掉连字符”两种读法各匹配一次。PDF 把 `irrelevant` 断成 `irrel- evant`、把 `feature` 断成 `fea- ture`，旧逻辑只把 `- ` 收紧成 `-`，永远合不上；真复合词 `multi-stage` 两种读法都命中，不受影响。
2. `research/claim_builder.py` 的 `_CLAIM_MARKERS` 改为词干（`improv|achiev|demonstrat|increas|enabl|...`）。旧写法 `demonstrate|improve` 匹配不到 `demonstrating|improving`，结果句直接进不了账本——012 cf3 的 “demonstrating the ability to bypass …” 就是这样丢的。

## 实测（重放既有 evidence，不写库）

| 口径 | 五题 fact 覆盖 |
|---|---|
| 修复前 | 0/15 |
| + 连字符 | 3/15（016 2/3、018 1/3） |
| + 词干 | 4/15（另加 012 1/3） |
| + 方法动词（未实施） | 10/15 |

claim 数在词干修复后从 42/71/58/35/41 变为 52/75/57/40/40，量级不变。

## 五题复跑（`reports/bench-p8-methodverbs/`，deepseek-flash）

方法动词已进过滤词；020cf2 的任务短语从 `synthesizes realistic` 改成原文的 `realistic noisy image pairs`。

| task | coverage | ledger | report | memo 字符 |
|---|---|---|---|---|
| 012 | 0/3 → 2/3 | 42 → 84 | 12 → 12 | 43,660 → 78,660 |
| 013 | 0/3 → 3/3 | 71 → 128 | 12 → 12 | 76,419 → 127,524 |
| 016 | 0/3 → 2/3 | 58 → 103 | 12 → 12 | 66,786 → 103,120 |
| 018 | 0/3 → 2/3 | 35 → 116 | 12 → 12 | 40,508 → 98,979 |
| 020 | 0/3 → 1/3 | 41 → 81 | 12 → 12 | 46,459 → 78,692 |

合计 0/15 → 10/15；报告选 claim 恒为 12，memo 1.8–2.4 倍。剩 5 条：3 条跨句结构限制、020cf3 数值过滤、020cf2 因为承载句是 `allows` 仍不覆盖。

## 仍未做

- **跨句 3 条**（012cf2、016cf1、018cf1）：claim 是单句逐字派生的，一条 claim 天然装不下两个句子的短语。要么让指标接受“同段 claim 组”，要么承认不可覆盖。
- **020cf2**：任务短语已改成 `realistic noisy image pairs`，但承载句以 `allows` 开头，`allow` 不在过滤词里；再加就是按题调参。
- **020cf3**：`2.6M/11.8M` 的参数句没有过滤词命中（无数值单位、无结果动词），要覆盖需要把参数量纳入数值过滤，误报风险待评估。

## 复核

- 逐条证据与原文引用：`docs/evaluation/2026-12-04-five-zero-claim-coverage.md`
- 重放脚本未入库（临时文件），口径：读 `reports/bench-p8-flash/bench.db` 的 evidence/chunks，用真实 `HeuristicClaimBuilder` 重建 claim，再按 `_claim_is_supported` + `phrase_in_text` 统计。
- 全量测试：23 条 FAILED，与修复前同一批（全部是 gitignored `reports/` 产物缺失）。

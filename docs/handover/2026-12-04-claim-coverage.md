# 0/3 的五题：claim 覆盖归因与两处修复

日期：2026-12-04
起点：`e5e62af`（flash 20 题记录）
结论：五题的 15 条 fact 全部卡在“没有一条 claim 同时含全部短语”。两个是实现 bug（-ing 词形、PDF 连字符），其余是策略/结构问题。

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

## 未实施、需要拍板

- **方法动词进过滤词**（introduce/propose/design/decouple/leverage/learn）：能把 013 从 0/3 拉到 3/3、018 到 2/3、020 到 1/3，总计 10/15；代价是 claim 数翻倍（018 从 35 到 116），账本和 memo 变长。这会改变“什么算一条 claim”，不是纯 bug fix，所以没有擅自改。
- **跨句 3 条**（012cf2、016cf1、018cf1）：claim 是单句逐字派生的，一条 claim 天然装不下两个句子的短语。要么让指标接受“同段 claim 组”，要么承认不可覆盖。
- **020cf2**：任务短语 `synthesizes realistic` 在原文从未出现（原文是 `synthesize realistic`），属于任务定义错误，建议改任务或放进 `loose_match`。
- **020cf3**：`2.6M/11.8M` 的参数句没有任何过滤词命中（无数值单位、无结果动词），要覆盖需要把参数量纳入数值过滤，误报风险待评估。

## 复核

- 逐条证据与原文引用：`docs/evaluation/2026-12-04-five-zero-claim-coverage.md`
- 重放脚本未入库（临时文件），口径：读 `reports/bench-p8-flash/bench.db` 的 evidence/chunks，用真实 `HeuristicClaimBuilder` 重建 claim，再按 `_claim_is_supported` + `phrase_in_text` 统计。
- 全量测试：23 条 FAILED，与修复前同一批（全部是 gitignored `reports/` 产物缺失）。

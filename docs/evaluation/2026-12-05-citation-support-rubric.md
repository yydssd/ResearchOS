# Citation-support 判定规则（P8 复核用，草案）

日期：2026-12-05。适用于 `report_citation_support` 的人工复核与 AI 判官校准。
本规则沿用 `docs/evaluation/p3c_heldout_v35/HUMAN_BLIND_REVIEW_PLAN_V35.md`
§4 的三分类，不新增第四类；`unclear` 只用于证据残缺，必须写原因，最终仍要
给三选一。

## 1. 先判实体，再判内容

按顺序检查，任一步失败就按对应标签处理：

1. **实体/方法归属**：claim 的主语、方法名、数据集、被比较对象是否与 evidence
   或同篇上下文一致。把 A 论文的方法写成 B、把机制说成本文方法、把图注说成
   实验结果 → `unsupported`，不能因主题相近放行。
2. **核心断言**：evidence 是否直接说出 claim 的核心结论。只有关键词重合、
   主题相关、或需要外部知识补全 → `unsupported`。
3. **数值/单位/差值**：逐项对照数字、单位、比较对象和方向。任一关键数字
   不符 → `unsupported`；只有一处口径或范围不对 → `partial`。
4. **范围与强度**：claim 是否放大/缩小范围、抬高结论强度、省略关键限定或
   代价。省略了 evidence 明确写出的条件且 claim 没有限定 → `partial`。
5. **脚注/更正**：evidence 的脚注、表格注或更正声明使被引数字失效 →
   `partial`，不是 `supported`。
6. **上下文使用**：`context` 只用于消歧（如代词指代、同一段的主语），不能
   用来补出 evidence 没有说的事实。补出来的事实不算支持。

## 2. 三分类

| 标签 | 判定 |
|---|---|
| `supported` | evidence 完全支持 claim 的实体、数值、范围与结论强度；没有夸大，没有漏掉关键限定 |
| `partial` | 主干对，但有一处实质降级：范围放大/缩小、强度抬高、限定或代价省略、数值口径只对一半、脚注使数字失效 |
| `unsupported` | 核心断言不被支持：实体/方法被换、关键数值不符、把图注或机制说成结果、claim 主语不是这篇论文的方法 |

## 3. 本批 30 条的典型分歧

这些例子只用于说明规则，不作为标签来源；本批已失败，不能回训或当校准集。

- **实体归属**：claim 写 WeatherPrompt，evidence 上下文在讲另一篇论文的
  ADSM 机制 → `unsupported`，即使句子本身相似。
- **脚注失效**：claim 引用 DeepUPE5 的 0.69 dB，但同页脚注说 [100] 的数值
  不正确 → `partial`，不能判 `supported`。
- **精确数值**：claim 的 84% 参数、80% FLOPs 与 evidence 逐字一致 →
  `supported`；不能因为“相对 baseline 未展开”就判 `unsupported`。
- **代词指代**：claim 以 “this” 开头，但同段前句明确指向某个设定，且
  evidence 给出该设定的代价 → `supported`；指代不清才降为 `partial`。
- **泛化陈述**：claim 说“某类方法提升适应性”，evidence 只给单个模型实例 →
  `partial`，不能升为 `supported`。

## 4. 复核与门禁

- 分母：30–50 条，按系统/任务分层；必须包含 `partial` 与 `unsupported`
  负例，不能全是 `supported`。
- 两名独立审阅者，互不看对方标签；先做 5 条不在 packet 内的规则校准。
- 主一致性：3 类 Cohen's κ；同时报 observed agreement 与 PABAK。
- 门禁：κ ≥ 0.60，且人工标签不能全为同一类；分歧 100% 由第三名裁决。
- 未过门禁：保留 `NOT_MEASURED`，记录 `FAILED_GATE`，不得用该批标签
  校准主指标，也不得把 AI 筛查值写成正确率。

## 5. 当前状态

- 2026-12-05 的 30 条复核：27 supported / 2 partial / 1 unsupported，
  exact 70.0%，κ -0.1157，PABAK 0.4，`HUMAN_REVIEW_30_FAILED_GATE`。
- 该批为 boundary-enriched，不能估计总体比例；两条旧人工锚点与本批冲突，
  panel 已撤回锚点，`citation_support` 仍为 `NOT_MEASURED`。
- 下一步不是在这 30 条上改 prompt 刷一致率，而是按本规则做一轮新的独立
  复核；规则若需修改，只能作为下一轮新方案，不能回写本轮。

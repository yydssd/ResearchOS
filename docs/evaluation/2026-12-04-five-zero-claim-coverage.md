# 五道 0/3 的 claim 覆盖：逐条归因

日期：2026-12-04
对象：`aioir_012/013/016/018/020`（`reports/bench-p8-flash/`，`deepseek-flash`，20 题跑）
指标：`citation_completeness` 要求“一条 SUPPORTED claim 同时包含该 fact 的全部 `must_match` 短语，且证据来自指定 source”。这 15 条 fact 全部止步于第一步：没有一条 claim 同时包含全部短语。

## 逐条结论

| task | fact | 短语在文中？ | 卡在哪 | 依据 |
|---|---|---|---|---|
| 012 | cf1 | 是，同一句 | claim 候选过滤 | “we **introduce** complexity experts … with varying computational complexity and receptive fields.”，`introduce` 不在 `_CLAIM_MARKERS` |
| 012 | cf2 | 是，但分属相邻两句 | 跨句 | “as **degradation complexity** is unknown in advance.” / “we execute tasks with a simple **bias toward lower complexity**.” |
| 012 | cf3 | 是（`irrel- evant`） | 词形 + 连字符 | “demonstrating the ability to bypass irrel- evant experts … maintaining **superior performance**.”，`demonstrate` 匹配不到 `demonstrating` |
| 013 | cf1 | 是，同一句 | claim 候选过滤 | “DiffBIR **decouples** … two stages: 1) **degradation removal** … 2) **information regeneration**” |
| 013 | cf2 | 是，同一句 | claim 候选过滤 | “we **propose** IRControlNet that leverages … **latent diffusion** models” |
| 013 | cf3 | 是，同一句 | claim 候选过滤 | “we **design** a **region-adaptive restoration guidance** … through a **tunable guidance scale**” |
| 016 | cf1 | 是，分属两句 | 跨句 | “such a **multi-stage architecture** …” / “… combines them with a **high-resolution branch**” |
| 016 | cf2 | 是（`fea- ture`） | 连字符 | claim 文本 “supervised attention module and cross-stage fea- ture fusion mechanism” |
| 016 | cf3 | 是（`denois- ing`） | 连字符 | claim 文本 “… deraining, deblurring, and denois- ing” |
| 018 | cf1 | 是，分属两句 | 跨句 | “formulating the model design via a **proximal gradient descent** (PGD) algorithm” / “… unfold … into a **trainable** network” |
| 018 | cf2 | 是（`es- timation`） | 连字符 | claim 文本 “gradient es- timation strategy … gradient descent step” |
| 018 | cf3 | 是，同一句 | claim 候选过滤 | “we **design** **inter-stage information pathways** across **proximal mapping**” |
| 020 | cf1 | 是，同一句 | claim 候选过滤 | “**Learning** a **device-agnostic** transformation … between **sRGB and RAW** image spaces” |
| 020 | cf2 | 否 | 任务短语与原文不一致 | 原文全篇是 “synthesize realistic”，任务写 “**synthesizes** realistic”，三单形式从未出现 |
| 020 | cf3 | 是，同一句 | 数值不在过滤词表 | “has much fewer parameters (**2.6M**) than the previous best model (**11.8M**)” |

分桶：claim 候选过滤 7 条（012cf1、013cf1/2/3、018cf3、020cf1、020cf3），跨句 3 条（012cf2、016cf1、018cf1），PDF 连字符 4 条（012cf3、016cf2/3、018cf2），任务短语不一致 1 条（020cf2）。cf3 的 012 同时受词形与连字符影响。

## 两个已确认的 bug

1. **词形过滤漏掉 -ing**：`_CLAIM_MARKERS` 写的是 `demonstrate|improve`，`demonstrating`、`improving` 都不匹配。改成词干 `demonstrat|improv|achiev|increas|enabl` 后，012 cf3 能进 claim。
2. **连字符只收紧不合并**：`normalize_match_text` 的 `-\s+ → -` 把 `irrel- evant` 变成 `irrel-evant`，永远合不上 `irrelevant`。新增 `phrase_in_text`：保留连字符与去掉连字符两种读法任一命中即算匹配，`multi-stage` 这类真复合词与 `irrel- evant` 这类断词都不误伤。

## 修完能到多少

用真实 builder 在既有 evidence 上重放（不写库）：

| 口径 | 五题 fact 覆盖 | claim 数（012/013/016/018/020） |
|---|---|---|
| 现状 | 0/15 | 42/71/58/35/41 |
| + 连字符容错 | 3/15 | 不变 |
| + 词干过滤 | 4/15 | 52/75/57/40/40 |
| + 方法动词（introduce/propose/design/decouple/leverage/learn） | **10/15** | 84/128/101/116/80 |

## 实施后实测（`reports/bench-p8-methodverbs/`，deepseek-flash，同五题）

| task | coverage | ledger claim | report claim | memo 字符 |
|---|---|---|---|---|
| 012 | 0/3 → **2/3** | 42 → 84 | 12 → 12 | 43,660 → 78,660 |
| 013 | 0/3 → **3/3** | 71 → 128 | 12 → 12 | 76,419 → 127,524 |
| 016 | 0/3 → **2/3** | 58 → 103 | 12 → 12 | 66,786 → 103,120 |
| 018 | 0/3 → **2/3** | 35 → 116 | 12 → 12 | 40,508 → 98,979 |
| 020 | 0/3 → **1/3** | 41 → 81 | 12 → 12 | 46,459 → 78,692 |

合计 0/15 → **10/15**。报告选 claim 数量保持 12，引用条数随账本增长；memo 变成 1.8–2.4 倍，是这次扩词的真实代价。

剩 5 条：3 条跨句（012cf2、016cf1、018cf1）、1 条数值未进过滤词（020cf3），以及 020cf2——任务短语已从 `synthesizes realistic` 改为原文的 `realistic noisy image pairs`，但承载句是 “This property **allows** us to synthesize…” ，`allow` 不在过滤词里，所以仍未覆盖。

## 结论与边界

**方法动词已实施。** 报告现在能陈述“论文提出了什么”，五题 coverage 从 0/15 到 10/15。代价是 claim 数大约翻倍（018 从 35 到 116，3.3 倍）、memo 变长；报告选 claim 仍是 12 条，没有被稀释。下一步若要压体积，应改 memo 的渲染（只展开报告 claim），而不是退回过滤词。

跨句那 3 条是结构性限制：claim 是从单句证据逐字派生的，一条 claim 不可能同时含两个句子的短语。要么允许“同一 source、同一段落的 claim 组”覆盖，要么承认这 3 条不可覆盖。改指标定义比改任务短语风险大，建议先不动。

020cf2 的任务短语已改成原文的 `realistic noisy image pairs`，但承载句以 `allows` 开头，仍进不了 claim。020cf3 的 `2.6M/11.8M` 同样缺过滤词。这两条要么给过滤词再加 `allow` 与参数量模式，要么承认覆盖不到；继续加会越来越像按题调参，建议停在这里。

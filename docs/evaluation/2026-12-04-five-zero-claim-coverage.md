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

剩 5 条：3 条跨句（012cf2、016cf1、018cf1）、1 条数值未进过滤词（020cf3）、1 条任务短语写错（020cf2）。

## 需要拍板的事

**方法动词要不要进 `_CLAIM_MARKERS`。** 好处：报告终于能陈述“论文提出了什么”，五题 coverage 从 4/15 到 10/15。代价：claim 数大约翻倍（018 从 35 到 116，3.3 倍），ledger 与 memo 变长，报告选 claim 的候选池变大；这些句子大多是方法描述、没有数值，不会挤掉 major 数值 claim，但会改变账本统计。

跨句那 3 条是结构性限制：claim 是从单句证据逐字派生的，一条 claim 不可能同时含两个句子的短语。要么允许“同一 source、同一段落的 claim 组”覆盖，要么承认这 3 条不可覆盖。改指标定义比改任务短语风险大，建议先不动。

020cf2 建议改任务短语为原文的 `synthesize realistic`（或 `loose_match` 里放 `synthesize`），否则这条 fact 永远不可能被满足，属于任务 bug，不是系统 bug。

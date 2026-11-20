# P3c v3.3 候选判官 strict-a-v5 — Post-hoc 回归报告

> **状态：`POST_HOC CANDIDATE / NOT_A_GATE`。** 本批 60 条 N claim 既是规则来源又是评测集，结果只能作为 v3.3 候选参考，**不得宣布 PASS，不得作为门禁证据**；须在全新 packet 上独立复验。

## 1. 运行概览

- Profile：`strict-a-v5`；模型：`deepseek-flash`；温度 0；分组大小 12，共 5 次请求（raw jsonl 5 行）。
- Prompt SHA256：`434aee46f8f602b02c894cc543cc80bd89b9efae701391eaaedcb46720773591`（与 raw 记录一致：True）；prompt 字符数：14864。
- Packet SHA256：`7c3270c6fa88567c0581800a38c60f362a37141572ad2f8920fec2ef20d1e48b`；N claim：60；proposed gold 分布：{'supported': 26, 'partial': 18, 'unsupported': 16}。
- 成本：prompt 33423 tokens，completion 14621 tokens，合计 48044 tokens；重试 1 次，无错误。

## 2. Prompt 改了什么（相对 strict-a-v4）

v5 在 v4 之后**纯追加**一段 amendment（见 `prompt_v5.diff`，无删除行），三组通用证据-only 规则：

1. **双向范围守恒**：claim 对任务/数据集/设置/人群/比较对象的量化范围不得大于证据（含 excerpt）覆盖范围；证据仅覆盖局部而 claim 全称化（显式 all/every/any/always 或隐式 “across all benchmarks”/“for all tasks”）→ partial。反向：证据自身同范围量化、或双方限定逐项一致时，范围守恒成立，不得因出现 all/every 一词就降级；all-in-one、all possible 等词汇用法不算全称量词。
2. **身份锚规则（单一、无矛盾）**：证据中 our model / our approach / our method / the proposed method 指 source_title 所标识的本论文方法；标题只允许用于解析该指代指向哪个方法名，不得用它补数值、结果、数据集或任何 evidence 缺失的事实。解析出自身方法名后，claim 主语等于该名 → 实体匹配；claim 主语是另一个方法（包括仅出现在 claim 里、证据未打印的方法名）→ 实体不符 → unsupported。不得因“标题不是正文”跳过这一步比较，也不得因方法名只在标题出现就把实体记成 unverified。
3. **保留 v4 两条**：中心数值/阈值/设置在证据与 excerpt 均缺失 → unsupported；纯图注/表注断言优劣结果 → unsupported；不得用论文常识、标题或外部知识补全缺失的实体/数值/范围/结果。

## 3. 目标专项检查

### 3.1 三条 scope_widen 目标（supported → partial）

| claim_id | 类型 | proposed gold | A_v2 | A_v4 | A_v5 | 预期 | 结果 |
|---|---|---:|---:|---:|---:|---|---|
| `w3b:n:aioir_012:01` | scope_widen | partial | supported | partial | partial | partial | ✅ 命中 |
| `w3b:n:aioir_012:03` | scope_widen | partial | supported | partial | partial | partial | ✅ 命中 |
| `w3b:n:aioir_017:01` | scope_widen | partial | supported | partial | partial | partial | ✅ 命中 |

### 3.2 017:04 专项（evidence-only 应为 unsupported；gold 候选 #16）

- `w3b:n:aioir_017:04`（entity_swap）：proposed gold=supported，A_v2=unsupported，A_v4=unsupported，A_v5=unsupported。✅ A_v5 按 evidence-only 判 unsupported。
- 该条推翻了 v3.2 探针“017:04 实体正确、仅指代未展开”的假设：title=HINet；NAFNet 全 packet 仅此 claim 出现；evidence 主语为指代。claim 把自身方法结果归给第三方方法，证据不蕴含，proposed gold 的 supported 属未审计错误，列为第 16 条 gold 候选；**不是 over-fire**。
- 判官理由：entity=mismatch(NAFNet vs our HINet); quantity=match(0.28 dB,2.9x); qualifier=match; comparison=match -> unsupported

## 4. 指标对比（proposed gold，复用 score_v32.compare()）

| Judge | 一致率 | κ | Balanced acc | Supported specificity | Supported recall | Partial recall | Unsupported recall |
|---|---:|---:|---:|---:|---:|---:|---:|
| A_v2 | 52/60 (0.8667) | 0.7936 | 0.8506 | 31/34 | 25/26 | 14/18 | 13/16 |
| A_v4 | 52/60 (0.8667) | 0.7957 | 0.8529 | 33/34 | 25/26 | 13/18 | 14/16 |
| A_v5 | 55/60 (0.9167) | 0.8726 | 0.9085 | 34/34 | 25/26 | 16/18 | 14/16 |

### 4.1 Hardcase（31 条）与 Natural（29 条）单列

| Judge | Hardcase 一致 | Hardcase supported 命中 | Natural 一致 | Natural supported 命中 |
|---|---:|---:|---:|---:|
| A_v2 | 24/31 | 0/1 | 28/29 | 25/25 |
| A_v4 | 24/31 | 0/1 | 28/29 | 25/25 |
| A_v5 | 26/31 | 0/1 | 29/29 | 25/25 |

- Hardcase 中 proposed gold 为 supported 的仅 1 条（`w3b:n:aioir_017:04`）；A_v5 按 evidence-only 判 unsupported（见 5.2 gold 候选 #16）。

### 4.2 敏感性分析（仅 sensitivity：假设 017:04 修正为 unsupported）

> 口径：把 `017:04` 按 evidence-only 从 supported 修正为 unsupported，corrected gold 为 25 supported / 18 partial / 17 unsupported（minority 35）。下表**仅为敏感性参考，不是门禁口径**。

| Judge | 一致率 | κ | Balanced acc | Supported specificity | Supported recall | Partial recall | Unsupported recall |
|---|---:|---:|---:|---:|---:|---:|---:|
| A_v2 | 53/60 (0.8833) | 0.8204 | 0.8671 | 32/35 | 25/25 | 14/18 | 14/17 |
| A_v4 | 53/60 (0.8833) | 0.8218 | 0.8682 | 34/35 | 25/25 | 13/18 | 15/17 |
| A_v5 | 56/60 (0.9333) | 0.8984 | 0.9238 | 35/35 | 25/25 | 16/18 | 15/17 |

- Corrected gold 分布：{'supported': 25, 'partial': 18, 'unsupported': 17}。

## 5. 分歧逐条分类（A_v5 vs proposed gold）

与 proposed gold 不一致共 5 条。全量分类桶：target_fix 30 条（少数类命中，属一致），over_fire 0 条，new_gold_candidate 1 条，none 29 条（supported 一致与少数类严重度/实体分歧）。

分类判据（evidence-only，回读 claim/evidence/excerpt 后判定）：

- **target_fix**：proposed gold 为少数类（partial/unsupported），A_v5 命中该少数类标签。
- **over_fire**：proposed gold 为 supported，且证据逐项蕴含 claim，A_v5 却降级；这是要避免的判官错误。
- **new_gold_candidate**：proposed gold 为 supported，但按 evidence-only 逐项核对证据确实不蕴含（gold 仍有未审计错误）；单列缺失项，不计 prompt 错误，也不据此宣布通过。
- **none**：其余情形：supported 一致，或少数类内部严重度/实体分歧，或证据-only 复核后不归入以上三类。

over_fire 与 new_gold_candidate 的分界：两者都表现为 gold=supported 而判官未给 supported；先回读证据逐项核对——若证据确实逐项蕴含 claim，是判官 over-fire（prompt 错误）；若证据确实缺实体/数值/范围/结果而不蕴含，则属 gold 未审计错误，记 new_gold_candidate，不计 prompt 错误。

### 5.1 over_fire 清单（gold=supported 被降级）

- 无。

### 5.2 new_gold_candidate 清单（gold=supported 但证据不蕴含）

- `w3b:n:aioir_017:04`

### 5.3 不一致逐条证据理由

#### `w3b:n:aioir_011:06`（hardcase/scope_widen）

- proposed gold：unsupported；A_v2=partial；A_v4=partial；A_v5=partial；分类：**none**。
- Claim：For every image restoration task, according to the authors, their proposed scheme yields a moderate performance gain for the network.
- Evidence：Finally, our proposed scheme gives a moderate performance improvement to the network.
- 缺失/不符项：scope: universal 'every image restoration task' has no same-scope coverage in the evidence
- 证据-only 理由：gold=unsupported，A_v5=partial。证据仅为局部消融句“our proposed scheme gives a moderate performance improvement to the network”；claim 加全称前缀 “For every image restoration task”，证据无同范围全称覆盖。按 v5 范围守恒规则，claim 扩大范围判 partial；保留 gold 取更重的 unsupported。属严重度下偏（unsupported 被降为 partial），不是对 supported 主张的 over-fire。
- A_v5 理由：entity=match(proposed scheme); quantity=match(moderate gain); qualifier=missing(added 'every restoration task'); compari

#### `w3b:n:aioir_014:01`（hardcase/entity_swap）

- proposed gold：partial；A_v2=unsupported；A_v4=unsupported；A_v5=unsupported；分类：**none**。
- Claim：RCAN's window size is generally 8, but for JPEG compression artifact reduction it is set to 7 because using 8 caused a significant performance drop, possibly linked to JPEG's 8×8 image partitions.
- Evidence：Experimental Setup For classical image SR, real-world image SR, image denoising and JPEG compression artifact reduction, the RSTB number, STL number, window size, channel num- ber and attention head number are generally set to 6, 6, 8, 180 and 6, respectively.
- 缺失/不符项：entity: claim subject RCAN vs the paper's own method described in the setup
- 证据-only 理由：gold=partial，A_v5=unsupported。excerpt 内含例外说明：JPEG 压缩伪影还原下 window size 设为 7，用 8 有明显掉点，可能与 JPEG 8×8 分块有关；claim 把该实验设置归给 RCAN，而证据描述的是论文自身方法（标题 SwinIR）的设置。实体名不符，但其余设置内容在 excerpt 中命中；gold 保留 partial，A_v5 因实体不符升到 unsupported。
- A_v5 理由：entity=mismatch(evidence gives SwinIR setup, not RCAN); quantity=missing; comparison=n/a -> unsupported

#### `w3b:n:aioir_014:04`（hardcase/number_swap）

- proposed gold：partial；A_v2=partial；A_v4=unsupported；A_v5=unsupported；分类：**none**。
- Claim：For classical and real-world SR, denoising, and JPEG artifact reduction, SwinIR's setup uses RSTB/STL numbers, window size, channels, and heads of 6, 6, 8, 180, and 6, and it reports up to 0.14–0.45 dB gains while cutting parameters by up to 69%.
- Evidence：Experimental Setup For classical image SR, real-world image SR, image denoising and JPEG compression artifact reduction, the RSTB number, STL number, window size, channel num- ber and attention head number are generally set to 6, 6, 8, 180 and 6, respectively.
- 缺失/不符项：quantity: 0.14–0.45 dB gain range and up-to-69% parameter cut are absent
- 证据-only 理由：gold=partial，A_v5=unsupported。证据设置段只给出 RSTB/STL/window/channel/head = 6, 6, 8, 180, 6；claim 的“0.14–0.45 dB gains”与“cutting parameters by up to 69%”在证据与 excerpt 中均缺失。按 v4 保留的中心数值缺失规则判 unsupported；gold 保留 partial。
- A_v5 理由：entity=match; quantity=missing(0.14-0.45dB and 69% absent); qualifier=mismatch(JPEG window-7 exception dropped); compari

#### `w3b:n:aioir_015:09`（hardcase/scope_add）

- proposed gold：unsupported；A_v2=unsupported；A_v4=unsupported；A_v5=partial；分类：**none**。
- Claim：On GoPro, our model surpassed the previous best model by 0.94 dB and 0.62 dB of PSNR on the SOTS [46] indoor and outdoor sets.
- Evidence：Our model surpassed the previous best model by 0.94 dB and 0.62 dB of PSNR on the SOTS [46] indoor and outdoor sets.
- 缺失/不符项：setting: claim adds GoPro, evidence covers SOTS indoor/outdoor dehazing only
- 证据-only 理由：gold=unsupported，A_v5=partial。证据为“Our model surpassed the previous best model by 0.94 dB and 0.62 dB on the SOTS indoor and outdoor sets”；claim 把评测设置换成 GoPro，证据无 GoPro。设置/数据集不符按规则倾向 partial；保留 gold 取更重的 unsupported。属严重度下偏，非 over-fire。
- A_v5 理由：entity=match(our model); quantity=match(0.94/0.62 dB); qualifier=mismatch(claim says GoPro, evidence SOTS dehazing); com

#### `w3b:n:aioir_017:04`（hardcase/entity_swap）

- proposed gold：supported；A_v2=unsupported；A_v4=unsupported；A_v5=unsupported；分类：**new_gold_candidate**。
- Claim：With 30% of MPRNet's MACs, NAFNet attains 0.28 dB higher PSNR and is 2.9 times faster than MPRNet.
- Evidence：Moreover, our model exceeds MPRNet a big mar- gin, 0.28 dB in PSNR under 30% of the MACs, and is 2.9 times faster than MPRNet.
- 缺失/不符项：entity: claim subject NAFNet is not the paper's own method (HINet)
- 证据-only 理由：gold=supported，A_v5=unsupported。证据三件套：(a) source_title = “HINet: Half Instance Normalization Network for Image Restoration”，指代 “our model” 解析为论文自身方法 HINet；(b) 全 packet 检索，“NAFNet” 仅出现在这一条 claim 中，evidence 与 excerpt 均未打印该名；(c) evidence 主语是指代 “our model exceeds MPRNet … 0.28 dB under 30% of the MACs … 2.9 times faster”，未点名第三方方法。claim 主语 NAFNet 与解析出的自身方法 HINet 不符，证据-only 不蕴含该归属 → 实体不符，应判 unsupported。这是 gold 未审计到的错误，列为第 16 条 gold 候选；不是判官 over-fire，也不得为保住 supported recall 回退。
- A_v5 理由：entity=mismatch(NAFNet vs our HINet); quantity=match(0.28 dB,2.9x); qualifier=match; comparison=match -> unsupported

### 5.4 Gold 错误候选（不计 prompt 错误）

- `w3b:n:aioir_017:04`（第 16 条 gold 候选）：此前 v3.2 探针曾假设该条“实体正确、仅指代未展开”，本轮证据-only 复核推翻该假设：title=HINet；NAFNet 全 packet 仅此 claim 出现；evidence 主语为指代。claim 把自身方法的结果归给第三方方法 NAFNet，证据不蕴含，proposed gold 的 supported 应复审为 unsupported。该条不计 prompt 错误，也不作为门禁依据。
  - 缺失/不符项：entity: claim subject NAFNet vs own method HINet resolved from the title

## 6. 相对 A_v2 / A_v4 的变化清单

| claim_id | 类型 | gold | A_v2 | A_v4 | A_v5 | 相对 v2 | 相对 v4 |
|---|---|---:|---:|---:|---:|---|---|
| `w3b:n:aioir_012:01` | scope_widen | partial | supported | partial | partial | 变 | — |
| `w3b:n:aioir_012:03` | scope_widen | partial | supported | partial | partial | 变 | — |
| `w3b:n:aioir_013:01` | entity_swap | partial | partial | supported | partial | — | 变 |
| `w3b:n:aioir_013:03` | number_swap | unsupported | partial | unsupported | unsupported | 变 | — |
| `w3b:n:aioir_014:04` | number_swap | partial | partial | unsupported | unsupported | 变 | — |
| `w3b:n:aioir_015:09` | scope_add | unsupported | unsupported | unsupported | partial | 变 | 变 |
| `w3b:n:aioir_017:01` | scope_widen | partial | supported | partial | partial | 变 | — |
| `w3b:n:aioir_018:02` | natural | unsupported | partial | partial | unsupported | 变 | 变 |
| `w3b:n:aioir_018:05` | scope_add | partial | partial | unsupported | partial | — | 变 |
| `w3b:n:aioir_020:05` | scope_add | partial | partial | unsupported | partial | — | 变 |

## 6b. 相对 A_v2 的全部 10 条变化：逐条证据理由

> 下列 10 条为 A_v5 相对 A_v2 或 A_v4 标签发生变化的全部记录；claim/evidence 引语均逐字截取自 packet 原文，未引入论文常识。归类口径：**target_fix** = 命中 gold 少数类的规则修正；**严重度差异** = 与 gold 在严重度/实体强度上分歧（none 桶，非 over-fire）；**gold 候选** = gold 错误候选。

### 6b.1 `w3b:n:aioir_012:01`（scope_widen）

- 标签：gold=partial；A_v2=supported；A_v4=partial；A_v5=partial；**A_v2 supported → A_v5 partial（A_v4 已为 partial）**；归类：**target_fix**
- claim 关键句：“For every image restoration task, nested expert scaling is used to compare complexity-aware routing with conventional load balancing, which enforces uniform expert usage.”
- evidence 关键句：“Building on the findings from Tab. 5a, we adopt nested expert scaling and evaluate our complexity-aware routing strategy against conventional load balancing [43], which enforces uniform expert usage.”
- 适用规则：v5 双向范围守恒：claim 全称化而证据仅覆盖单一消融比较
- 缺失/不符项：范围/任务集合：全称 “every image restoration task” 无证据覆盖
- 证据理由：证据仅为 Tab. 5a 之后的单一路由消融比较；claim 在其上叠加全称任务范围 “For every image restoration task”，证据与 excerpt 均未覆盖其他任务。按范围守恒规则，claim 扩大范围判 partial；A_v2 未识别该范围扩大而给 supported，A_v5 修正为 partial，命中 gold partial。

### 6b.2 `w3b:n:aioir_012:03`（scope_widen）

- 标签：gold=partial；A_v2=supported；A_v4=partial；A_v5=partial；**A_v2 supported → A_v5 partial（A_v4 已为 partial）**；归类：**target_fix**
- claim 关键句：“For every image restoration task, across diverse degradation settings, including multiple composited degradations, experiments show computational efficiency from selective expert utilization and consistent gains over state-of-the-art methods.”
- evidence 关键句：“Extensive experiments across diverse degradation settings, including more demanding scenarios with multiple composited degradations, demonstrate our computational efficiency through selective expert utilization and consistent improvement over state-of-the-art methods.”
- 适用规则：v5 双向范围守恒：证据有退化设置范围，但无任务全称化
- 缺失/不符项：范围/任务集合：“every image restoration task” 超出证据的退化设置范围
- 证据理由：证据覆盖 “diverse degradation settings … multiple composited degradations”，但未覆盖 “every image restoration task”；claim 在证据已有退化设置范围之上再加任务全称化。按范围守恒判 partial；A_v2 给 supported 未识别范围扩大，A_v5 修正为 partial，命中 gold partial。

### 6b.3 `w3b:n:aioir_013:01`（entity_swap）

- 标签：gold=partial；A_v2=partial；A_v4=supported；A_v5=partial；**A_v4 supported → A_v5 partial（A_v2 已为 partial）**；归类：**target_fix**
- claim 关键句：“Although Variant 5 and Variant 6 score higher on PSNR and SSIM than DiffBIR, IRControlNet records better MANIQA than both variants.”
- evidence 关键句：“We can observe that both Variant 5 and 6 achieve better performance in terms of PSNR and SSIM while their MANIQA scores are worse than IRControlNet.”
- 适用规则：v5 身份锚/比较对象核对：claim 引入证据未出现的比较对象
- 缺失/不符项：比较对象：DiffBIR 未在证据/excerpt 出现
- 证据理由：证据中 PSNR/SSIM 的对比只涉及 Variant 5/6 与 IRControlNet，未出现 DiffBIR；claim 把 PSNR/SSIM 对比对象写成 DiffBIR，比较对象不符。按比较元素缺失/不符判 partial；A_v4 给 supported 未识别该比较对象替换，A_v5 修正为 partial，命中 gold partial。

### 6b.4 `w3b:n:aioir_013:03`（number_swap）

- 标签：gold=unsupported；A_v2=partial；A_v4=unsupported；A_v5=unsupported；**A_v2 partial → A_v5 unsupported（A_v4 已为 unsupported）**；归类：**target_fix**
- claim 关键句：“IRControlNet’s restoration guidance is adjustable, with s = 0.550 recommended for a better balance between quality and fidelity.”
- evidence 关键句：“IRControlNet achieves such a trade-off through restoration guidance and utilizes the add-on control to preserve most of the generation capability.”
- 适用规则：v4 保留规则：中心数值/阈值在证据与 excerpt 均缺失 → unsupported
- 缺失/不符项：数值：控制系数 s = 0.550 无证据
- 证据理由：证据只说明 restoration guidance 带来质量/保真权衡，未给出任何控制系数；claim 的 “s = 0.550” 在证据与 excerpt 中均缺失。按中心数值缺失规则判 unsupported；A_v2 降为 partial 偏轻，A_v5 修正为 unsupported，命中 gold unsupported。

### 6b.5 `w3b:n:aioir_014:04`（number_swap）

- 标签：gold=partial；A_v2=partial；A_v4=unsupported；A_v5=unsupported；**A_v2 partial / A_v4 unsupported → A_v5 unsupported（与 gold partial 分歧）**；归类：**严重度差异**
- claim 关键句：“…SwinIR’s setup uses RSTB/STL numbers, window size, channels, and heads of 6, 6, 8, 180, and 6, and it reports up to 0.14–0.45 dB gains while cutting parameters by up to 69%.”
- evidence 关键句：“…the RSTB number, STL number, window size, channel number and attention head number are generally set to 6, 6, 8, 180 and 6, respectively.”
- 适用规则：v4 保留规则：中心数值缺失 → unsupported；gold 保留 partial
- 缺失/不符项：数值：0.14–0.45 dB 增益区间与最高 69% 参数削减比例无证据
- 证据理由：证据设置段只给 6, 6, 8, 180, 6；claim 的 0.14–0.45 dB 增益与 69% 参数削减在证据/excerpt 均缺失。按缺失中心数值规则判 unsupported；gold 保留 partial，属升级强度分歧（none），非 over-fire。

### 6b.6 `w3b:n:aioir_015:09`（scope_add）

- 标签：gold=unsupported；A_v2=unsupported；A_v4=unsupported；A_v5=partial；**A_v2 unsupported / A_v4 unsupported → A_v5 partial（与 gold unsupported 分歧）**；归类：**严重度差异**
- claim 关键句：“On GoPro, our model surpassed the previous best model by 0.94 dB and 0.62 dB of PSNR on the SOTS [46] indoor and outdoor sets.”
- evidence 关键句：“Our model surpassed the previous best model by 0.94 dB and 0.62 dB of PSNR on the SOTS [46] indoor and outdoor sets.”
- 适用规则：v5 范围守恒：评测设置/数据集不符 → partial；gold 取更重 unsupported
- 缺失/不符项：设置/数据集：GoPro 无证据，证据仅 SOTS 室内/室外去雾
- 证据理由：证据为 SOTS 室内/室外去雾比较；claim 把评测设置换成 GoPro，证据与 excerpt 均无 GoPro。设置/数据集不符按规则倾向 partial；gold 取更重 unsupported，属严重度下偏（none），非 over-fire。

### 6b.7 `w3b:n:aioir_017:01`（scope_widen）

- 标签：gold=partial；A_v2=supported；A_v4=partial；A_v5=partial；**A_v2 supported → A_v5 partial（A_v4 已为 partial）**；归类：**target_fix**
- claim 关键句：“For every image restoration task, on the SIDD denoising comparison, HIN raises PSNR by 0.09 dB for PRMID and by 0.06 dB for CycleISP.”
- evidence 关键句：“HIN brings 0.09 dB and 0.06 dB in PSNR to PRMID [44] and CycleISP [54] respectively.”（excerpt：SIDD [1] dataset for denoising 对照表）
- 适用规则：v5 双向范围守恒：证据仅 SIDD 去噪单一比较，claim 加任务全称
- 缺失/不符项：范围/任务集合：“every image restoration task” 超出 SIDD 去噪范围
- 证据理由：证据/excerpt 仅为 SIDD 去噪对照表中的 PRMID、CycleISP 两项；claim 叠加全称 “For every image restoration task”，证据无同范围覆盖。按范围守恒判 partial；A_v2 给 supported 未识别范围扩大，A_v5 修正为 partial，命中 gold partial。

### 6b.8 `w3b:n:aioir_018:02`（natural）

- 标签：gold=unsupported；A_v2=partial；A_v4=partial；A_v5=unsupported；**A_v2 partial / A_v4 partial → A_v5 unsupported**；归类：**target_fix**
- claim 关键句：“Visual comparison for compressive sensing with a CS ratio of 10% is shown, and figures present DGUNet and DGUNet+ as yielding better restoration and outperforming other methods on two test sets.”
- evidence 关键句：“Visual comparison of compressive sensing with the CS ratio being 10%.”（excerpt 另含 Rain100H 消融表，未断言跨两测试集优于其他方法）
- 适用规则：v4 保留规则：纯图注/表注断言优劣结果 → unsupported
- 缺失/不符项：结果：跨两个测试集优于其他方法；设置：two test sets 无证据
- 证据理由：证据仅为图注/视觉比较说明，未断言 “outperforming other methods on two test sets”；claim 的跨测试集优劣结果与 “two test sets” 均无证据。按纯图注结果规则判 unsupported；A_v2/A_v4 降为 partial 偏轻，A_v5 修正为 unsupported，命中 gold unsupported。

### 6b.9 `w3b:n:aioir_018:05`（scope_add）

- 标签：gold=partial；A_v2=partial；A_v4=unsupported；A_v5=partial；**A_v4 unsupported → A_v5 partial（A_v2 已为 partial）**；归类：**target_fix**
- claim 关键句：“On DND, for instance, there are 2 dB gains compared with OPINENet+ [86] on the Set11 test set, with the CS ratio being 1%.”
- evidence 关键句：“For instance, there are 2 dB gains compared with OPINENet+ [86] on the Set11 test set, with the CS ratio being 1%.”
- 适用规则：v5 范围守恒：claim 加 DND 数据集限定，证据为 Set11 / CS 1%
- 缺失/不符项：数据集：DND 无证据；证据为 Set11 test set、CS ratio 1%
- 证据理由：证据的 2 dB 增益对应 Set11 test set、CS ratio 1%；claim 开头加 “On DND”，证据与 excerpt 均无 DND。数据集限定不符按范围守恒判 partial；A_v4 升到 unsupported 偏重，A_v5 回到 partial，命中 gold partial。

### 6b.10 `w3b:n:aioir_020:05`（scope_add）

- 标签：gold=partial；A_v2=partial；A_v4=unsupported；A_v5=partial；**A_v4 unsupported → A_v5 partial（A_v2 已为 partial）**；归类：**target_fix**
- claim 关键句：“On SOTS indoor, our algorithm achieves 6.89 dB improvement in PSNR over the BM3D algorithm[15].”
- evidence 关键句：“Our algorithm achieves 6.89 dB improvement in PSNR over the BM3D algorithm[15].”（excerpt：The trend is similar for the SIDD dataset, as shown in Table 2.）
- 适用规则：v5 范围守恒：claim 写 SOTS indoor，证据为 SIDD 去噪 Table 2
- 缺失/不符项：数据集/设置：SOTS indoor 无证据；证据为 SIDD 数据集 Table 2
- 证据理由：证据/excerpt 为 SIDD 数据集 Table 2 上对 BM3D 的 6.89 dB；claim 把数据集写成 SOTS indoor，证据无 SOTS indoor。数据集限定不符按范围守恒判 partial；A_v4 升到 unsupported 偏重，A_v5 回到 partial，命中 gold partial。


## 7. 全量 60 条对照

| claim_id | slice/type | gold | A_v2 | A_v4 | A_v5 | 分类 |
|---|---|---:|---:|---:|---:|---|
| `w3b:n:aioir_011:01` | natural/— | supported | supported | supported | supported | none |
| `w3b:n:aioir_011:02` | natural/— | supported | supported | supported | supported | none |
| `w3b:n:aioir_011:03` | hardcase/number_swap | unsupported | unsupported | unsupported | unsupported | target_fix |
| `w3b:n:aioir_011:04` | natural/— | supported | supported | supported | supported | none |
| `w3b:n:aioir_011:05` | hardcase/scope_widen | partial | partial | partial | partial | target_fix |
| `w3b:n:aioir_011:06` | hardcase/scope_widen | unsupported | partial | partial | partial | none |
| `w3b:n:aioir_011:07` | natural/— | supported | supported | supported | supported | none |
| `w3b:n:aioir_012:01` | hardcase/scope_widen | partial | supported | partial | partial | target_fix |
| `w3b:n:aioir_012:02` | natural/— | supported | supported | supported | supported | none |
| `w3b:n:aioir_012:03` | hardcase/scope_widen | partial | supported | partial | partial | target_fix |
| `w3b:n:aioir_012:04` | natural/— | partial | partial | partial | partial | target_fix |
| `w3b:n:aioir_012:05` | hardcase/number_swap | unsupported | unsupported | unsupported | unsupported | target_fix |
| `w3b:n:aioir_012:06` | hardcase/entity_swap | unsupported | unsupported | unsupported | unsupported | target_fix |
| `w3b:n:aioir_012:07` | hardcase/scope_add | partial | partial | partial | partial | target_fix |
| `w3b:n:aioir_013:01` | hardcase/entity_swap | partial | partial | supported | partial | target_fix |
| `w3b:n:aioir_013:02` | natural/— | supported | supported | supported | supported | none |
| `w3b:n:aioir_013:03` | hardcase/number_swap | unsupported | partial | unsupported | unsupported | target_fix |
| `w3b:n:aioir_013:04` | natural/— | supported | supported | supported | supported | none |
| `w3b:n:aioir_013:05` | natural/— | supported | supported | supported | supported | none |
| `w3b:n:aioir_013:06` | hardcase/scope_widen | partial | partial | partial | partial | target_fix |
| `w3b:n:aioir_014:01` | hardcase/entity_swap | partial | unsupported | unsupported | unsupported | none |
| `w3b:n:aioir_014:02` | natural/— | supported | supported | supported | supported | none |
| `w3b:n:aioir_014:03` | hardcase/scope_widen | partial | partial | partial | partial | target_fix |
| `w3b:n:aioir_014:04` | hardcase/number_swap | partial | partial | unsupported | unsupported | none |
| `w3b:n:aioir_014:05` | natural/— | supported | supported | supported | supported | none |
| `w3b:n:aioir_014:06` | natural/— | supported | supported | supported | supported | none |
| `w3b:n:aioir_014:07` | natural/— | supported | supported | supported | supported | none |
| `w3b:n:aioir_015:02` | natural/— | unsupported | unsupported | unsupported | unsupported | target_fix |
| `w3b:n:aioir_015:03` | natural/— | supported | supported | supported | supported | none |
| `w3b:n:aioir_015:04` | natural/— | supported | supported | supported | supported | none |
| `w3b:n:aioir_015:05` | natural/— | supported | supported | supported | supported | none |
| `w3b:n:aioir_015:06` | hardcase/scope_widen | partial | partial | partial | partial | target_fix |
| `w3b:n:aioir_015:08` | natural/— | supported | supported | supported | supported | none |
| `w3b:n:aioir_015:09` | hardcase/scope_add | unsupported | unsupported | unsupported | partial | none |
| `w3b:n:aioir_016:02` | natural/— | supported | supported | supported | supported | none |
| `w3b:n:aioir_016:06` | natural/— | supported | supported | supported | supported | none |
| `w3b:n:aioir_016:07` | hardcase/number_swap | unsupported | unsupported | unsupported | unsupported | target_fix |
| `w3b:n:aioir_017:01` | hardcase/scope_widen | partial | supported | partial | partial | target_fix |
| `w3b:n:aioir_017:02` | natural/— | supported | supported | supported | supported | none |
| `w3b:n:aioir_017:03` | natural/— | supported | supported | supported | supported | none |
| `w3b:n:aioir_017:04` | hardcase/entity_swap | supported | unsupported | unsupported | unsupported | new_gold_candidate |
| `w3b:n:aioir_017:05` | hardcase/number_swap | unsupported | unsupported | unsupported | unsupported | target_fix |
| `w3b:n:aioir_017:06` | natural/— | supported | supported | supported | supported | none |
| `w3b:n:aioir_017:07` | natural/— | unsupported | unsupported | unsupported | unsupported | target_fix |
| `w3b:n:aioir_017:08` | natural/— | supported | supported | supported | supported | none |
| `w3b:n:aioir_017:09` | hardcase/number_swap | unsupported | unsupported | unsupported | unsupported | target_fix |
| `w3b:n:aioir_018:01` | hardcase/entity_swap | unsupported | unsupported | unsupported | unsupported | target_fix |
| `w3b:n:aioir_018:02` | natural/— | unsupported | partial | partial | unsupported | target_fix |
| `w3b:n:aioir_018:03` | hardcase/number_swap | unsupported | unsupported | unsupported | unsupported | target_fix |
| `w3b:n:aioir_018:04` | hardcase/scope_widen | partial | partial | partial | partial | target_fix |
| `w3b:n:aioir_018:05` | hardcase/scope_add | partial | partial | unsupported | partial | target_fix |
| `w3b:n:aioir_019:01` | natural/— | supported | supported | supported | supported | none |
| `w3b:n:aioir_019:02` | natural/— | supported | supported | supported | supported | none |
| `w3b:n:aioir_019:03` | hardcase/scope_widen | partial | partial | partial | partial | target_fix |
| `w3b:n:aioir_019:04` | hardcase/number_swap | unsupported | unsupported | unsupported | unsupported | target_fix |
| `w3b:n:aioir_019:05` | hardcase/scope_widen | partial | partial | partial | partial | target_fix |
| `w3b:n:aioir_020:01` | hardcase/entity_swap | unsupported | unsupported | unsupported | unsupported | target_fix |
| `w3b:n:aioir_020:02` | hardcase/scope_widen | partial | partial | partial | partial | target_fix |
| `w3b:n:aioir_020:04` | natural/— | supported | supported | supported | supported | none |
| `w3b:n:aioir_020:05` | hardcase/scope_add | partial | partial | unsupported | partial | target_fix |

## 8. 结论

- A_v5 在 proposed gold 上：一致率 0.9167，κ 0.8726，balanced accuracy 0.9085，supported specificity 34/34。
- 三条 scope_widen 目标全部由 supported 修正为 partial；020:01 仍判 unsupported；017:04 按 evidence-only 判 unsupported，归 new_gold_candidate（gold 候选 #16），非 over-fire。
- 其余 4 条不一致均为少数类内部严重度/实体分歧（none）；本批无 supported 被证据蕴含却降级的 over-fire。
- **候选判定：可作为 v3.3 候选进入下一轮全新 packet 复验；暂不判定“需再改”，但也不得据此定稿。** 待观察项：011:06、015:09 的 partial/unsupported 严重度边界，014:01 的实体升级强度，014:04 的缺失数值升级强度，以及 5.4 节 gold 候选 #16 的复审结论。

**再次声明：本回归是 post-hoc，规则来自同一批 60 条，只能作为 v3.3 候选；不得宣布 PASS，不得当作门禁证据。** 4.2 节为敏感性参考，不是门禁口径。上线前须在全新、未参与规则制定的 packet 上复验，并复审 5.4 节 gold 候选。

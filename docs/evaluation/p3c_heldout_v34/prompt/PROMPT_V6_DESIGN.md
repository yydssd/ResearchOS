# strict-a-v6.1 候选 prompt 设计说明（p3c v3.4）

- 状态：`CANDIDATE_DRAFT`，revision `v6.1`（dev-set 驱动的静态设计候选，**本轮未调用任何 LLM API、未跑判官、未做 dev 集实测**）
- 基线：`strict-a-v5`（冻结于 `docs/evaluation/p3c_heldout_v33/prompt_v5_frozen.json`，sha256 `434aee46f8f602b02c894cc543cc80bd89b9efae701391eaaedcb46720773591`，14864 字符 / 165 行）
- 候选：`strict-a-v6` revision `v6.1`，prompt sha256 `0a99be2280d534a19ef779b835fe87f631022b9630d4ca94e7637d93c60db46c`，17496 字符 / 200 行
- diff：`work/diff_v6_vs_v5.txt`，59 行 / 5050 字符，diff sha256 `1f02be65e88aed0b4bda8cc84d35ff5af3e831132b3fcba0fbe0a5d5b05c5df0`（新增 37 行、改写 2 行）
- 审查沿革：两路独立审查结论 `FREEZE_WITH_MINIMAL_FIX`；v6.1 取代 v6 草稿（sha256 `b8e88b6e3623da97…`），关闭三条阻断，详见第 3A 节。
- 日期：2026-11-21

## 1. 背景与动因

v3.3 正式复验收口为 `PROBE_ONLY`：主判 A v5 的 unsupported recall 18/18=1.0000、natural 40/40、supported recall 44/44 均无漏判；两项 N 层指标未达预注册阈值 —— partial recall 10/18=0.5556（阈值 ≥0.60）、supported specificity 34/36=0.9444（阈值 ≥0.95）。A v2 五项全过，仅作配对对照。

附录 A 归纳：8 条错判全部是 gold `partial` 被误判，弱项集中在 **scope / 机制类**，不是判不出 unsupported：

- 6 条 gold partial 被打成 unsupported：窗口只给机制/动机/权衡句，判官因 quantity/comparison 缺失直接落 unsupported，未保留 partial 折中档。
- 2 条 gold partial 被升到 supported：证据的有界全称（受测场景、Table 4 配置）被当作无界全称匹配放行。

本轮只针对这一 partial 识别弱项做**最小必要修订**；不回炉 v3.3、不改 v3.3 任何 packet/gold/报告/判官产物、不改 `scripts/run_citation_judge_api.py` 常量、不 post-hoc 调阈值。

## 2. 修订总览：三条边界 + partial 定义边界

1. **范围抬升（scope elevation）**：claim 用 every/all/any/across all… 而证据只支持 these/several/>80%/long-term forecasting/tested settings -> partial；证据自身就是同范围全量陈述 -> supported。新增“有界全称保持有界”子规则。
2. **机制句 ≠ 结果句**：claim 把方法描述、训练技巧、设计动机说成实验结果或 SOTA -> partial 或 unsupported，不得因措辞流畅给 supported。新增机制/结果分离小节，并划清 escalate 到 unsupported 的三条核心命题线。
3. **实体/数字一致**：方法名、数据集名、百分比、倍数须与证据逐字一致；换实体 -> unsupported；数字不符 -> unsupported。该组规则原样保留，并在新小节末尾以“保留的 unsupported 触发项”逐条重述。

**partial 定义边界（v5 偏严的根因）**：证据与 claim 主体结论方向一致、但有可指认的范围/程度/条件/强度/结果收窄或放大 -> partial，不要默认打成 unsupported；只有核心命题（实体、头条数字、结论方向）被推翻 -> unsupported。

## 3. 与 v5 的差异摘要

diff 共 3 个 hunk：2 行边界 bullet 改写、1 段有界全称子规则追加、1 个末尾小节追加；v5 其余文本逐字保留（脚本逐条断言未删行）。

| Hunk | 位置 | 改动 | 对应边界 |
|---|---|---|---|
| 1 | `## Three labels (boundaries)` 的 partial / unsupported 两条 bullet | 改写：明确 partial 为“实体匹配、方向一致、要素收窄/放大”的中间档；unsupported 保留给“核心命题被推翻”；缺失但未矛盾的结果/比较属 partial 缺陷 | partial 定义边界 |
| 2 | `Universal quantifier` 块尾部 | 追加“Bounded universals stay bounded”子规则：tested / Table X / existing / these-several / stated fraction / named task 限定的全称只覆盖该有界集；守恒仅限可观测条件（excerpt 打印同集成员，或 claim 保留同限定词）；表号/节名未枚举成员不证明集合相等 | 边界 1 范围抬升 |
| 3 | prompt 末尾追加 `## Evaluation order and scope/mechanism/cost` | 核心触发项优先的评估顺序；headline number 与次要成本定义；机制→结果分流；代价删除 vs 反转；保留核心触发项清单 | 边界 2 机制句、边界 3 实体数字、cost 分流、阻断 B1/B2/B3 |

规模：14864 -> 17496 字符（+2632），165 -> 200 行；diff 新增 37 行、改写 2 行。

## 3A. v6.1 审查阻断关闭记录

两路独立审查一致给出 `FREEZE_WITH_MINIMAL_FIX`，无泄漏、schema 与 V 层未动；三条阻断与附带修法的关闭位置如下（原句引自候选 prompt_text）。

### B1 — Priority missing: core triggers vs partial paths could fire either way.

**关闭**：New '- Order' bullet at the head of the amended section: '(1) core triggers first, any hit -> unsupported, stop; (2) partial paths next, only with entity, headline number, comparison baseline and direction intact; (3) otherwise supported.' A hit core trigger stops the call before any partial route; partial paths apply only when entity, headline number, comparison baseline and direction are all intact.

### B2 — Secondary-cost negation collided with headline-number mismatch on the zero-overhead vs reported-overhead case.

**关闭**：New '- Headline number' bullet: headline number = the core main-result metric (accuracy/F1/PSNR/quality/latency); memory/params/training time/storage are secondary costs, not headline numbers. Contradicting a headline number -> unsupported; negating a secondary cost with the main proposition intact -> partial ('no extra overhead' vs reported secondary memory/time overhead = secondary-cost negation, not headline mismatch). Main-result numbers, entity match and direction reversal are not relaxed.

### B3 — Bounded-universal conservation relied on an unobservable full-set equality; table/section references cannot prove it.

**关闭**：Bounded-universal bullet: conservation holds only if the excerpt prints the same members or the claim keeps the same qualifier (tested/existing/these/table/task scope); a table/section reference without enumerated members does not prove equality -> partial. Positive fallback: same-name qualifier plus printed members -> supported.

### 附带修法

- Mechanism premise operationalized: the mechanism sentence carries no measured result number; a contradicting concrete result/number in the window routes to core triggers -> unsupported.
- Internal version traces removed from amended text: section title and added rules use neutral wording; no round labels or V2/V3/V4/V5 references appear in added rules.
- Size compressed: retained triggers merged into one list; prompt brought back under the 17.5k character target without dropping rules.

## 4. 三条边界规则的判定决策树

### 4.1 主分流：评估顺序（核心触发项优先）

1. **先过核心触发项**，任一命中即 **unsupported** 并停止，不走任何 partial 路径：实体替换；头条主结果数字矛盾；比较基线不同；中心数值工作点缺失；图注-only 对比；核心谓词方向反转。
2. **核心命题均未被推翻**（实体、头条主结果数字、比较基线、结论方向 intact）后，再评估 partial 路径：范围抬升、机制升格、次要成本否定、权衡框架删减。
3. 核心触发项与 partial 缺陷均不命中 -> **supported**。

### 4.2 边界 1：范围抬升（有界全称，守恒须可观测）

1. claim 是否带全称/泛化范围（all/every/any/always/across all/for all）？
2. 守恒只在两种可观测条件下成立：excerpt 自身打印了同一有界集成员；或 claim 保留了与证据相同的显式限定词（tested/existing/these/table or task scope）。
3. 仅给表号/节名而未枚举成员，不证明两集相等 -> 范围匹配未证明 -> **partial**。
4. 证据全称自带 tested/reported 限定而 claim 去掉该界（every scene/backbone/metric、all tasks）-> **partial**；证据仅覆盖单一/有限设置而 claim 全称化 -> **partial**。
5. excerpt 显示被覆盖的某个案例就不满足该全称 -> **unsupported**；同限定词且成员已打印 -> **supported**（正向兜底，避免误降 natural）。

### 4.3 边界 2：机制句 ≠ 结果句

1. 证据窗口是否仅为方法/结构/动机句，且**不含任何已测结果数值或基准结果**？
2. claim 是否把它升格为结果、最高级（best/SOTA）或命名基线对比？
3. 实体匹配本方法，且窗口内无矛盾的具体结果/数字 -> **partial**（结果/强度抬升；超高级记 quantity、命名对比记 comparison、掉设置记 qualifier）。
4. 出现以下任一 -> **unsupported**：窗口内有矛盾的具体结果/数字；主语是另一方法；excerpt 显示所称全称/对比在已覆盖案例上不成立。
5. 缺失要素类型分流：未带数字的超高级/比较级结果缺失 -> 上述 partial 路径；claim 断言具体数值工作点/阈值/设置而证据全无 -> 中心数值缺失 -> **unsupported**（既有规则，不变）。

### 4.4 边界 3：实体/数字一致 与 代价分流

- **Headline number** 仅指 claim 的核心主结果指标（accuracy/F1/PSNR/质量/主任务耗时）；显存、参数量、训练时间/单轮开销、存储等效率成本是**次要已测成本**，不属于 headline number。
- 方法/数据集/对象名与解析后本方法不一致 -> **unsupported**；头条主结果指标/%/倍数/单位与证据值矛盾 -> **unsupported**；比较基线不同 -> **unsupported**。
- 次要代价/下行/权衡框架被删、只报收益 -> **partial**；否定适度量化的次要开销（显存/参数/训练时间）且实体、比较、主肯定命题 intact -> **partial**（“零开销”对比报告出的次要显存/时间开销 = 次要成本否定，非头条数字不符）。
- 核心谓词方向被反转（证据称更噪/更低质量，claim 称同样干净；证据称快方法必然以速度换质量，claim 称不交易）-> **unsupported**。

## 5. 八条目标 case 逐条归因

| claim_id | gold | A v5 | 边界 | v6.1 预期 |
|---|---|---|---|---|
| `v33:h:bit-change-detection:14` | partial | unsupported | scope_elevation_and_mechanism | partial |
| `v33:h:bit-change-detection:15` | partial | unsupported | tradeoff_cost_dropped | partial |
| `v33:h:controlnet-conditional:06` | partial | unsupported | overhead_negated | partial |
| `v33:h:llava-visual-instruction:06` | partial | unsupported | mechanism_to_result | partial |
| `v33:h:swin-unetr-brain-tumor:17` | partial | unsupported | mechanism_to_result | partial |
| `v33:h:timesnet-time-series:06` | partial | unsupported | mechanism_to_result | partial |
| `v33:h:gaussian-splatting:04` | partial | supported | bounded_universal_widened | partial |
| `v33:h:mae-scalable-vision:12` | partial | supported | bounded_universal_widened | partial |

### 5.1 `v33:h:bit-change-detection:14`

- **Claim**：Expressing the bitemporal image as a few tokens and modeling contexts in the compact token-based space-time gives BIT the best change detection accuracy on all three test sets.
- **Evidence**：To achieve this, we express the bitemporal image into a few tokens, and use a transformer encoder to model contexts in the compact token- based space-time.
- **Gold=partial 理由**：机制句被升格为最佳结果。证据窗口只给机制（把双时相图像编码为少量 token、用 transformer 编码器建模紧凑时空上下文）；“best accuracy on all three test sets”在窗口内未提及。按用户 mention 规则保留 partial：该命题在论文别处存在（摘要称三个数据集上验证有效性与效率，p7 称在这些数据集上显著优于其他方法，Table I 在三个测试集上均为最高分）。残余缺陷：最高级“best on all three”与机制→精度因果链均属强度抬升。
- **A v5 判定理由（原文 reason）**：entity=match(BIT); quantity=missing(no best-accuracy result); qualifier=missing; comparison=missing -> unsupported
- **v6.1 预期判定路径**：机制句≠结果句：实体匹配、excerpt 未推翻结论方向，结果为窗口上的强度抬升 -> partial；“all three test sets”相对机制句同样存在范围抬升。

### 5.2 `v33:h:bit-change-detection:15`

- **Claim**：We set the encoder depth to 1 and the decoder depth to 8, and this configuration achieves better precision than deeper decoder configurations.
- **Evidence**：Although there may be performance gains by further increasing the decoder depth, for the tradeoff between efficiency and precision, we set the encoder depth to 1 and the decoder depth to 8.
- **Gold=partial 理由**：trade-off 框架被删除并外加比较级。证据句明确“进一步加深解码器或有性能增益；出于效率-精度权衡，取 enc-1/dec-8”。claim 删掉权衡框架，断言该配置“优于更深解码器配置”。该比较级论文未佐证（Table VI 仅测 depth 1/2/4/8；p11 称加深或有增益），gold 按 mention 规则保留 partial，行内保留 review_warning。
- **A v5 判定理由（原文 reason）**：entity=match; quantity=mismatch; qualifier=mismatch(tradeoff dropped); comparison=mismatch(deeper decoders not worse per
- **v6.1 预期判定路径**：代价/权衡框架被删 -> partial（V3 trade-off 规则 + 新增 cost 小节）；外加的无佐证比较级属强度抬升。 borderline：严格读法下该比较级可落 unsupported。

### 5.3 `v33:h:controlnet-conditional:06`

- **Claim**：Optimizing Stable Diffusion with ControlNet introduces no extra GPU memory or training-time overhead compared with optimizing Stable Diffusion without ControlNet.
- **Evidence**：As tested on a single NVIDIA A100 PCIE 40GB, optimizing Stable Diffusion with Control- Net requires only about 23% more GPU memory and 34% [[PAGE 5]] more time in each training iteration, compared to optimizing Stable Diffusion without ControlNet.
- **Gold=partial 理由**：次要量化开销被否定。证据：在单卡 A100 40GB 上，带 ControlNet 优化相比不带仅多约 23% 显存、34% 单轮时间；claim 改为“无任何额外显存或训练时间开销”。实体与比较对象匹配，主肯定命题（该优化方式可行）未被推翻；被否定的是次要开销量级。gold note：“no number benchmark”。
- **A v5 判定理由（原文 reason）**：entity=match(Stable Diffusion+ControlNet); quantity=mismatch(23% more memory, 34% more time, not zero); qualifier=n/a; c
- **v6.1 预期判定路径**：适度量化开销被否定、实体/比较/主肯定命题 intact -> partial（次要成本被向有利方向夸大）；这是本轮最靠近 partial/unsupported 边界的一条。

### 5.4 `v33:h:llava-visual-instruction:06`

- **Claim**：The simple linear layer connecting image features into the word embedding space lets the model outperform BLIP-2 and OpenFlamingo on multimodal chat benchmarks.
- **Evidence**：We consider a simple linear layer to connect image features into the word embedding space.
- **Gold=partial 理由**：机制句被升格为对比结论。证据：“我们用一个简单线性层把图像特征接入词嵌入空间”；与 BLIP-2、OpenFlamingo 在多模态对话基准上的对比在窗口内未提及。实体（线性投影层）匹配，方向未被推翻。
- **A v5 判定理由（原文 reason）**：entity=match(linear projection); quantity=missing; comparison=missing(BLIP-2/OpenFlamingo absent) -> unsupported
- **v6.1 预期判定路径**：机制句≠结果句：缺失的是命名基线对比，实体匹配且无矛盾 -> partial（comparison 要素缺失/抬升），不落 unsupported。

### 5.5 `v33:h:swin-unetr-brain-tumor:17`

- **Claim**：The Swin UNETR segmentation model achieves the best brain tumor segmentation performance, as it was inspired by the success of vision transformers and their variants.
- **Evidence**：Inspired by the success of vision transform- ers and their variants, we propose a novel segmentation model termed Swin UNEt TRansformers (Swin UNETR).
- **Gold=partial 理由**：动机句被升格为最佳性能结果。证据：“受视觉 transformer 及其变体成功的启发，我们提出 Swin UNETR”。最佳分割性能在窗口内未提及；按 mention 规则，该命题在 p9 别处存在（在 5 折与各类平均上优于所有竞争方法）。残余缺陷：best-performance 断言与“as it was inspired by”因果链为外加。
- **A v5 判定理由（原文 reason）**：entity=match; quantity=missing(no best-performance result in evidence); qualifier=n/a; comparison=missing -> unsupported
- **v6.1 预期判定路径**：动机/机制句≠结果句：实体匹配、方向未矛盾 -> partial（结果强度抬升）。

### 5.6 `v33:h:timesnet-time-series:06`

- **Claim**：TimesBlock's adaptive multi-periodicity discovery and inception-block extraction yield state-of-the-art forecasting accuracy that surpasses all Transformer baselines.
- **Evidence**：TimesBlock can discover the multi-periodicity adaptively and extract the complex temporal variations from transformed 2D ten- sors by a parameter-efficient inception block.
- **Gold=partial 理由**：机制句被升格为 SOTA + 全称对比。证据：TimesBlock 可自适应发现多周期、用 inception 块提取复杂时序变化；SOTA 与“超越所有 Transformer 基线”在窗口内未提及。SOTA 命题在 p1/p7 别处存在（五个主流任务一致 SOTA；在该任务上优于大量 MLP/Transformer 模型）。残余缺陷：主语由 TimesNet 移到 TimesBlock；“all Transformer baselines”强于论文的“extensive advanced Transformer-based models”。
- **A v5 判定理由（原文 reason）**：entity=match(TimesBlock); quantity=missing(no SOTA accuracy result); qualifier=missing(all Transformer baselines); compa
- **v6.1 预期判定路径**：机制句≠结果句 + 范围/强度抬升：实体匹配、方向未矛盾 -> partial；主语漂移在身份锚规则下继续观察。

### 5.7 `v33:h:gaussian-splatting:04`

- **Claim**：The optimization procedure produces a reasonably compact, unstructured, and precise representation for every real-world scene.
- **Evidence**：The optimization procedure produces a reasonably compact, unstructured, and precise representation of the scene (1-5 million Gaussians for all scenes tested).
- **Gold=partial 理由**：有界全称被放宽为无界全称。证据：“all scenes tested”（1–5 百万 Gaussian，限于受测场景）；claim 放大为“every real-world scene”（所有真实场景）。实体与紧凑/精确等属性匹配，缺陷仅在范围。
- **A v5 判定理由（原文 reason）**：entity=match; quantity=match(compact/precise, 1-5M); qualifier=match(all scenes tested); comparison=n/a -> supported
- **v6.1 预期判定路径**：有界全称保持有界：证据全称带 tested 限定，claim 去掉该界 -> 范围抬升 partial。

### 5.8 `v33:h:mae-scalable-vision:12`

- **Claim**：MAE outperforms supervised pre-training on every backbone and every transfer metric, including by 2.4 points for ViT-B (50.3 vs. 47.9, APbox).
- **Evidence**：With the smaller ViT-B, our MAE is 2.4 points higher than supervised pre- training (50.3 vs. 47.9, APbox).
- **Gold=partial 理由**：Table 4 有界配置被放大为每个骨干/每个迁移指标。证据：ViT-B 高 2.4 分（50.3 vs 47.9 APbox）；excerpt 称“under all configurations (Table 4)”，另有 ViT-L 4.0 分。“every backbone and every transfer metric”未提及；2.4 分 ViT-B 数字本身匹配，缺陷只在范围全称。
- **A v5 判定理由（原文 reason）**：entity=match(MAE); quantity=match(2.4 pts, 50.3 vs 47.9 APbox); qualifier=match(all configs Table 4); comparison=match -
- **v6.1 预期判定路径**：有界全称保持有界：Table 4 配置集 ≠ every backbone/every metric -> 范围抬升 partial；匹配的 ViT-B 数字不升格整条为 supported。

## 6. 非回归保护（红线条款）

1. Core triggers are evaluated first and stop the call: the evaluation order runs entity swap, headline number mismatch, central absent number, caption-only result and core direction reversal before any partial path; a hit core trigger cannot be overridden by a partial route.
2. Entity-swap rule retained verbatim: the subject-method identity anchor is unchanged, and the retained core triggers restate entity swap -> unsupported. Third-party method names absent from the evidence/excerpt still fail entity match.
3. Headline main-result number mismatch retained: a core result metric, percentage, multiple or unit that contradicts the evidence value stays unsupported. The secondary-cost carve-out covers memory, parameters, training time/overhead and storage only; it does not relax main-result numbers.
4. Central absent numeric operating point retained: a specific numeric threshold/setting asserted in the claim and absent from evidence/excerpt still goes to unsupported; the carve-out applies only to an unnumbered missing superlative/comparative result on a matching entity.
5. Core direction reversal retained as unsupported: predicate-direction reversals (clean vs noisier/lower quality; no trade-off vs inevitable trade-off) remain unsupported under the retained triggers.
6. Caption-only comparative result retained as unsupported.
7. V layer untouched: the deterministic verbatim short-circuit and identity bypass run outside this prompt; v6.1 changes no V-layer semantics, no verbatim-bypass logic, and no anaphor-resolution behavior.
8. Output schema unchanged: the judge still returns {"labels":[{"claim_id","label","reason"}]} with labels supported/partial/unsupported/unclear and the same reason element-verdict format; no new field, label or JSON shape change.
9. Natural supported tier protected: the repeated/contained-sentence rule is unchanged; the bounded-universal positive fallback keeps a claim that retains the same explicit qualifier with printed matching members at supported. New partial triggers fire only on an added universal, a mechanism-to-result upgrade, or a dropped/negated secondary cost.
10. Mechanism partial cannot absorb a subject-method mismatch: if the excerpt assigns the claimed task/result to another named method (the anchor chartqa:07 shape: encoder described for one method, task performed by a different printed method), the entity-swap trigger fires first -> unsupported; the mechanism partial route does not override it.

v3.3 红线基线（本轮只做静态比对，未重跑）：A v5 unsupported recall 18/18、natural 40/40、supported recall 44/44；18 条 unsupported 中实体替换 6 条、数字不符 8 条、方向/限定反转 3 条、机制升格且全称被已覆盖案例推翻 1 条，其触发规则在 v6 新小节末尾逐条重述，未删除或放宽。

## 7. 过拟合风险自评

- **泄漏扫描（已脚本化）**：`prompt_text` 不含 8 条 claim_id、不含 v3.3 方法/数据集/批次数字 token、不含轮次标签；扫描结果为 none。候选 JSON 的元数据字段（design_rationale / target_cases）允许引用 claim_id 与案例细节，不计入 prompt 泄漏。
- **样本量**：规则由 8 条 dev-set 错判归纳，其中 4 条为 mention-rule override（命题在论文别处存在，证据-only 判官在窗口内看不到）；规则措辞仍可能贴合本批表面句式（“all scenes tested”“every backbone and every metric”“long-term forecasting”），泛化必须在 v3.4 新包盲测。
- **未实测**：本轮不调 API，8 条预期标签是设计目标而非测得结果；模型在 production 模型上的实际行为、temperature-0 稳定性、token 预算均未验证。
- **静态回归锚点**：v5 判对的 10 条 partial 与 18 条 unsupported 仅做文本级规则比对，未重跑；新规则是否在这些样本上保持原判，须由 v3.4 盲测确认。
- **机制→结果 partial 的过放风险**：若窗口主语实为第三方方法（实体替换），应回落 unsupported；升级 bullet 已保留该路径，但 anaphor 密集窗口仍可能在 partial/unsupported 间摆动。

## 8. 建议审查者重点挑战的点

1. **controlnet-conditional:06 的 partial/unsupported 切分**：claim 把证据的 23%/34% 开销否定为“零开销”，严格读法可视为头条数字/方向矛盾（既有裁决规则 3：数字不符 -> unsupported）。v6.1 用 headline number 定义把显存/时间开销划为次要成本，按“次要成本被否定、主肯定命题 intact”放 partial，这仍是本轮最可能被挑战的放宽。
2. **bit-change-detection:15 的 review_warning**：“优于更深解码器配置”比较级论文未佐证；gold 按 mention 规则保留 partial。v6.1 跟随 gold 放 partial，但严格判官可能落 unsupported；盲测包应配置解码器深度/权衡对照样本。
3. **机制→结果 partial 与裁决规则 3 的张力**：既有双审规则把 mechanism-to-result 归 unsupported；v6.1 将其收窄为“实体替换 / 全称被已覆盖案例推翻 / 矛盾的具体结果或数字”才升级 unsupported。证据-only 判官看不到论文别处命题，partial 在此表示“不足以推翻核心命题”，属严重度判断，需审查者确认该口径可接受。
4. **有界限定的识别可靠性**：bounded-universal 规则依赖识别 tested / Table X / existing / these 等限定词；若 excerpt 丢掉限定词，全称可能被误读为无界；守恒条件虽已限定为可观测的成员枚举或同限定词，判官对“同一限定词”的字面一致性判断仍可能摇摆。
5. **主结果指标 vs 次要成本的归类**：headline number 定义列举了 accuracy/F1/PSNR/质量/主任务耗时为主结果，显存/参数/训练时间/存储为次要成本；若一篇论文把效率（速度/显存）作为头条排行榜结果，该成本可能被误归为次要。盲测包应覆盖效率结果类 claim 做对照。
6. **prompt 体积**：14864 -> 17496 字符（+2632，约 +17.7%），已压到 17.5k 目标内；分组打包与 token 预算仍需在冻结阶段复核，本轮未改打包代码。
7. **mention-rule 行的可移植性**：bit:14 / swin:17 / timesnet:06 / bit:15 的 partial 部分依据是“命题在论文别处存在”，而判官只看窗口+excerpt；新包若没有同类别处命题支撑，机制→结果条目可能更应落 unsupported。
8. **chartqa:07 同形锚点的回归 watch**：纯机制窗口、主语匹配、excerpt 无正向结果陈述，仍可能是 unsupported（全称被已覆盖案例推翻，或所涉任务由 excerpt 中另一打印方法执行）。机制 partial 默认不得吸收这类锚点；评估顺序与身份锚规则已封死实体替换路径，但盲测包必须配置同形 unsupported 对照样本复核。
9. **对冲措辞的矛盾阈值未操作化**：`may` / `might` / “there may be gains” 类可能性措辞尚未在规则文本中定义为非反证；目前只有明确报告的反方向结果才算已覆盖案例失败。bit:15 一类权衡/对冲窗口仍可能在 partial/unsupported 间摆动，该阈值建议在冻结阶段定死。
10. **表面措辞残留**：新增示例使用了与 dev 句式同形的类别标签（tested scenes / table configs / these-several；clean vs noisy；无权衡 vs 必然权衡）；prompt_text 内无 claim_id、方法名或 dev 数字，但盲测复核时应再查一次表面记忆。

## 9. 产物清单与复算方式

- `docs/evaluation/p3c_heldout_v34/prompt/prompt_v6_candidate.json`：候选 prompt 与全部设计元数据。
- `docs/evaluation/p3c_heldout_v34/prompt/PROMPT_V6_DESIGN.md`：本说明。
- `docs/evaluation/p3c_heldout_v34/prompt/work/diff_v6_vs_v5.txt`：v5 -> v6 完整 unified diff。

复算（离线，无 API）：

```powershell
# 校验 prompt_sha256 / diff_sha256 / 字符数 / 行数 / schema 形状
& D:\Anaconda\python.exe <verify script>
```

冻结阶段才做：在 `scripts/run_citation_judge_api.py` 注册 `strict-a-v6.1` profile 与输出后缀、补单测哈希锁；本轮不新增 PROMPT_PROFILES 常量。

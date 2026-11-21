# R2 独立审查：strict-a-v6 候选 prompt 的泛化性与泄漏

> 审查角色：R2（独立泛化性 / 泄漏审查）。只读审查，未修改候选、基线、diff、v3.3 任何产物；未调用 LLM API、未做实测跑分；不引用另一审查者的意见。
> 审查对象：
> - 候选 `docs/evaluation/p3c_heldout_v34/prompt/prompt_v6_candidate.json`（`profile=strict-a-v6`，`status=CANDIDATE_DRAFT`）
> - 基线 `docs/evaluation/p3c_heldout_v33/prompt_v5_frozen.json`（strict-a-v5，冻结）
> - diff `docs/evaluation/p3c_heldout_v34/prompt/work/diff_v6_vs_v5.txt`
> - 设计说明 `docs/evaluation/p3c_heldout_v34/prompt/PROMPT_V6_DESIGN.md`（仅作线索）
> - dev 集：`p3c_heldout_v33/packet.json` 80 条 N claim、`labels_effective_v33.json`（gold）、`work/judge/score_v33.json` 与 `judge_A_v5_v33_packet.json`（A v5 原判与 reason）。
>
> 静态核验（已独立复算）：prompt_text 19911 字符 / 233 行，sha256 `b8e88b6e…8262e1`，与候选元数据一致；v5 基线 14864 字符 / 165 行，sha256 `434aee46…20773591`，一致；diff sha256 `6bbddf30c96826e4725d3af7decb67b1094ccb4c6dc06dd34ed36fda3aecef04`，一致。

## 结论一行

**`FREEZE_WITH_MINIMAL_FIX`**：无 claim_id / 数字片段 / 方法名清单等硬性泄漏，schema 与 V 层旁路未动；但新增的「机制句→结果抬升 partial」规则是为 4 条 mention-rule override dev 样本打的补丁，证据-only 判官无法在新包上稳定复现该口径，且与保留的 unsupported 触发项之间**缺少优先级条款**，一条 v3.3 unsupported 锚点（chartqa:07）有被拉成 partial 的现实风险；冻结前须补一条优先级/兜底条款并把 dev 表面措辞从示例中泛化掉。

---

## 阻断项 / 非阻断建议清单

### 阻断项（冻结前必须处理）

- **B1（规则优先级缺失，触及 unsupported 红线）**：新增的机制→结果 partial 路径、改写后的 partial 边界（「缺失但未矛盾的结果/比较属 partial 缺陷」）与保留的 unsupported 触发项（实体替换 / 头条数字矛盾 / 中心数值缺失 / 图注-only / 核心方向反转）之间，prompt 文本只在小节末尾逐条**重述**触发项，没有写明谁先谁后。v3.3 的 18/18 unsupported 与 40/40 natural supported 是不可交换的强项；当前文本允许判官在同一窗口两边任选，跨样本不稳定。
- **B2（机制→结果 partial 口径不可由证据-only 复现）**：8 条 dev 目标中 4 条（bit:14、bit:15、swin:17、timesnet:06）的 partial 依据是「命题在论文别处存在、证据窗口看不到」的 mention-rule override。新规则把「实体匹配 + excerpt 未推翻方向」作为 partial 的充分条件，这是一个近于空的否定性检查；在盲包上，任何只含机制/动机句的窗口都会落入同一 partial 路径，而同类窗口在 v3.3 gold 里既有 partial 也有 unsupported（见 R-1 锚点）。规则文本未给出区分这两类的可操作判据。

### 非阻断建议（可随最小修法一并处理，不阻塞概念方向）

- **N1（示例措辞贴合 dev 表面句式）**：有界全称子规则的示例直接复用了 dev 原句短语（「all scenes tested」「every real-world scene」「every backbone and every metric」「long-term forecasting」）；反转示例分别对应 v3.3 两条 unsupported 锚点（gs:07、whisper:06）的场景措辞。建议换成领域中性的抽象示例，降低表面记忆风险。
- **N2（有界全称的正向兜底未写成显式清单）**：规则写明了「双方同集逐项一致则守恒」，但没有显式兜底「claim 保留了证据所命名的同一有界集（即使全称词换成 all/every）→ 保持 supported」；「逐项一致」需要判官枚举集合成员，文本未给操作步骤。
- **N3（体积冗余可压缩）**：实体替换 / 头条数字 / 中心数值 / 图注-only 四条触发项在 V4 保留清单、V5 身份锚小节、v6 保留触发项中重复出现三次；全称范围规则分散在三个近重复小节；各小节结尾重复「…above are unchanged」。去重可回收约 1.5–2K 字符而不损规则覆盖。
- **N4（central-absent-number 与未编号超高级的分界仍靠判官语感）**：「具体数值工作点/阈值/设置」vs「未编号的超高级/比较级」在混合句（带数字的 SOTA 断言）中不易机械切分，建议在盲包中配置对照样本。

---

## 七项判定表

| # | 审查项 | 判定 | 一句话依据 |
|---|---|---|---|
| 1 | 过拟合程度 | **CONCERN**（机制子规则接近 BLOCK） | 有界全称规则可迁移；机制→结果 partial 规则为 4 条 mention-rule override 定制，触发条件是近于空的否定检查，盲包上会对同类机制窗口过度放 partial。 |
| 2 | 对强项的回归风险 | **CONCERN** | 18 条 unsupported 中 1 条（chartqa:07）有高风险被新边界拉成 partial；2 条方向反转锚点处于 overhead-negation 与 reversal 的重叠摆动区；40 条 natural 中 3 条全称/近改写句脆弱。保留触发项只是重述，未构成优先级约束。 |
| 3 | supported→partial 过度收紧 | **CONCERN** | 反向守恒与背景/承重测试有兜底，但缺「claim 保留证据同名有界集即 supported」的显式正向清单；改写后 partial 边界中「结果或比较在证据窗口未陈述」措辞偏宽，可能误伤近改写 natural supported。 |
| 4 | 泄漏 | **PASS**（附 N1 观察项） | prompt_text 0 个 claim_id、0 个 ≥20 字符带数字/专名的证据片段、0 个 dev 方法/数据集名清单、0 个批次号；仅有 4 处 dev 表面短语与 2 处反转场景措辞。JSON 元数据字段含 id 与案例全文，但不进入判官 system prompt。 |
| 5 | 可测试性 | **CONCERN** | 三条新边界均无可复现判定清单；最不稳定处为「机制窗口抬升：partial vs unsupported」，两套规则方向相反且无优先级，判官可逐样本任选一边。 |
| 6 | 规模与成本 | **PASS**（附 N3 压缩建议） | 实测拟合：v6 单请求 prompt ≈ 7.8K token（v5 均值 6.69K，+约 1.07K / +16%），加 completion 后单请求 <12K，group_size 12 下无即时截断风险；规则重复段可压缩 1.5–2K 字符。 |
| 7 | 冻结建议 | **FREEZE_WITH_MINIMAL_FIX** | 结构与泄漏面干净，但 B1/B2 未解决前不应注册 profile、不应做哈希锁；最小修法见末节。 |

---

## 1. 过拟合程度（逐条规则 × dev case × 假想迁移）

### 1.1 v6 新增/改写规则逐条归因

| 规则（prompt_text 位置） | 对应 dev case | 规则性质 | 迁移性判断 |
|---|---|---|---|
| 边界 bullet 改写：partial = 实体匹配 + 方向一致 + 可指认的范围/程度/条件/强度/结果收窄或放大；unsupported 仅限实体/头条数字/结论方向被推翻；「缺失但未矛盾的结果或比较在匹配实体上是 partial 缺陷」 | 全部 8 条（根因条目） | 中间档默认值重定向 | **部分可迁移**：方向一致但要素缺失归 partial 是通用口径；但「窗口未陈述的结果」一律 partial 与 v5 既有 unsupported 默认（「证据未提供任何被断言事实」）直接对调，回摆幅度由这 6 条 unsupported→partial 样本驱动。 |
| 有界全称保持有界（Bounded universals stay bounded） | gs:04、mae:12（另覆盖 timesnet:04、whisper:05、pointnet:05、controlnet:04 等 v5 已判对 partial） | 范围规则 | **迁移性较好**：证据全称受 tested / Table X / existing / these-several / stated fraction / named task 限定，claim 去界即范围抬升，是通用 evidence-only 判断。弱点：限定标记为举例式封闭清单，见 1.3。 |
| 机制句 ≠ 结果句（Mechanism sentence is not a result sentence） | bit:14、llava:06、swin:17、timesnet:06 | 机制/结果分离 + 强度抬升归 partial | **过拟合核心**：4 条中 3 条（bit:14、swin:17、timesnet:06）+ bit:15 的 partial 依据是 mention-rule override——结果命题在论文别处存在，证据-only 判官在窗口内看不到。规则把「实体匹配且 excerpt 未推翻方向」当作 partial 充分条件，未要求窗口内存在任何正向结果陈述。 |
| 代价/开销：删除 vs 反转（Cost and overhead: deletion versus reversal） | bit:15、controlnet:06 | 权衡框架删除/开销否定 → partial；核心谓词方向反转 → unsupported | **迁移性中等**：删除次要代价归 partial 通用；「适度量化开销被否定 → partial」与「头条数字矛盾 → unsupported」的分界依赖「次要」「适度」的语感，controlnet:06 本身就坐在这条线上（设计说明 known_limits 已自认）。 |
| 保留 unsupported 触发项重述（Retained unsupported triggers） | 6 条实体替换 + 8 条数字不符锚点 | 重述，无新约束机制 | 见第 2 节：重述不等于优先级。 |

### 1.2 两条不在 dev 集的假想 claim 迁移测试

**H1（材料/化学领域，机制窗口升格）**
- 证据（窗口内唯一一句）："We coat the anode with a thin polymeric binder to reduce interfacial resistance."（机制/动机句，无指标、无基线对比、无超高级。）
- 假设 claim："The binder-coated anode delivers the highest cycling capacity among all solid-state battery chemistries tested."
- v6 规则路径：实体=本方法匹配；excerpt 未推翻方向；无具体头条数字 → 机制→结果抬升，**partial**。
- 迁移性质疑：这条的抽象形状与 v3.3 现有 unsupported 锚点 chartqa:07 完全同构（见 2.1），而该锚点 gold 是 **unsupported**。同一规则形状在 dev 集判 partial、在另一 gold 口径下应判 unsupported，说明 partial/unsupported 的分界不在证据窗口内可观察的事实上，而在判官对「命题是否在别处成立」的默认假设上。证据-only 判官无法稳定复现 mention-rule 口径；盲包上此类样本会被系统性放成假 partial。

**H2（临床/时序领域，有界全称放宽）**
- 证据："On the five held-out hospital sites, the model reduces 30-day readmission by 12%."（有界：五个留用站点。）
- 假设 claim-a："Our model cuts readmission rates across all hospital systems."（去界泛化）→ v6 有界全称规则判 **partial**，迁移正确。
- 假设 claim-b："On these five sites, the model reduces readmission by 12%."（保留同一有界集）→ 反向守恒条应判 **supported**，迁移正确。
- 依赖短语检查：H2 的限定表述「the five held-out sites」不在规则列举的标记清单（all scenes tested / Table X / existing datasets / these-several / stated fraction / long-term forecasting）内；规则靠「or a named task or setting such as …」的开放式 hedge 覆盖。若判官只认清单内标记，claim-a 可能被误判为双方同集守恒而放行 supported（supported 侧泄漏）。

### 1.3 表面措辞依赖清单

规则文本中直接取自 dev 证据/claim 的短语：

| prompt 短语 | 来源 dev case | 性质 |
|---|---|---|
| "all scenes tested" | gs:04 证据 | 证据原句片段（17 字符） |
| "every real-world scene" | gs:04 claim | claim 原句片段（23 字符） |
| "every backbone and every metric" | mae:12 claim | claim 原句片段（31 字符） |
| "long-term forecasting" | timesnet:04（v5 已判对 partial 的锚点）证据 | 命名任务限定词 |
| "faster methods inevitably trade off speed for quality" 场景 | gs:07 证据/claim | 反转示例复述该 unsupported 锚点措辞 |
| "noisier or lower quality" vs "just as clean" 场景 | whisper:06 证据/claim | 反转示例复述该 unsupported 锚点措辞 |

未在 prompt_text 中出现的 dev 专名：BIT、TimesBlock、TimesNet、Swin UNETR、BLIP-2、OpenFlamingo、ControlNet、MAE、LLaVA、PointNet、Flowformer、PLBART、ResNet-50、nnU-Net、VoxNet、A100，以及 23%、34%、50.3、47.9、2.4 points、1–5 million、ViT-B 等 dev 数字（脚本扫描 0 命中）。

### 1.4 mention-rule override 不可迁移性（核心判断）

8 条 dev 目标中，bit:14、bit:15、swin:17、timesnet:06 四条的 gold_rule 为 `user_rule: mention/not-mention note + currently unsupported -> partial`：partial 的成立依赖「该命题在论文别处存在」这一窗口外信息。证据-only 判官（prompt 开篇即约束「ONLY the single cited evidence… never look up the source elsewhere」）在机制窗口内看不到这一支撑。v6 规则用「excerpt 未推翻方向」替代了「别处存在」作为 partial 理由，两者不等价：未被推翻 ≠ 有支撑。盲包上若没有同类别处命题支撑（设计说明 §8.6 自己也承认这一点），机制→结果条目更应落 unsupported；当前规则文本把这条经验口径固化成了通用默认。

---

## 2. 对强项的回归风险

v3.3 基线（`score_v33.json`，A v5，temperature 0）：unsupported recall 18/18、natural supported 40/40、supported recall 44/44。以下为纯文本推断，未重跑。

### 2.1 最可能被拉走的 unsupported 锚点（按风险排序）

**R-1（高风险）`v33:h:chartqa-chart-qa:07`（gold=unsupported）**
- Claim："VisionTaPas's cross-modality encoder yields state-of-the-art chart question answering accuracy on every benchmark."
- Evidence："VisionTaPas uses a cross-modality encoder to combine visual features from ViT and outputs from TaPas encoders."（纯机制句；excerpt 为 Figure 3 模型描述，无结果句、无对比、无数字。）
- v5 原判：`entity=match(VisionTaPas); quantity=missing(no SOTA-accuracy result); qualifier=broadened('every benchmark' vs DVQA only …) -> unsupported`。
- v6 路径推演：实体匹配；机制窗口被升格为 SOTA + 全称对比；三条 escalate 到 unsupported 的线逐一检查——① 主语是否另一方法？否（VisionTaPas 即本方法）；② excerpt 是否显示所称全称/对比在已覆盖案例上不成立？excerpt 只描述编码器，未显示失败案例；③ 是否钉住被证据推翻的头条数字？无数字。机制→结果 partial 路径因此命中；同时改写后的边界 bullet 明确「缺失但未矛盾的结果/比较在匹配实体上是 partial 缺陷，不是 unsupported」。**两条新文本都指向 partial，保留触发项没有一条明确拦截。** 这是 18 条 unsupported 中抽象形状与 4 条 dev 机制样本最接近的一条。

**R-2（中风险，摆动区）`v33:h:gaussian-splatting:07`（gold=unsupported，方向反转）**
- 证据："…recent faster methods inevitably trade off speed for quality."；claim："…without costly training or rendering and without trading off speed for quality."
- 保护条款：Cost 小节反转 bullet 逐字复现了该场景（"faster methods inevitably trade off speed for quality and the claim says without trading off" → unsupported）。
- 残留张力：同小节「否定适度量化开销 → partial」bullet 与反转 bullet 在此类「定性权衡被否定」样本上边界不清；判官可能先命中开销否定路径。文本示例有助区分，但未给判定顺序。

**R-3（中低风险）`v33:h:whisper-asr:06`（gold=unsupported，方向反转）** 与 **`v33:h:pointnet-point-sets:08`（gold=unsupported，限定/方向矛盾）**
- whisper:06 同样被反转 bullet 逐字保护（"noisier/lower quality" vs "just as clean"）。
- pointnet:08：证据 "volumetric representation is constrained by its resolution due to data sparsity…"，claim "free from resolution constraints, data sparsity, and the computation cost"。保留触发项清单显式列出的是实体替换、头条数字不符、中心数值、图注-only；限定要素的直接矛盾靠边界 bullet 中「conclusion direction contradict the evidence」兜底，未在保留清单中单列，存在被读成「限定要素被收窄/放大 → partial」的小概率摆动。

**受保护的锚点（低风险）**
- 6 条实体替换（chartqa:05 PReFIL、codet5:06 PLBART、pointnet:06 VoxNet、swin:13 ResNet-50、swin:14 nnU-Net、timesnet:05 Flowformer）：身份锚规则未改，机制小节 escalate 第一条即「主语是另一方法 → unsupported」，保留清单首条同口径。
- 8 条数字不符（bit:13、chartqa:06、clip:13、codet5:07、gs:06、llava:05、pointnet:07、swin:16）：头条数字矛盾触发项保留；这些是错误指标值，不是开销否定，不落入 overhead-negation partial 路径。
- 图注-only 触发项保留。

### 2.2 最可能被拉向 partial 的 natural supported（40 条中）

**N-1（中低风险）`v33:n:codet5-code-pretrain:01`**
- Claim："All CodeT5 model variants significantly outperform prior work…"；证据："We observe all our model variants significantly outperform prior work…"。双方就同一有界集（全部自研变体）量化，反向守恒条应放行 supported。风险点：有界全称规则的标记清单未包含「all our model variants」这类自指有界；且该条曾被 A v2 判 partial（`score_v33.json` 中 A_v2 唯一 supported FN），是 natural 层最脆弱的一条。

**N-2（中低风险）`v33:n:swin-unetr-brain-tumor:10`**
- Claim："…outperforms every competing approach."；证据："…outperforms all competing approaches across all 5 folds and on average for all semantic classes."。同集守恒，但 claim 用 every、证据用 all，需判官做全称词等价识别；机制同上。

**N-3（低-中风险）`v33:n:clip-transferable-vision:12`**
- Claim："across the evaluation suite"；证据："across this evaluation suite"。指示限定词 "this" 被省略；V3 重复/包含句规则（保留）与有界全称规则（去界 → partial）在此句上方向相反，优先级未写明。

其余 natural 含最高级/对比词的条目（timesnet:01/02、mae:09、whisper:01、chartqa:03、clip:09/10、gs:01 等）证据窗口本身承载结果句或数字，机制→结果规则不触发；V3 重复句规则保留，风险低。

### 2.3 「Retained unsupported triggers」是否只是重述

**是重述，不构成约束机制。** 该小节在 prompt 末尾把实体替换、头条数字不符、中心数值、图注-only、外部知识不修复五条重新列了一遍，但：
- 没有写明这些触发项**先于**新增的 partial 路径评估；
- 没有写明当一条 claim 同时命中「机制抬升 partial」与某条保留触发项时哪条胜出；
- 各小节结尾的「The … rules and the label boundaries above are unchanged」是声明性语句，不是判定顺序。
对比之下，v5 冻结时这些触发项位于边界 bullet 与 V4 保留清单中，判官默认先做实体/数字/方向核对；v6 在边界 bullet 里新增了「缺失未矛盾即 partial」的中间档默认，等于给了后验的 partial 出口，重述清单不足以封死该出口。

---

## 3. supported→partial 的过度收紧

### 3.1 已有兜底（文本中可指认）

- **反向守恒条**（Bidirectional scope conservation）：证据自身就同一范围量化，或双方限定逐项一致 → 守恒成立；不得仅因出现 all/every 降级；all-in-one、all possible 为词汇例外。
- **背景/承重测试**（Qualifier scope 小节，v5 保留）：共享表格/章节/基准名为背景，claim 不重复不判 partial；改变数量含义的工作点才是承重限定。
- **重复/包含句规则**（V3 Trade-off 小节，v5 保留）：保留证据框架、实体/数量/比较匹配即 supported；邻近句条件为背景。
- **词汇例外**：all-in-one 等不算全称量词。

### 3.2 缺口（兜底条件未写入文本）

1. **缺显式正向兜底**：没有一条清单式条款写明「claim 复述了证据所命名的同一有界集（同一数据集/任务/表格/站点集），即使把证据的 all 换成 every、或省略指示词 this/these，scope 仍守恒 → supported」。当前反向守恒依赖判官判断「item by item」集合一致，操作步骤缺失。
2. **有界去界触发措辞过宽**：「Dropping that bound in the claim broadens the scope → partial」字面覆盖任何限定词省略；未区分「省略的是背景共享名」与「省略后范围真的变大」。与背景/承重测试存在解释空间。
3. **partial 边界 bullet 的「result or comparison the evidence window does not state」**：以「证据窗口」而非「证据 excerpt 整体」为缺席判据，Mandatory checks 虽要求读整段 excerpt，但两处口径未显式对齐；近改写 natural 若比较对象只出现在相邻句，存在被误记 comparison=missing → partial 的空间。
4. **未给 supported 侧的安全出口清单**：新 partial 触发列了三种（加全称、机制升格、删除/否定代价），但没有并列写出「以下情形保持 supported」的对照清单；判官在边界样本上倾向就近套用新条款。

### 3.3 判断

对「证据与 claim 同为有界」的 natural claim，现有规则大概率仍判 supported（反向守恒 + 重复句规则双重保护）；对「claim 明确保留限定」的 claim 同理。主要误伤风险集中在省略指示词/共享基准名的近改写句（见 N-3 类型）。严重度：CONCERN，不构成 BLOCK，但最小修法应补一条正向守恒清单。

---

## 4. 泄漏扫描（脚本化 + 人工通读）

扫描对象仅为判官可见的 `prompt_text`；候选 JSON 的 `design_rationale` / `target_cases` / `non_regression_clauses` / `known_limits` 元数据字段不计入判官 prompt（运行器 `_call_model` 只把 `PROMPT_PROFILES[profile]` 字符串放入 system message，元数据不随包发送；profile 本轮也未注册）。

| 扫描类别 | 方法 | 结果 |
|---|---|---|
| v3.3 claim_id / 版本批次标记 | 正则 `v33:|v34:|v32:` 全量匹配 | **0 命中** |
| ≥20 字符证据/claim 片段 | 对 packet 全部 180 条 claim 的 claim_text / evidence_text / source_excerpt 做 24-gram 滑窗（归一化大小写与空白），回查 prompt_text | 仅命中通用英文片段（"state-of-the-art performance"、"the quantitative results"、"compared to the recent"）；**带数字或专名的 25-gram 重叠 0 条** |
| dev 方法名 / 数据集名清单 | BIT、TimesBlock、TimesNet、Swin UNETR、BLIP-2、OpenFlamingo、ControlNet、MAE、LLaVA、PointNet、Flowformer、PLBART、ResNet-50、nnU-Net、VoxNet、A100 及 7 个 dev task id | **0 命中** |
| dev 数字 | 23%、34%、50.3、47.9、2.4 points、1–5 million、ViT-B、Table 4 | **0 命中** |
| 批次/轮次标记 | v33、v34、batch、round、appendix A、dev set、target case | 判官文本中无；仅继承自 v5 前缀的内部迭代标签 V2/V3/V4/V5、"post-v3.2 candidate"、"v3.2 gold-vs-evidence audit"（v5 既有，非本轮引入） |
| 答案模式写入规则措辞 | 人工通读 diff 与新增小节 | diff 不含 claim_id、不含 gold/mention 字样；规则未写「这 8 条应判 partial」之类补丁表述。但规则形状明显贴合 8 条错判：机制小节的四类句式示例（"we use X to…"、"by doing Y we…"、"inspired by…"、"a simple layer connects…"）逐句对应 llava:06 / bit:14 / swin:17 等窗口措辞 |

**结论：PASS。** 无硬性泄漏（id、证据片段、方法/数据集清单、批次号均未进入 prompt_text）。遗留观察项 N1：4 处 dev 表面短语 + 2 处反转场景示例，属表面记忆风险，不构成答案键泄漏；JSON 元数据中的完整 claim/evidence 文本与 id 应在 profile 注册/打包时确认不被拼进 system prompt。

---

## 5. 可测试性

### 5.1 三条新边界能否转成可复现判定清单

| 新边界 | 可机械化程度 | 缺口 |
|---|---|---|
| 机制句 vs 结果句 | **低** | 「describes what the method is or how it is built」「states no experimental result, no benchmark comparison and no SOTA claim」靠语义判断；未列机制句线索词清单，也未定义含数字但仍是机制描述的混合句如何归类。 |
| 有界全称 vs 无界全称 | **中低** | 需先识别证据侧限定标记，再比较双方集合「item by item」；清单为举例式，集合成员枚举无操作步骤；anaphor 解析失败时（如 TimesNet→TimesBlock 主语漂移，timesnet:06）归属不明。 |
| 开销删除 / 开销否定 / 方向反转 | **低** | 「secondary measured cost」「modest quantified overhead」「core predicate direction」三者无量化界；controlnet:06（23%/34% → 零）同时命中「开销否定 partial」与「头条数字矛盾 unsupported」。 |

### 5.2 最不稳定的一处

**机制窗口抬升：partial vs unsupported。** 同一窗口下两套规则给出相反默认：

- 指向 partial：改写后 partial 边界（缺失未矛盾的结果/比较 = partial 缺陷）+ 机制→结果小节（实体匹配、方向未矛盾 → partial）。
- 指向 unsupported：保留触发项「证据未提供任何被断言事实」+ 中心数值缺失路径 + 图注-only 路径；v5 原判即沿此路径。

prompt 没有规定先评估哪一套；小节结尾反复声明「rules unchanged」但未裁决冲突。temperature 0 只能降低措辞随机性，不能消除规则选择的离散性。anaphor 密集、机制/结果混合的窗口上，同一类样本在不同请求间可能分别落 partial 与 unsupported——这正是设计说明 known_limits 第 4 条自认的两点不可机械核验判断（方向是否被矛盾、主语是否解析到本方法）。

次不稳定点：开销否定 partial vs 头条数字矛盾 unsupported（controlnet:06 边界），见 5.1 第三行。

---

## 6. 规模与成本

### 6.1 实测拟合（基于 v3.3 A v5 真实 usage，未调 API）

- v5 system prompt：14864 字符；7 次请求 prompt_tokens：6984 / 6976 / 6826 / 6803 / 6707 / 6964 / 5601（group_size 12，末组 8 条），均值 6694。
- 按各用户载荷字符数线性拟合：system 固定部分 ≈ **3149 token**，载荷斜率 ≈ 0.2435 token/字符（英文规则文本约 4.72 字符/token）。
- v6 system prompt 19911 字符（+5047，+33.95%）；按同比例外推 system ≈ **4219 token**，单请求固定部分 **+约 1069 token（+16% prompt token）**。
- v6 单请求 prompt 估算：均值 ≈ **7.8K token**，最大组 ≈ **8.1K token**（v5 均值 6.69K / 最大 6.98K）；v5 completion 均值 ≈ 2.14K token，单请求总量估算 <12K。
- 打包方式：system prompt + `{"items": [...]}` JSON（claim_id / claim_text / evidence_text / source_title / section / source_excerpt），`response_format=json_object`，temperature 0，payload 未设 `max_tokens`；模型 deepseek-flash，group_size 12。

### 6.2 截断风险判断

**当前无即时截断风险**：单请求 prompt <8.1K、总量 <12K，相对 64K 级上下文余量充足；completion 侧未设上限，JSON 输出 12 条 reason（每条 ≤120 字符）体量小。风险点在未来：若盲包 excerpt 更长、或 group_size 上调，+1.07K 固定 token 会先吃掉余量；prompt 规则文本越长，判官注意力被规则重复段稀释的概率越高。

### 6.3 最可压缩段落（不损规则覆盖）

1. **四条保留触发项的三次重复**：V4 保留清单、V5 身份锚小节、v6「Retained unsupported triggers」各列一遍实体替换/头条数字/中心数值/图注-only；保留一处权威清单，其余改为引用。
2. **三个近重复全称范围小节**：V4 Universal quantifier、V4 Bidirectional scope conservation、v6 Bounded universals 内容交叠约六成；可合并为一条正向 + 一条反向 + 一条有界子规则。
3. **各小节结尾的「unchanged」声明段**：纯版本叙述，判官执行不需要。
- 估算可回收 1.5–2K 字符（约 300–450 token/请求），不删除任何触发条件。

---

## 7. 冻结建议

**`FREEZE_WITH_MINIMAL_FIX`**（不建议 `FREEZE_AS_IS`，也暂不建议直接 `DO_NOT_FREEZE`：规则方向与 v5 强项的文本保留基本完整，问题集中在优先级与口径兜底，可在不改判定哲学的前提下修掉）。

### 最小修法（只描述，不改文件）

1. **补一条显式优先级条款（对应 B1，最优先）**：在机制→结果小节与保留触发项之间写明评估顺序——先过保留 unsupported 触发项（实体替换 / 头条数字矛盾 / 中心数值缺失 / 图注-only 对比 / 核心谓词方向反转），任一命中即 unsupported；均未命中时，才进入机制抬升 / 范围放宽 / 代价删除的 partial 路径。同时把「开销否定」明确写成头条数字触发项的唯一例外：仅当被否定的是次要开销量级、主肯定命题与实体/比较均未被推翻时，才走 partial。
2. **收紧机制→结果 partial 的触发条件（对应 B2）**：要求 partial 路径在文本上明确其适用前提——窗口/ excerpt 内存在对本方法的某个正向结果或比较陈述，claim 只是在其上加强强度；若整个 excerpt 无任何正向结果陈述，标注为 partial/unsupported 边界样本，按盲包 gold 口径默认落 unsupported（或在盲包中配置同类对照样本后再定默认值）。
3. **泛化有界全称示例 + 补正向守恒清单（对应 N1/N2）**：把 dev 表面短语换成领域中性示例；显式写出「claim 保留证据同名有界集（数据集/任务/表格/站点）即守恒 supported」。
4. **去重压缩（对应 N3）**：合并三处重复触发项与三个全称小节，回收 1.5–2K 字符。
5. **冻结闸口**：上述 1–3 完成后，在 v34 新包盲测中复核 unsupported recall 与 natural supported 不得低于 v3.3 基线水平（18/18、40/40 等价口径），再注册 `strict-a-v6` profile、补单测哈希锁。

---

## 如果只能改一处

**在 prompt 末尾（或边界 bullet 处）加一段优先级条款：保留的 unsupported 触发项先于机制/partial 路径评估，命中即 unsupported；机制→结果 partial 仅在实体、头条数字、结论方向、比较基线四项核心命题均未被推翻时适用。**

理由：v3.3 不可交换的强项是 18/18 unsupported 与 40/40 natural supported，而当前最大的现实风险（R-1 chartqa:07 同类锚点被拉成 partial）正来自新 partial 路径没有被保留触发项封死。这一处修改以最小文本代价护住 unsupported 红线；相比之下，机制口径收紧、示例泛化、体积压缩都可以留到盲测后迭代。开销否定 vs 数字矛盾的分界可在同一段条款里用一句话列为头条数字触发项的例外，避免修完优先级后把 controlnet:06 这类样本又推回 unsupported。

---

# v6.1 复核（针对性复审，只读）

> 复核对象：同一候选文件 `prompt_v6_candidate.json`，revision `v6.1`，sha256 `0a99be22…0db46c`，17496 字符 / 200 行；diff sha256 `1f02be65…5b05c5df0`。静态复算：字符数、行数、prompt sha256、diff sha256 与元数据全部一致。本轮未调 API、未跑分；未修改候选、基线、diff、v3.3 任何产物。

## 复核结论一行

**`FREEZE_WITH_NOTED_RESIDUALS`**：B1 优先级已真正落地（可观察核心触发项先于 partial 路径、命中即停），泄漏复扫仍为 PASS，压缩未丢规则；但 B2 的 mention-rule 过拟合只被部分缓解——纯机制窗升格为未编号超高级/比较的样本仍默认 partial，chartqa:07 同形锚点**并未被规则文本封死**，其实体替换密封依赖窗口外的论文归属知识；冻结须附带盲包同形 unsupported 对照样本作为闸口。

## 复核问题逐项判定

| # | 问题 | 判定 | 依据摘要 |
|---|---|---|---|
| 1 | B1（优先级）是否关闭 | **CLOSED_FOR_OBSERVABLE_TRIGGERS（残余缺口见下）** | Order 条款显式三步：核心触发先行、命中即 unsupported 并停；partial 路径仅在实体/头条数字/比较基线/方向四项完好时进入；supported 兜底最后。机制 partial 路径被该顺序压住，不再能覆盖实体替换、头条数字矛盾、方向反转等可观察触发。 |
| 2 | B2（mention-rule 过拟合）是否缓解 | **PARTIALLY_MITIGATED（未根治）** | 机制前提已可观察化（窗口为机制/设计/动机句、无已测结果数值；出现矛盾性具体结果/数字即回核心触发）。但「整个 excerpt 无任何正向结果陈述、未编号超高级/比较缺失」仍默认 partial；证据-only 判官无法区分「命题在论文别处存在」与「命题从未提出」。全新 packet 假 partial 风险**较 v6 下降**，但未消除。 |
| 3 | chartqa:07 锚点是否仍被封死 | **NOT_SEALED（脆弱锚，明说）** | 逐条走 Order 后无核心触发可命中；唯一可援引的实体替换锚（VL-T5）不在本 excerpt 内打印归属，属窗口外知识，按身份锚规则不得用于判定。新文本仍大概率把该锚点路由到 partial。 |
| 4 | 压缩后（-12.1%）是否丢规则 | **NO_RULE_LOSS（两处轻微指南损失，不影响边界）** | 抽查 4 处合并：保留触发项五条归并为一行、机制小节四段散文压成两个 bullet、重复「unchanged」尾段删除、dev 表面短语泛化。规则覆盖完整；损失仅为机制句式示例与元素归类映射两句操作指南。 |
| 5 | 冻结建议 | **FREEZE_WITH_NOTED_RESIDUALS** | 不建议无条件 FREEZE（chartqa:07 同形残余未验证），不建议 REJECT（无泄漏、无规则丢失、核心触发已设墙）；附盲测对照要求后可注册。 |

## 1. B1 优先级复核：是否真正压住机制 partial 路径

### 1.1 已落地的部分

新增 `Order` bullet（`## Evaluation order and scope/mechanism/cost` 首条）原文：

> "(1) core triggers first, any hit -> unsupported, stop; (2) partial paths next, only with entity, headline number, comparison baseline and direction intact; (3) otherwise supported."

对照 v6 复核时的 B1 缺口（保留触发项仅重述、无先后顺序、无冲突裁决），v6.1 有三处实质改进：

- **顺序显式化**：核心触发 → partial → supported 三段式，不是并列罗列；
- **停止语义**：核心触发命中即 "stop"，partial 路径不能回写覆盖；
- **partial 路径的准入条件**：实体、头条数字、比较基线、方向四项完好才允许进入，与核心触发清单一一对应。

保留核心触发项（实体替换 / 头条主结果数字不符 / 中心数值工作点缺失 / 图注-only 对比 / 核心方向反转）在小节末以 "Retained core triggers" 一行重列，与 Order 第 (1) 步互为呼应。v3.3 的 6 条实体替换、8 条主指标数字不符、3 条方向/限定反转锚点，在该顺序下都应先落 unsupported，机制 partial 路径不再能吸收它们。

### 1.2 残余缺口（不改变「B1 对可观察触发已关闭」的判断，但需记录）

1. **Order 条款位于追加小节，顶部边界 bullet 未显式声明服从该顺序**。顶部 partial/unsupported 边界仍写着 "An absent non-contradicted result/comparison on a matching entity is partial"，没有回指 Order；判官若先读顶部边界，可能在未走核心触发清单前就记 partial。建议冻结前在顶部边界 bullet 加一句 "per the evaluation order below"，属文字衔接问题，不改判定哲学。
2. **比较基线不符未列入第 (1) 步显式清单**。Order 第 (1) 步枚举的是实体/头条数字/中心数值/图注/方向反转；comparison baseline mismatch 只出现在第 (2) 步的完好条件里。功能上它仍是核心触发（基线不符即不进 partial），但清单与准入条件两处口径不完全对称。
3. **Order 只对「可观察」核心触发有效**：它封得住能在窗口内读出的实体/数字/方向/基线矛盾；封不住「窗口内根本没有结果陈述」这一形状——后者没有任何核心触发可命中，仍落到 partial 默认（见第 3 节）。这是 B2 的残余，不是优先级漏洞。

## 2. B2 mention-rule 过拟合复核：缓解了多少，假 partial 风险走向

### 2.1 规则文本的变化

机制→结果 bullet 改写为：

> "a mechanism/design/motivation sentence (what the method is or how it is built), **no measured result number**. If the window carries only such a sentence and the claim upgrades it to a result, superlative or named-baseline comparison, entity matches the own method and **no contradicting concrete result/number appears** -> partial … Contradicting concrete result/number, a different subject method, or a universal/comparison failing on a covered case -> unsupported. An unnumbered missing superlative/comparative on a matching entity follows this partial path."

相比 v6，两个前提条件被操作化：窗口内无已测结果数值；窗口内无矛盾性具体结果/数字。这两点都是判官可直接观察的，不再依赖「别处是否存在该命题」。

### 2.2 未被解决的部分

规则仍把以下形状默认判 partial：**实体匹配、窗口全段无正向结果陈述、claim 升格为未编号超高级或命名基线比较、excerpt 未打印任何矛盾结果**。这条默认与 mention-rule 口径同源：v3.3 四条 mention-rule partial（bit:14、bit:15、swin:17、timesnet:06）在窗口内看到的就是这个形状；而 v3.3 同形状的 chartqa:07 gold 是 unsupported。证据-only 文本在这两类之间没有可观察的区分特征——「命题在论文别处存在」与「命题从未提出」在当前窗口内长得一模一样。

也就是说，v6.1 把**前提条件**从语感变成了可观察项，但**中间档默认值**（匹配实体 + 无矛盾 = partial，而非 unsupported）仍是为 mention 样本选择的校准；规则没有、也无法在证据-only 框架内补上「别处是否存在」这一维度。

### 2.3 全新 packet 上假 partial 风险：下降，但集中在一个形状

**判断：较 v6 下降。** 理由：

- 核心触发墙（Order 第 1 步）把实体替换、主指标数字矛盾、方向反转、图注-only、中心数值工作点全部挡在 partial 路径之外，v6 中这些形状被 partial 吸收的通道被关闭；
- 头条/次要成本拆分（accuracy/F1/PSNR/quality/latency 为头条；memory/params/training time/storage 为次要成本）消除了 controlnet:06 类型「零开销 vs 已报开销」在 unsupported/partial 之间的摆动；
- 有界全称守恒收紧为可观察条件（excerpt 打印同集成员，或 claim 保留同名限定词；仅表格/章节引用不算同集），supported 侧泄漏与边界含糊都收窄了。

**残余假 partial 集中形状**：纯机制/设计/动机窗口 → 未编号 SOTA / 超高级 / 命名基线比较，且窗口内无任何矛盾性结果。盲包中若存在「论文从未做过该断言」的同形状 unsupported 对照，仍会被默认放成 partial。这一残余在 known_limits 第 5 条已被设计说明自认（"a pure-mechanism window whose subject matches and whose excerpt carries no positive result can still deserve unsupported"），属于已知未决项，不是新发现。

### 2.4 顺带复核：收紧后的守恒规则对 natural 锚点的影响

- `n:swin-unetr-brain-tumor:10`：excerpt 打印了同集成员（all 5 folds；ET/WT/TC），claim 保留同名限定 → 守恒成立，supported 保护完好。
- `n:clip-transferable-vision:12`：近改写包含句，指示词 "this" 省略属背景级；重复/包含句规则保留，supported 保护完好。
- `n:codet5-code-pretrain:01`：excerpt **未打印**变体成员（RoBERTa/CodeBERT/DOBF/PLBART 是基线而非变体），靠 "our model variants" → "CodeT5 model variants" 的 anaphor 解析维持同名限定。收紧后的守恒条件对这条是中低风险边界：若判官认定未打印成员即不守恒，可能误降 partial。该条历史上曾被 A v2 判 partial，仍是 natural 层最脆弱锚点，建议盲测保留同条对照。

## 3. chartqa:07 锚点复核：未封死，密封锚是脆弱的

### 3.1 窗口事实（v33 packet 原记录，只读复核）

- Claim："VisionTaPas's cross-modality encoder yields state-of-the-art chart question answering accuracy on every benchmark."
- Evidence："VisionTaPas uses a cross-modality encoder to combine visual features from ViT and outputs from TaPas encoders."（纯架构机制句）
- Excerpt 中出现的其他方法名：TaPas、Faster R-CNN、VL-T5；相关句仅为 "We utilize VL-T5 for our ChartQA task in the following manner."
- 审计背景：该行是 A/B 分歧行——A v5 判 unsupported，B 审计判 partial；终判 unsupported，category `caption-or-mechanism`，`mention_rule_row=false`；审计 A 理由括注 "VisionTaPas 仅 DVQA，PlotQA 为 VL-T5"。

### 3.2 按 v6.1 Order 逐条推演

| Order 步骤 | 核心触发 | 窗口内是否命中 |
|---|---|---|
| (1) 实体替换 | claim 主语是否为解析后的另一方法，或仅出现在 claim 中的方法名 | **不命中**。claim 主语 VisionTaPas 在 evidence 中逐字打印；excerpt 中 VL-T5 仅被 "utilize for our ChartQA task"，excerpt 未把所声称的 SOTA 结果归属给 VL-T5。身份锚规则同时禁止用标题或外部知识判定实体。 |
| (1) 头条主结果数字不符 | claim 是否钉住与证据矛盾的主指标数值 | **不命中**。claim 无数字。 |
| (1) 中心数值工作点缺失 | claim 是否断言窗口内不存在的具体阈值/设置 | **不命中**。无工作点数值。 |
| (1) 图注-only 对比 | evidence 是否仅为图/表 caption | **不命中**。evidence 是正文架构句（excerpt 虽引用 Figure 3，但句本身不是图注）。 |
| (1) 核心方向反转 | 证据方向是否被 claim 反转 | **不命中**。excerpt 未陈述任何结果方向，无可反转对象。 |
| 机制 bullet 升级线 | 矛盾性具体结果/数字、不同主语方法、全称/对比在已覆盖案例上失败 | **均不命中**。excerpt 未打印 VisionTaPas 在任一基准上失败的案例；无另一方法被指派该任务结果。 |
| 落点 | 机制→结果 partial 路径 | **partial**（实体匹配、无矛盾具体结果、未编号超高级/比较缺失）。 |

### 3.3 密封锚为何脆弱（明说）

候选 `non_regression_clauses` 第 10 条把该形状表述为「encoder described for one method, task performed by a different printed method」，声称实体替换触发先行封死。但复核本 excerpt：

- 「任务由另一打印方法执行」这一归属**没有打印在窗口内**；VL-T5 只出现为 "utilize … for our ChartQA task"，是使用关系，不是结果归属；
- 审计 A 理由中 "PlotQA 为 VL-T5" 的归属来自论文其他页面的整体阅读，属窗口外知识；身份锚小节明确禁止用外部方法名知识决定匹配，标题也不得供给证据/excerpt 中缺席的事实；
- 因此，证据-only 判官在本窗口内**读不出实体替换**，Order 第 (1) 步不会触发；密封实际依赖判官调用窗口外的论文归属判断——这与 prompt 自身的证据-only 约束相冲突。

**结论：chartqa:07 在 v6.1 文本下仍大概率被判 partial，不被封死。** 另需注意：该行 gold 本身是 A/B 分歧后的终判（B 审计即判 partial），口径并非铁板；盲包必须配置同形 unsupported 对照（纯机制窗、主语匹配、excerpt 无正向结果）来实测该形状的默认值，冻结闸口应把这条作为硬性复核项，而不是假定 18/18 已自动保持。

### 3.4 其他 17 条 unsupported 锚点的复核结论

- 6 条实体替换：身份锚小节逐字保留，Order 第 (1) 步首条 → 保护完好。
- 8 条数字不符：头条数字触发保留；**一处边界观察**：`gaussian-splatting:06` 的 5.8 MB vs 3.8 MB 是模型体积（MB），按新定义可能落入 "storage/params" 次要成本，而非头条主指标。次要成本条款写的是「否定次要开销 → partial」，未明确「次要成本数值报成错误值」走哪条；known_limits 第 2 条已承认效率榜单类成本可能误分类。建议盲包补效率数值对照。
- 3 条方向/限定反转：Cost bullet 保留核心谓词方向反转 → unsupported；whisper:06、gs:07 的反转场景措辞保留为示例，pointnet:08 的限定矛盾由方向反转兜底，保护基本完好。

## 4. 压缩审计：19911 → 17496（-2415 字符，-12.1%）规则是否丢失

### 4.1 抽查的四处合并

| v6 原文位置 | v6.1 处理 | 语义损失判断 |
|---|---|---|
| 保留 unsupported 触发项在 V4 清单、V5 身份锚小节、v6 追加小节三次重述 | 归并为追加小节末 "Retained core triggers" 一行五条 | **无规则损失**；五条触发（实体替换/头条主指标/中心数值/图注-only/方向反转）全部在列，前两处历史清单仍在保留小节中可查。 |
| 机制小节四个子段（机制句定义 + 升格 partial + 升级 unsupported + 中心数值例外） | 压成 "Mechanism to result" 一个 bullet 两句 | **无边界损失**；定义、升格条件、三条升级线、未编号超高级例外均保留。 |
| 成本/开销两段（删除框架 + 开销否定 + 反转示例） | 压成 "Cost" 一个 bullet | **无规则损失**；次要成本删除/否定 → partial，核心谓词方向反转 → unsupported 保留；仅示例场景从完整短句压缩为类别词（clean vs noisy/low quality；no trade-off vs inevitable trade-off 仍在）。 |
| 各追加小节结尾重复的 "The … rules and label boundaries above are unchanged" 声明段 | 删除 | **无规则损失**；版本叙述性文字，不参与判定。 |

### 4.2 两处轻微指南损失（不改变判定边界，记录在案）

1. **机制句式示例被删**：v6 列举的四类机制句措辞（"we use X to…"、"by doing Y we…"、"inspired by…"、"a simple layer connects…"）在 v6.1 中只剩抽象定义。机制/结果句识别本就是可机械化程度最低的边界（见初版第 5 节），少了线索示例，识别更依赖判官语感；不影响 partial/unsupported 的切分规则。
2. **元素归类映射被删**：v6 要求把缺失/抬升结果记入对应元素（超高级 → quantity，命名基线比较 → comparison， dropped setting → qualifier）；v6.1 未保留该映射。输出 schema 仍要求四元素 verdict，判官需自行归类；对最终标签影响小，对 reason 一致性有轻微影响。

### 4.3 未丢失项核验（逐条在 v6.1 prompt_text 中确认存在）

四元素核对、Mandatory checks、邻近句规则、排版归一化、背景/承重测试、脚注无效化规则、近改写规则、anaphor 框架指代规则、重复/包含句规则、全称量词规则、双向范围守恒、主语-方法身份锚五条、中心数值缺失、图注-only、外部知识不得补全、all-in-one/all possible 词汇例外、Examples 1–3、输出 JSON schema 与 reason 格式——全部保留。V 层旁路不在 prompt 内，未被触碰。

### 4.4 体积复核（同 v33 实测拟合口径）

- v6.1 system ≈ 3707 token（v5 ≈ 3149，v6 ≈ 4219）；单请求 prompt 均值 ≈ **7.25K token**，最大组 ≈ **7.55K**（v6 估算 7.76K / 8.06K，压缩回收约 510 system token/请求）；加 completion 均值后单请求 <11K，group_size 12 下无截断风险。

## 5. 泄漏复扫（v6.1）

- claim_id 正则 `v33:|v34:|v32:`：**0 命中**；dev 方法名 / 数据集名 / dev 数字（23%、34%、50.3、47.9、1–5 million、ViT-B 等）：**0 命中**。
- ≥20 字符滑窗回查 v33 packet 180 条记录：带数字/专名片段 **0 条**；剩余重叠全部为通用短语 "state-of-the-art performance" 类。
- v6 遗留的四处 dev 表面短语（"all scenes tested"、"every real-world scene"、"every backbone and every metric"、"long-term forecasting"）已泛化为类别词（tested scenes / Table X configs / these-several / named task-setting），**不再逐字贴合 dev 原句**。
- 版本痕迹：新增 `Evaluation order` 小节内无 V2/V3/V4/V5/v3.x 轮次标签；残留的 V2/V3/V4、"post-v3.2 candidate" 字样全部位于继承自 v5 的前缀小节，非本轮追加文本。
- 结论：**PASS**，较 v6 的 N1 观察项已基本消除。

## 6. 冻结建议与残余清单

**建议：`FREEZE_WITH_NOTED_RESIDUALS`。**

不建议 `FREEZE`（无条件）：chartqa:07 同形纯机制窗的默认 partial 未被规则封死，且该行 gold 本身存在 A/B 分歧；在盲包同形对照实测前，不能假定 unsupported recall 保持 v3.3 水平。
不建议 `REJECT`：B1 优先级已落地、泄漏干净、压缩未丢规则、schema 与 V 层未动、8 条 dev 目标形状在文本上均可路由到预期档位；残余均为可在盲测阶段观察和校准的边界，不需要回退设计。

### 冻结时必须附带记录的残余项

1. **纯机制窗 → 未编号 SOTA/比较的默认 partial**（B2 残余）：盲包必须包含同形 unsupported 对照（窗口无正向结果、主语匹配、excerpt 无矛盾案例），实测默认值方向；若对照被放 partial，需在冻结前把该形状的默认值改回 unsupported 或补一条可观察判据。
2. **chartqa:07 同形锚点**：实体替换密封不能依赖窗口外论文归属；盲测复核该行形状的实际落档。
3. **头条 vs 次要成本边界**：模型体积（MB）、参数量、效率榜单类结果在 v6.1 定义中归属含糊；盲包补效率数值对照，必要时在头条定义中补充「作为主结果报告的效率指标」例外。
4. **codet5-01 同集守恒边界**：未打印成员、仅靠 anaphor 解析同名限定的 natural 句子，保留对照观察。
5. **hedge 阈值未操作化**："may/might/there may be gains" 是否算反证仍未定义（known_limits 第 6 条自认）；bit:15 类型权衡窗可能摆动，冻结阶段需定阈值。
6. **文字衔接（可选最小修法）**：在顶部 partial/unsupported 边界 bullet 回指 Order 条款；把比较基线不符补入第 (1) 步触发清单，使两处口径对称。

### 若冻结阶段只能再改一处

在机制 bullet 中补一条可观察兜底：**当整个 excerpt 对本方法不包含任何正向结果、比较或指标陈述，且 claim 的结果/比较无法在 excerpt 中找到对应句时，按 unsupported 记录（missing result），不进入机制 partial 路径；仅当 excerpt 存在对本方法的某个正向结果陈述、claim 在其上加强强度时，才走 partial。** 这一处把 B2 残余从「默认 partial」扳回可观察的证据-only 判据，直接护住 chartqa:07 同形 unsupported 锚点；其余残余（成本边界、hedge 阈值、文字衔接）可随盲测结果迭代。

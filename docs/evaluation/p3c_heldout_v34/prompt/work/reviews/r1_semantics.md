# R1 语义与一致性审查 — strict-a-v6 判官 prompt 候选

- 审查者：R1（独立规则语义审查，未参考其他审查者意见；未调 LLM API、未跑分）
- 候选：`docs/evaluation/p3c_heldout_v34/prompt/prompt_v6_candidate.json`（profile `strict-a-v6`，`status=CANDIDATE_DRAFT`，19911 字符 / 233 行，sha `b8e88b6e…c88262e1`，已复算一致）
- 基线：`docs/evaluation/p3c_heldout_v33/prompt_v5_frozen.json`（sha `434aee46…20773591`，已复算一致）
- diff：`docs/evaluation/p3c_heldout_v34/prompt/work/diff_v6_vs_v5.txt`（3 hunk，新增 70 行、改写 2 行，与脚本复算一致）
- 审查视角：证据-only 判官，只看 claim + evidence_text + source_excerpt + source_title（标题仅用于回指消解），看不到论文别处、看不到窗口外结果句。

## 结论一行

**`FREEZE_WITH_MINIMAL_FIX`**：输出契约、标签集合、reason 格式、V 层旁路均与 v5 逐字一致，解析形状不被打破；但新「代价/开销」partial 条款与保留的「头条数字不符 / 方向反转」unsupported 触发项在同一事实模式上直接相撞且未写优先级（阻断级），另有一处「逐项一致」守恒条件判官不可观测（阻断级可操作性），需在冻结前补两句优先级/可操作化措辞；其余为非阻断建议。

---

## 一、阻断项 / 非阻断建议清单

### 阻断项（冻结前必须处理，仅描述修法，不改文件）

| # | 原文位置（v6 prompt_text 行号） | 问题 | 一句话修法 |
|---|---|---|---|
| B1 | L208–211「Negating a modest quantified overhead … -> partial」↔ L221–222「Headline number mismatch … contradicts the evidence value -> unsupported」↔ L212–216「Reversing the evidence's core predicate direction … -> unsupported」 | 否定证据中已量化的次要开销（0 vs 23%/34%）同时触发 partial 条款与两条 unsupported 触发项；文本未声明哪条覆盖哪条，也未定义「headline number（头条数字）」与「secondary cost magnitude（次要成本量级）」的分界。同一 claim 按不同条款可落相反标签（详见第四节 controlnet:06）。 | 在 L208 条款末尾补一句优先级：当实体、比较对象与主肯定命题均匹配、仅次要已测成本/开销量级被否定或向有利方向夸大时，走 partial，即便该量级在证据中是一个已报告的百分比；头条数字仅指主结果指标（精度/收益/质量等），次要成本量级不构成头条数字不符。同时明确：若被反转的成本谓词本身就是主肯定命题的一部分（对应 L212 两类反转例），仍落 unsupported。 |
| B2 | L101–102「If both sides quantify over the same bounded set item by item, scope conservation holds.」；L130–133「the claim's and evidence's qualifiers match item by item, scope conservation holds」 | 「逐项一致」要求判官核对双方有界集的全部成员；判官只能看到 excerpt 内打印的内容，若证据只写「Table 4 中的所有配置」而未在 excerpt 枚举成员，判官无法确认逐项一致，守恒条件不可操作。两种误判方向：凭表名/节名推定守恒而放行 supported，或无法核对而过度打 partial。 | 把守恒条件改为可观测表述：仅当 excerpt 自身打印了同一有界集的成员（或同一显式限定词，如 "all scenes tested"、"these/several datasets"）时才认定范围守恒；excerpt 未枚举成员时，不得仅凭表号/节名/任务名推定集合相等，范围按未证明匹配处理 -> partial。 |

### 非阻断建议（不阻塞冻结，盲测前可一并修订）

| # | 原文位置 | 问题 | 一句话修法 |
|---|---|---|---|
| N1 | L8 unsupported 边界第四条「the evidence provides none of the asserted facts」 | 该裸析取与 L7「缺失但未矛盾的结果/比较属 partial 缺陷」字面重叠；L8 后半句虽已收窄，但第四条未加「被推翻/矛盾」限定，判官仍可按字面把「窗口无任何被断言事实」直接落 unsupported。 | 给第四条补限定：「…or the evidence provides none of the asserted facts **and the core proposition is contradicted or overturned**」。 |
| N2 | L103–106 / L161–164 / L223–225（central absent number）↔ L199–203（unnumbered superlative 走 partial） | 中心数值缺失规则限定于「numeric operating point, threshold or setting」；若机制窗口升格出的是一个**带具体结果指标数字**的主张（如「达到 92.3% 精度」），该数字既非工作点/阈值/设置，规则未指明走 unsupported 还是强度抬升 partial。 | 明确中心数值缺失规则是否覆盖「断言的具体结果指标数字在窗口内完全缺失」；若覆盖，在 L199 条款中补一句；若不覆盖，说明该类数字按哪一要素记缺失。 |
| N3 | L97（named task/setting 如 long-term forecasting 属有界限定）↔ L32 / L76（shared table/section/benchmark 属 background，不必在 claim 中重复） | 证据中的命名任务/设置究竟是必须保留的有界界标（丢了 -> partial）还是可省略的背景设置，两处规则未划界；同一「long-term forecasting」类限定在两套规则下结论不同。 | 在限定词范围小节补一条判据：该命名设置是否改变所引数量/比较的含义（与 L34 读者测试对齐）；改变含义 -> 有界界标（L97），仅共享基准名 -> 背景（L32/L76）。 |
| N4 | L189「the excerpt does not contradict the claim's direction」↔ L197「the excerpt shows the claimed universal or comparison fails on a covered case」 | 「是否矛盾/是否在已覆盖案例上失败」的阈值未定义：证据中的对冲措辞（"may", "might", "there may be gains"）算不算矛盾，判官无据可依（直接影响 bit:15 一类）。 | 补一句：对冲/可能性措辞不构成已覆盖案例上的反证；只有 excerpt 中明确报告的反方向结果才算覆盖案例失败。 |
| N5 | 全文版本标签：L70「V2 scope check」、L78「V2 near-verbatim」、L83「post-v3.2」、L116「post-v4」、L175「post-v5 candidate」、L230「V2/V3/V4/V5 rules」等 | 内部版本沿革词汇直接暴露给判官，属装饰性噪声；v5 已带部分，v6 进一步增多。不影响解析与标签。 | 冻结阶段将面向判官的规则文本中的 V2/V3/V4/V5/post-v3.2 等内部编号替换为中性规则名（范围规则/权衡规则/全称规则/身份锚规则）。 |
| N6 | 规模：14864 -> 19911 字符（+34%），见设计说明 §8.5 | prompt 变长后分组打包与 completion token 预算需在冻结阶段复核；本轮未改打包代码。 | 冻结前按 v3.4 分组大小复算 prompt/completion token 估计，确认 120 字 reason 与条目顺序约束仍可满足。 |

---

## 二、7 项判定表

### 1. 输出契约不变 — **PASS**

- **Output 块逐字一致**：程序化比对 v5/v6 的 `## Output` 段（L37–41），两版字节相同：
  `{"labels":[{"claim_id":"<exact id>","label":"supported|partial|unsupported|unclear","reason":"<=120 chars"}]}`，reason 四元素形式 `"entity=..; quantity=..; qualifier=..; comparison=..; -> <label>"` 未改。
- **标签词汇**：仍是 supported / partial / unsupported / unclear 四词；prompt 内扫描无第五种标签、无新增字段名（引号键仅 `labels` / `claim_id` / `label` / `reason`）。
- **Examples 块逐字一致**：程序化比对 `## Examples` 至 `## Trade-off` 段，v5/v6 相同；三条示例未改。
- **下游解析依赖形状**：
  - `scripts/run_citation_judge_api.py` L430–458：解析模型返回的 `labels` 数组，逐条取 `claim_id` / `label` / `reason`；`label` 必须 ∈ `jcs.LABELS`（四元集合，`judge_citation_support.py`），否则 `RuntimeError`；顺序须与输入一致；`reason[:120]` 截断。
  - `work/judge/score_v33.py` L181–182：读取落盘 packet 的 `labels` 字典（cid -> label）与 `reasons` 字典；`_validate` 报告 `invalid_labels`。
  - v6 prompt 未改输出指令形状、未加字段、未加标签，解析链路不被打破。**PASS**。

### 2. 内部一致性（最重要） — **CONCERN（含 2 个阻断级冲突/缺口）**

v6 全部 partial / unsupported 规则已转录至第三节合并判定表。逐项核对重点：

**2a. 新 Mechanism-to-result 小节 vs V5 既有「mechanism described as result → unsupported」规则 —— 同一句 "we use X to …" 存在两套结论，优先级未写明。**

- 新条款 L186–194：窗口仅机制句、claim 升格为结果/最高级/命名基线对比，实体匹配且 excerpt 未推翻方向 -> **partial**（强度抬升）。
- 保留触发项 L219–227 与 L8 边界：实体替换 / 头条数字不符 / 中心数值缺失 / 仅 caption -> **unsupported**；L8 第四条「证据未提供任何被断言事实」字面也可落 unsupported。
- 同一句 "we use X to …" 被升格为 "X achieves best accuracy" 时：按 L186 是 partial；按 L8 第四条（窗口无任何结果事实）可读 unsupported。L8 后半句「An absent but non-contradicted result or comparison on a matching entity is a partial defect, not an unsupported one」做了收窄，但 L8 第四条裸析取仍在（见 N1），且新小节 L230 仅声明「this section only orders the partial versus unsupported cut」，未给出可执行的先后顺序。**冲突存在，优先级不明（B1 同类问题在机制路径上的残留）。**

**2b. `Retained unsupported triggers` 是「重述」还是「可执行约束」？同时命中时听哪条？**

- 文本性质：L218 标题「Retained unsupported triggers (unchanged from V4/V5)」，五条均为可执行触发项（`-> unsupported`），不是单纯重述；L228–229 为禁止外部修补的守卫条款。
- 与新 partial 条款同时命中时（典型：controlnet:06，见第四节），prompt 没有写「新 partial 条款优先于保留触发项」或反之；L230 的「orders the cut」是意图声明，不是优先级规则。**判官在同一条 claim 上会收到两条相反指令，这是本候选最实质的一致性缺陷（B1）。**

**2c. `Bounded universals stay bounded` 与既有 `Universal quantifier` 规则 —— 重复但不矛盾；守恒条件不可操作。**

- L94–102 是 L88–93 的子情形（证据全称自带 tested/reported 限定），方向一致（丢界 -> partial），属细化重复，不构成矛盾。
- 可操作性缺口：L101–102 / L130–133 的「same bounded set item by item」要求判官核对全集成员；excerpt 未枚举成员时（如只写 "Table 4"），判官看不到全集，无法确认逐项一致（B2）。
- 次要划界问题：命名任务/设置在 L97 算有界界标，在 L32/L76 算可省略背景（N3）。

### 3. 严重度阶梯是否自洽 — **CONCERN（两处两可）**

阶梯定义（L7–8）：partial = 实体匹配、方向一致，范围/程度/条件/强度/结果被收窄或放大；unsupported = 核心命题被推翻（实体、头条数字、结论方向、比较基线）。5 个自拟假设句（非 dev 集）走查：

| # | 证据窗口（自拟） | Claim（自拟） | 阶梯落点 | 卡点 |
|---|---|---|---|---|
| H1 | "We attach a lightweight gating module to the encoder." | "Our gating module achieves the best accuracy among all reviewed detectors." | **partial**（L186–194：机制升格，实体匹配、无数字、无矛盾；最高级记 quantity 缺失，命名/全集比较记 comparison/qualifier 抬升） | 基本顺畅；残留风险见 2a：L8 第四条字面可被读成 unsupported。 |
| H2 | "Our model reaches 78.3 mIoU on the validation set." | "Our model reaches 91.2 mIoU on the validation set." | **unsupported**（L221–222 头条数字不符；实体/基线匹配但主结果指标矛盾） | 顺畅，无两可。 |
| H3 | "On the three tested scenes, the reconstruction is compact (1–5M Gaussians)." | "The method produces a compact representation for every real-world scene." | **partial**（L94–102 有界全称被放宽；数量属性匹配，缺陷仅在范围） | 顺畅；前提是 excerpt 打印了 "three tested scenes" 这一界标。 |
| H4 | "Compared with the baseline, our method uses about 27% more memory and 19% more training time." | "Our method adds no memory or training-time cost versus the baseline." | **两可（卡住）** | L208–211 次要开销否定 -> partial；L221–222 百分比 0 vs 27%/19% 矛盾 -> unsupported；L212–216 成本谓词反转 -> unsupported。三条同时命中，无优先级（= B1，controlnet:06 同构）。 |
| H5 | "Further widening the kernel may yield gains; for the efficiency–accuracy trade-off we choose kernel size 3." | "Kernel-size-3 beats all larger kernel configurations on accuracy." | **两可（卡住）** | L74 权衡框架被删 + L186 无佐证比较级 -> partial；但证据对冲句 "may yield gains" 与 excerpt 中（若有）正向相关表述是否构成 L197「已覆盖案例失败」/ L212 方向反转，阈值未定义（= N4，bit:15 同构）。 |

补充锚点 H6：证据 "We tune the dropout rate during training." / claim "With dropout 0.55, the model converges fastest." -> **unsupported**（L103–106 中心数值缺失，具体工作点 0.55 窗口内全无），顺畅。

**结论**：阶梯在「实体不符 / 主结果数字矛盾 / 中心数值缺失 / 仅 caption」路径上自洽；在「次要成本被否定」与「对冲措辞下的无佐证比较级」两处会落两可，根因是 B1 优先级缺失与 N4 矛盾阈值缺失。

### 4. 单点风险复核

#### 4.1 `v33:h:controlnet-conditional:06` — **文本自相矛盾**（partial 依据存在，但与保留触发项直接冲突，无优先级）

- Claim："Optimizing Stable Diffusion with ControlNet introduces **no extra** GPU memory or training-time overhead compared with optimizing Stable Diffusion without ControlNet."
- Evidence："…requires only about **23% more GPU memory and 34%** more time in each training iteration, compared to optimizing Stable Diffusion without ControlNet."（excerpt 另句："This approach speeds up training and saves GPU memory."）

**支持 partial 的文本依据**：
- L208–211：「Negating a modest quantified overhead the evidence reports (for example "only about a stated fraction more memory and time") while entity, comparison and the main affirmative proposition still match: the cost magnitude is a secondary element overstated in the claim's favor -> partial.」示例措辞（stated fraction more memory and time）与本案几乎逐字对应；L7 收窄句「absent but non-contradicted result or comparison on a matching entity is a partial defect」亦提供中间档依据。

**支持 unsupported 的文本依据**：
- L221–222：「Headline number mismatch: a reported metric, percentage, multiple or unit in the claim contradicts the evidence value -> unsupported.」Claim 的「零开销」与证据 23%/34% 是直接百分比矛盾；L8 边界「headline numbers … contradict the evidence」同路径。
- L212–216 反转条款第二例结构同构：「the evidence says faster methods inevitably trade off speed for quality and the claim says without trading off -> unsupported」；本案 claim「no extra … overhead」即「不付代价」式否定。v33 金标 unsupported 的 gaussian-splatting:07（"without costly training … and without trading off speed for quality" vs "inevitably trade off speed for quality"）正是这一路径。

**判定**：**文本自相矛盾**。prompt 未声明次要成本否定条款豁免头条数字触发项，也未定义「headline number」与「secondary cost magnitude」分界；证据-only 判官按保留触发项逐字读会落 unsupported，按新成本条款读会落 partial。设计说明 §8.1 与候选 `known_limits` 第 2 条已自曝此点为「最可能被挑战的放宽」，但 prompt 文本内并未消除冲突。

#### 4.2 `v33:h:bit-change-detection:15` — **文本支持 partial（附带未被排除的 unsupported 解读，CONCERN）**

- Claim："We set the encoder depth to 1 and the decoder depth to 8, and this configuration achieves **better precision than deeper decoder configurations**."
- Evidence："Although there may be performance gains by further increasing the decoder depth, for the tradeoff between efficiency and precision, we set the encoder depth to 1 and the decoder depth to 8."
- Excerpt："Performance is roughly positively correlated with the decoder depth. … The best result is obtained when the decoder depth is 8. Although there may be performance gains by further increasing the decoder depth, …"

**支持 partial 的文本依据**：
- L74：权衡/成本框架被删、只报配置选择 -> partial；L186–194：窗口内无「优于更深解码器」的比较结果，实体匹配、无明确反方向报告 -> 强度抬升（comparison 要素缺失/抬升）-> partial。
- 升级条件未被文本明确触发：L197 要求「excerpt shows the claimed comparison fails on a covered case」；excerpt 的正向相关与最佳 depth=8 均在已测深度 1/2/4/8 范围内，>8 未测，excerpt 并未报告某个已覆盖的更深配置胜出，不构成覆盖案例失败。

**unsupported 压力（未被文本排除）**：
- 证据对冲句 "there may be performance gains by further increasing the decoder depth" 与 excerpt「positively correlated with the decoder depth」方向上不利于「dec-8 优于更深配置」；若判官把该对冲/相关表述读成方向矛盾，则 L197 / L212 可升级 unsupported。prompt 未定义对冲措辞是否算矛盾（N4）。
- 金标 partial 本身部分依赖 mention-rule：该比较级在论文别处未佐证（设计 §5.2：Table VI 仅测 depth 1/2/4/8）；证据-only 判官在窗口内看不到任何支撑事实，此处 partial 是严重度判断而非证据蕴含。盲测包中若无同类处命题支撑，该类条目更易被推到 unsupported（设计 §8.6 已自曝可移植性风险）。

**判定**：**文本支持 partial，但规则文本留有 unsupported 解读开口**；不属于 controlnet:06 那种双触发项正面相撞，但需在 N4 补矛盾阈值后才稳妥。

### 5. 可操作性 — **CONCERN**

| # | 依赖判官无法观测信息的具体句（位置） | 证据-only 判官可能的误判 |
|---|---|---|
| O1 | L101–102 / L130–133：「same bounded set item by item」「qualifiers match item by item」 | excerpt 只给表号/节名/任务名而未枚举集合成员时，判官无法核对全集；要么凭表名推定守恒、误放 supported，要么无法核对而过度打 partial（= B2）。 |
| O2 | L189「excerpt does not contradict the claim's direction」；L197「fails on a covered case」 | 「矛盾/反证」阈值主观：对冲句（may/might）、弱相关句是否算反证无定义；同一句 H5/bit:15 可两可（= N4）。 |
| O3 | 金标依据中的「命题在论文别处存在」（bit:14 / swin:17 / timesnet:06 / bit:15 的 mention-rule，见设计 §5.1/5.5/5.6/5.2） | prompt 文本本身未要求、也不允许判官看别处（L169–170 / L228–229 禁止外部修补）；但这四条 gold partial 的正当性部分来自窗口外命题。盲测中若窗口内无支撑，判官按 L186 给 partial 属「不足以推翻核心命题」的严重度默认，存在对无支撑升格主张过度放行的风险；反之若模型偏严则落 unsupported。需盲测对照样本校准。 |
| O4 | L141–146：source title 仅用于消解 first-person 回指 | 标题在 packet 内可观测，且明确禁止用标题补任何数字/结果/数据集；此条可操作，**无问题**。 |
| O5 | prompt 全文未要求判官读取「论文别处的 SOTA 命题」「窗口外结果句」；证据边界限定在 evidence + excerpt（开篇 L3–4、L21、L169–170、L228–229 一致） | 未发现把窗口外信息写成判官义务的句子；可操作性缺口集中在 O1/O2。 |

### 6. V 层与旁路 — **PASS**

- **V 层语义未改**：程序化关键词扫描，v6 `prompt_text` 不含 `bypass`、`V=100`、`V layer`、`short-circuit`；`verbatim` 仅出现在既有 near-verbatim 规则（L20、L35、L78），`identity` 仅出现在 L140 subject-method identity 锚规则，均与确定性 V 层旁路无关。
- **verbatim 旁路未写进判官上下文**：V 层短路在 runner 侧执行（`run_judge_v33.py` L231–237 调 `decide_verbatim_support`，命中即预填 `supported`、reason `verbatim_identity`，不发模型调用）；prompt 文本不含旁路逻辑、不包含路理由。
- **V 100/100 构造前提未受影响**：V 层校验（`check_v_v33.py`）基于归一化逐字一致 + 无 invalidating note 的构造检查，与 N 层 prompt 文本相互独立；v6 未改回指消解行为、未改 near-verbatim / repeated-contained 规则（L20、L78 与 v5 逐字一致）。
- profile 注册按 `known_limits` 第 5 条 deferred，本轮未触碰 `scripts/run_citation_judge_api.py` 常量。**PASS**。

### 7. 冻结建议 — **FREEZE_WITH_MINIMAL_FIX**

- 契约层（输出形状、标签集、reason 格式、V 层旁路）全部 PASS，无需结构性返工。
- 冻结前必须关闭 B1（成本否定 partial 条款 vs 头条数字/方向反转 unsupported 触发项的优先级与分界）与 B2（有界集合守恒的可观测条件）。
- N1–N4 建议同批修订；N5/N6 可留冻结阶段处理。
- 两项阻断均为文本优先级/可操作性措辞，不改规则体系方向、不删任何既有 unsupported 触发项；修法见第一节清单。

---

## 三、「partial vs unsupported」合并判定表（从 v6 文本转录）

### 3.1 Partial 触发项

| 编号 | 触发条件（v6 原文要点） | 要素记录 | 位置 |
|---|---|---|---|
| P1 | 实体匹配、核心结论方向一致，但可指认的范围/程度/条件/强度/结果被收窄或放大——包括证据窗口未陈述的结果或比较；不得仅因数量/比较要素缺失就默认 unsupported | 对应要素 narrowed/widened | L7 |
| P2 | claim 断言了证据未陈述的条件 | qualifier = missing -> partial | L22 |
| P3 | excerpt 自身称某被引结果错误/无效，比较被作废 | comparison/qualifier invalidated -> partial | L23 |
| P4 | 承重工作点（配置/精度/步数/数据划分/范围）被 claim 丢掉；读者只看 claim 会得出更强或不同结论 | qualifier = dropped -> partial | L29–34, L76–77 |
| P5 | 证据以权衡/成本框架表述，claim 只报收益/数字、丢掉框架，读者会当成无保留改进 | qualifier = dropped -> partial | L74 |
| P6 | 回指框架（"this comes with"/"it"/"the trade-off"）未点名所指，框架视为被丢 | 按 P5 处理 | L75 |
| P7 | claim 加入证据未覆盖的全称/泛化范围（all/every/any/always/across all/for all 或隐式概括） | qualifier = missing/broadened -> partial | L88–93, L123–129 |
| P8 | 证据全称自带 tested/reported 限定（all scenes tested / Table X 配置 / existing / these-several / stated fraction / 命名任务），claim 去掉该界标放宽范围 | qualifier = broadened -> partial | L94–102 |
| P9 | 窗口仅机制/设计/动机句，claim 升格为结果、最高级（best/SOTA）或命名基线对比；实体匹配自身方法且 excerpt 未推翻方向 | 超高级记 quantity；命名对比记 comparison；掉设置记 qualifier -> partial；不得因措辞流畅给 supported | L182–194 |
| P10 | 删除次要已测成本/下行/权衡框架，报无保留收益 | 按 P5 -> partial | L206–207 |
| P11 | 否定证据报告的适度量化开销，实体/比较/主肯定命题仍匹配；成本量级为向有利方向夸大的次要要素 | quantity/qualifier（成本要素）overstated -> partial | L208–211 |

### 3.2 Unsupported 触发项

| 编号 | 触发条件（v6 原文要点） | 要素记录 | 位置 |
|---|---|---|---|
| U1 | 核心命题被推翻：实体不符；头条数字或结论方向矛盾；比较基线不同；证据未提供任何被断言事实（末项与 P1 存在字面重叠，见 N1） | entity/quantity/comparison mismatch -> unsupported | L8 |
| U2 | 中心数值缺失：claim 断言的具体数值工作点/阈值/设置在证据与 excerpt 中全无，且无法从 excerpt 内表/图读出 | quantity = missing -> unsupported（非 partial） | L103–106, L161–164, L223–225 |
| U3 | 仅图/表 caption 描述所示内容，claim 断言比较性结果（better/outperforms/gains） | 比较结果未被证据断言 -> unsupported | L107–110, L165–168, L226–227 |
| U4 | 实体替换：claim 命名的方法/模型/数据集/对象不等于解析后的自身方法或证据实体；仅出现在 claim 的第三方方法名亦算 | entity mismatch -> unsupported | L151–153, L219–220 |
| U5 | 头条数字不符：claim 的指标/百分比/倍数/单位与证据值矛盾 | quantity mismatch -> unsupported | L221–222 |
| U6 | 机制升格越过核心命题线：主语为另一方法；excerpt 显示所称全称/对比在已覆盖案例上失败；claim 钉住的具体头条数字被证据推翻 | 对应要素 mismatch -> unsupported | L195–198 |
| U7 | 核心谓词方向反转：证据称更噪/更低质量而 claim 称同样干净；证据称快方法必然以速度换质量而 claim 称不交易 | direction mismatch -> unsupported | L212–216 |
| U8 | 守卫（非独立标签）：不得用论文常识、源标题或任何外部知识修补缺失的实体/数字/范围/结果 | — | L169–170, L228–229 |

### 3.3 规则交叠与优先级现状

| 交叠对 | 同一事实模式 | 文本现状 | 处置建议 |
|---|---|---|---|
| P11 ↔ U5 ↔ U7 | 证据报告适度量化开销，claim 否定为零/无代价（controlnet:06、H4） | 三条同时命中；无优先级声明；「头条数字」与「次要成本量级」未分界 | B1：补优先级与分界定义 |
| P1 ↔ U1（第四条） | 机制窗口内完全没有被断言的结果/比较事实，实体匹配、方向未矛盾 | L8 第四条裸析取仍可落 unsupported；L8 后半句收窄句未覆盖该析取字面 | N1：给第四条加「被推翻/矛盾」限定 |
| P9 ↔ U2 | 机制窗口升格出带具体结果指标数字的主张 | U2 仅限工作点/阈值/设置；结果指标数字归属未定义 | N2：明确缺失结果指标数字的分流 |
| P8 ↔ P4 | 证据中的命名任务/设置：必须保留的有界界标 vs 可省略背景 | 两套规则划界不清 | N3：按「是否改变所引数量/比较含义」判据统一 |
| P9 前置条件 ↔ U6 升级条件 | 对冲/弱相关表述是否构成「excerpt 矛盾方向 / 覆盖案例失败」 | 矛盾阈值未定义（H5、bit:15） | N4：对冲措辞不算反证，明确报告的反方向结果才算 |
| P8 守恒条件 ↔ 可观测性 | 双方有界集是否逐项一致 | 全集成员可能不在 excerpt 内，判官无法核对 | B2：守恒以 excerpt 自打印成员/同一显式限定词为限 |

---

## 四、复核记录（静态、只读）

- 哈希/规模复算：v6 `prompt_sha256` 与 `prompt_text` 实际 sha256 一致；char_count 19911、line_count 233 与实际一致；v5 基线 sha256 一致。
- diff 复算：70 行新增、2 行删除，与 `diff_v6_vs_v5.txt` 及设计说明 §3 一致；Examples 块、Output 块与 v5 逐字相同。
- 泄漏扫描：`prompt_text` 内无 v33 claim_id、无 ControlNet/BIT/Swin/MAE/TimesBlock/LLaVA/BLIP 等案例方法名 token；出现的 84% / 0.550 / 24.75 / 3.27 均为 v5 既有示例数字（逐字保留）。
- 未修改候选、基线、diff 及 v3.3 任何产物；未调用 LLM API；未做实测跑分。

---

# 五、v6.1 针对性复核（revision `v6.1`，sha `0a99be22…0db46c`，17496 字符 / 200 行）

- 复核范围：仅针对 R1 原判 B1/B2 阻断项与附带修法做静态复核；未重做整篇审查，未调 API、未跑分。
- 复算事实（程序化、只读）：`prompt_sha256` 与 `prompt_text` 实际 sha256 一致；char_count 17496 / line_count 200 与实际一致；Output 块、Examples 块与 v5 逐字相同；标签仍为 supported/partial/unsupported/unclear 四词；输出键仅 `labels`/`claim_id`/`label`/`reason`；diff 37 行新增、2 行删除，diff 文件 59 行；prompt_text 无 bypass / V=100 / short-circuit / V layer 字样。

## 5.1 B1 是否关闭 — **关闭（文本层），controlnet:06 现唯一落 partial**

新增条款（L175–182、L192–196）：

- **Order（L175–177）**：「(1) core triggers first, any hit -> unsupported, stop; (2) partial paths next, only with entity, headline number, comparison baseline and direction intact; (3) otherwise supported.」核心触发项先行、命中即停，partial 路径只在实体/头条数字/比较基线/方向均完好时进入——原 B1 的「同撞无优先级」缺口被显式顺序取代。
- **Headline number 定义（L178–182）**：头条数字 = 核心主结果指标（accuracy/F1/PSNR/quality/latency）；memory/params/training time/storage 属次要成本，不是头条数字。否定次要成本且主命题成立 -> partial；并给出锚定例：「"no extra overhead" vs reported secondary memory/time overhead = secondary-cost negation, not headline mismatch」。

**controlnet:06 走查**（claim："no extra GPU memory or training-time overhead"；evidence："23% more GPU memory and 34% more time"）：

1. Order 第 1 步核心触发项：实体匹配；比较基线匹配；被否定的 memory/training time 按定义属次要成本，**不构成 headline main-result number mismatch**；窗口无主结果指标被矛盾；不构成核心谓词方向反转（证据未称「必然以速度换质量」，仅报告适度开销量级）。核心触发项无命中。
2. 第 2 步 partial 路径：实体/比较/主肯定命题完好，仅次要开销量级被向有利方向否定 -> partial。
3. 文本上不再存在可辩称 unsupported 的头条数字路径；原三规则相撞（P11 ↔ U5 ↔ U7）已被 Order + 定义拆开。**判定：B1 关闭；controlnet:06 文本唯一落点 partial。**

**残留（非阻断，已记入 5.5）**：效率类主张若论文把速度/开销作为头条结果报告，次要/头条分界可能误判（候选 `known_limits` 第 2 条已自曝）；「否定次要开销」与「no trade-off vs inevitable trade-off 方向反转」之间仍是细线，靠锚定例区分。

## 5.2 B2 是否关闭 — **基本关闭；正向兜底不会放过真正的范围抬升，但留一处旧条款未对齐**

修订后的守恒条件（L94–100）：

- 守恒**仅当** excerpt 打印同一组成员，或 claim 保留同一限定词（tested/existing/these/table/task scope）；仅凭表号/节名引用而未枚举成员，不能证明集合相等 -> partial；同限定词 + 已打印成员 -> supported（正向兜底）。

**可操作性**：两个条件都在证据-only 判官可观测范围内——excerpt 是否打印成员、claim 是否保留同一限定词，均无需查看全集或论文别处；表号/节名无成员时默认 partial，方向保守。

**正向兜底是否过放**：兜底要求「同限定词」**且**「已打印成员」同时成立；成员在 excerpt 内可核对，限定词逐字可核对，不满足任一条即回落 partial。对 gaussian-splatting:04（证据 "all scenes tested"，claim "every real-world scene"，限定词被丢）与 mae-scalable-vision:12（窗口仅 ViT-B 单配置，claim "every backbone and every transfer metric"，无同集成员、无同限定词）均落 partial，不会被兜底放行。**判定：B2 关闭；兜底设计保守，不构成范围抬升的出口。**

**残留（非阻断）**：L128–133 旧 v4 反向守恒条款仍写「qualifiers match item by item, scope conservation holds」，未同步到新的可观测条件（打印成员/同限定词）；两处守恒表述并存且未声明以新条款为准。另 L97–98 的限定词分支含 "table/task scope"，若判官把共享任务名当作同限定词而不核对成员，存在轻微放宽空间；建议冻结阶段把旧 v4 反向条款措辞对齐到 L97–100。

## 5.3 是否引入新冲突 — **无新的硬冲突；三条残留接缝需记录**

- **Headline 定义 ↔ 中心数值缺失触发项**：不冲突。中心数值缺失（L101–104、L161–164、L197）处理「断言的具体工作点/阈值/设置在窗口内全无」；头条数字不符处理「主结果指标与证据值矛盾」。缺失 ≠ 矛盾，工作点 ≠ 结果指标，两条路径仍可区分。
- **Headline 定义 ↔ 方向反转条款**：不正面冲突。反转条款锚定质量/谓词方向（clean vs noisy/low quality；no trade-off vs inevitable trade-off）；次要成本否定锚定 memory/params/training time/storage 量级。分界对象不同。
- **残留接缝（均非 v6.1 新引入，属旧 N 项未闭环）**：
  1. **带数字的缺失主结果指标仍未归类**：机制窗口升格出一个**带具体数字**的主结果指标、窗口内全无该数字时，中心数值缺失规则仍限定于 operating point/threshold/setting，机制条款只豁免「unnumbered missing superlative/comparative」；该类数字走哪条路径文本未指明（旧 N2 残留）。
  2. **latency（头条）vs training time（次要）边界**：效率论文中训练/推理速度可能既是头条结果又是成本，分类边界模糊（候选 `known_limits` 第 2 条已自曝，盲测需效率类对照样本）。
  3. **旧 v4「item by item」守恒条款未对齐**（见 5.2 残留）。
- 一句话结论：**新定义没有与中心数值缺失、图版数字不符或方向反转触发项产生新的正面相撞；核心触发项先行的 Order 反而加固了原有 unsupported 红线，残留均为边界措辞与未闭环的旧 N 项。**

## 5.4 单点复核（v6.1 文本下）

- **controlnet-conditional:06**：由 v6 的「文本自相矛盾」转为 **文本支持 partial（唯一落点）**；依据 L178–182 次要成本定义与锚定例、L192–196 成本条款、L175–177 Order 第 2 步。
- **bit-change-detection:15**：**仍为 partial/unsupported 两可，未闭环**。partial 路径（权衡框架被删 + 无佐证比较级强度抬升）文本成立；但对冲句 "there may be performance gains" 与 excerpt 正向相关表述是否构成 L184–191 的「covered case 失败 / contradicting concrete result」，矛盾阈值仍未操作化（候选 `known_limits` 第 6 条自曝：hedge threshold not operationalized）。盲测需保留权衡/解码器深度对照样本。

## 5.5 冻结建议 — **`FREEZE_WITH_NOTED_RESIDUALS`**

- B1、B2 在文本层关闭；输出契约、四标签、reason 格式、Examples、V 层旁路经复算与 v5 保持一致，解析形状未被打破；Order 条款加固了 unsupported 红线，未发现新的硬冲突。
-  noted residuals（不阻塞冻结，盲测阶段观察）：
  - R1（对齐旧条款）：L128–133 旧 v4 反向守恒「item by item」措辞应对齐 L97–100 的可观测条件，并声明新守恒条款优先。
  - R2（未闭环旧 N2）：明确机制窗口内**带数字**的缺失主结果指标走中心数值缺失 unsupported 还是强度抬升 partial。
  - R3（分界观察项）：效率/速度类主张的头条-次要成本归属；latency 与 training time 的边界；盲测包配置效率结果对照样本。
  - R4（未闭环旧 N4）：对冲措辞（may/might）是否算反证的阈值；bit:15 类权衡窗口可能在冻结后仍 wobble。
  - R5（cosmetic）：新增规则文本已去内部版本号；旧章节残留 V2/V3/V4/post-v3.2 字样，可在冻结阶段中性化。
- 本次复核未修改候选、基线、diff 及 v3.3 任何产物；未调用 LLM API；未做实测跑分。

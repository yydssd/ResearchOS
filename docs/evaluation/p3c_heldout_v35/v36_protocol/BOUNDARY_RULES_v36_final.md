# v3.6 证据支持度判定规则（v3.6 定稿 · claim = evidence + context）

> **定稿（2026-11-29）**：版本标识 `v3.6-final`；本文件由草案 v3（`BOUNDARY_RULES_v36_draft.md`）升格为定稿，作为执行口径；草案文件保留存档，不再使用。
>
> 2026-11-28 起草。依据：v3.5 三套 gold 两两 κ 0.51–0.66、30 条校准重测 κ 0.4608，以及用户当日两条要求——**先读完整论文再标注**；边界条款要能落到可执行顺序，而不是靠"感觉"。
>
> **修订 2（2026-11-28，三代理 30 条重测之后）**：重测暴露两个条款缺口——(a) 三代理中仍有一个把 claim 的 "prompt pairs" 读成 evidence 的 "each pair"（HB-043），说明"读完论文"拦不住 claim 端措辞被意译；(b) 三个代理**一致**漏掉 evidence 的反向括注（HB-034），说明第 5 步没有可触发条件。据此：第 1 步加 `claim_np` / `evidence_np` 逐字并排抄写的强制动作；第 5 步加 however / but / although / only / sometimes / up to 等限定词触发（新增定型例 E10 / E11）；"一处降级"改为五维独立计数的预注册口径（§0.5）。
>
> **修订 3（2026-11-29，任务定义更正）**：用户明确更正为 **claim = evidence + context**——标注时可以读全文与前后文，上下文可补足条件、限定与机制说明。此前"用全文补足 = 违规"的结论不再作为判违规依据（涉及 v3.5 的 CAL-10 / CAL-17 / CAL-19 / CAL-21，对应 HB-038 / HB-021 / HB-019 / HB-066），改为按 2b 与六步重新裁：HB-038（CAL2-26）supported；HB-021（CAL2-03）unsupported（2b，证据句是另一命题，Table 7 反证）；HB-066（CAL2-08）unsupported（归因与上下文相反）；HB-019 按第 3/4 步复核。改动：新增 §0.0 任务定义；第 3 / 4 / 5 步改为按上下文实际支撑判；作废定型例 E4 / E5 / E6，改由 C1–C3 承接；`v36_expect` 改为 context 基准（v1 人工标签 + 三条实体纠正）。evidence-only 时代的全部分数（r1 / r2）降级为**参考口径**，不再作为主判据。

## 0.0 任务定义（2026-11-29，取代 evidence-only 口径）

**claim = evidence + context。**

判定的单位是「claim 与 evidence 及其上下文（同一篇论文的相邻段落、所在小节、表格与附录）」的对应关系，**不是**"evidence 单句能否蕴含 claim"。

- 标注者**可以且应当**查看全文与前后文；上下文可用于补足：条件与前提、限定与 hedge、机制/因果说明、被测对象与比较基线的界定、数字出自哪张表哪一列。
- 上下文只能来自**同一篇论文（含附录）**；claim 必须是**本文的方法或结果**，不得跨论文借用他人结论。
- 上下文**只能检验** claim 的真假，**不能替 claim 加内容**：claim 没写的，不能因为"全文某处说了"就补进去；claim 抬高了的强度（primary / only / every），必须由上下文实际支撑。
- 由此作废的旧结论：v3.5 判 CAL-10 / CAL-17 / CAL-19 / CAL-21 为"用全文补足 = 违规"**不再成立**；四条按 2b 与六步重裁——CAL-10（HB-038→CAL2-26）`supported`；CAL-17（HB-021→CAL2-03）`unsupported`（上下文是另一命题，且 Table 7 反证）；CAL-19（HB-019）按第 3/4 步复核；CAL-21（HB-066→CAL2-08）`unsupported`（归因与上下文相反）。详见 §2 的 C1–C3 与 `calibration/v2/adjudication/adjudication_13_sp_final.md`。

## 0. 两阶段协议（阶段 A 是硬门槛）

### 阶段 A：全文预读（AI 强制，人类标注者同样建议）

只给 claim + evidence 句会让标注者无法解析"我们/our model"指谁、用的是哪个模型、比较基线是什么。v3.5 的三条硬错（StarCoder↔StarEncoder、mask pairs↔prompt pairs、机制当结果）都源于此。因此：

1. **每篇论文先完整读完**，至少覆盖 Abstract、Method、Experiment setup、Results（含表格与图注）、Limitations/Appendix 中与 claim 相关处。
2. 产出 `paper_fact_card`，至少记录：
   - 正式方法名与模块名（如 StarCoder 是 decoder-only LM，StarEncoder 是独立的 encoder-only PII 模型）；
   - 每个实验实际使用的模型 / 数据集 / 比较基线；
   - 关键表号与列含义（claim 的数字若来自表格，必须能定位到行与列）；
   - 论文中 "we / our model / the model" 的指代。
3. **读完才允许开标**；标注记录必须带 `paper_read: true`、`fact_card` 路径、`paper_pages`（实际读过的页码范围）。
4. 全文的用途（2026-11-29 更正）：**解析指代、补足条件与基线、核对数字来源、给出机制/因果说明、确认范围与 hedge 的实际覆盖**。上下文可以支撑 claim 的断言，但只能支撑 claim **已经写了的内容**；不得跨论文挪用，也不得用上下文替 claim 改写法。判定单位见 §0.0。

> 这条是用户 2026-11-28 明确要求：*"如果要使用AI，必须先让AI浏览完完整论文后标注，不然结果容易错。"* 未完成阶段 A 的 AI 标注一律拒收。

### 阶段 B：逐条判定（固定顺序，先命中先定级）

| 步 | 检查 | 命中后的标签 |
|---|---|---|
| 1 | **实体/关系（含强制抄写动作）**：先把 claim 与 evidence 的核心名词短语**逐字**抄到 `claim_np` / `evidence_np` 两个字段，再比对主语（方法/模型）、被测对象、数据集、比较基线是否同一。抄写必须是两段原文的片段，不得概括、不得翻译、不得用同位语替换。 | 任一不同 → `unsupported`；`claim_np` 与 `evidence_np` 不构成同一指称时，即使数字全部对得上也判 `unsupported` |
| 2 | **数字**：核心指标、百分比、倍数、数据集数，是否在 evidence 或其所引表格中逐项成立？ | 缺失、改写、越界 → `unsupported`；正确换算/四舍五入不算错 |
| 2b | **证据错位**：evidence 句与 claim 讲的是不同命题（claim 结论在本文别处成立）。上下文只能检验 claim 真假，不能拿本文别处另一句独立命题顶替 evidence 的支持作用。 | `unsupported`；notes 写「claim 命题见 §x，本 evidence 句不支持」 |
| 2c | **指标覆盖**：`supported` 不要求 claim 覆盖 evidence 的全部指标。claim 只引其中一项（如只报 FID 不报 IS）不降级；只有对所引用指标的量值/方向/范围/强度失真才降级。 | 仅未覆盖其余指标 → 不降级；所引用指标失真 → 按对应维度（D2 / D3 / D4）降级 |
| 3 | **范围/量词**：claim 的 every / all / only / first / SOTA / always，是否被 **evidence + context** 的 some / many / a wide range / six / 单一数据集支撑？上下文明确支撑全量范围的（本文另有实验/表格覆盖全部数据集或基准），不降级。 | 上下文只支撑一部分、主干数字与方向成立 → `partial`；上下文明确相反（"some decline"/"not all"）→ `unsupported` |
| 4 | **因果/机制**：claim 说 X 是 reason / primary source / only cause；**evidence 或同一篇论文的上下文**是否给出因果/机制表述？ | 上下文明确给出因果/机制、且与 claim 强度相称 → `supported`；只有弱因果（contributes / helps / couples）而 claim 抬高为 primary / only → `partial`；上下文也只是描述存在、并列或相关，全篇无因果表述 → `unsupported` |
| 5 | **限定/条件/代价/基线**：① evidence 或上下文是否含 `however` / `but` / `although` / `only` / `sometimes` / `up to`（或等价 hedge：`in most cases` / `typically` / `at most`），而 claim 把该限定删掉、变成单边断言？② claim 是否省略上下文明写的条件、代价、trade-off？ | ① **上下文明确说明该限定不适用于此结论 → 不降级**；否则方向不变、仅被单边化或 hedge 被删 → `partial`（计 1 处，见 §0.5）；evidence 明确相反 → `unsupported`。② 不改变被测对象与基线 → 计 1 处；改变被测对象/基线/结论方向 → `unsupported` |
| 6 | **兜底**：以上都无法判断。 | `cannot_determine`（全表 ≤8，写清缺哪一项；不得用"全文看起来对"代替） |

**禁止的四种放行**：
- "它属于这个模型的一部分"（StarEncoder ≠ StarCoder）；
- "主题相近/同一家族"（不同方法名不能互认）；
- **"上下文里别的方法 / 别实验 / 别的论文能证明"**（claim 只能由**本文**、且指向**同一对象**的上下文支撑；跨对象挪用仍禁止）；
- **"claim 写什么就是 evidence 说了什么"**。`claim_np` 必须逐字取自 claim，`evidence_np` 必须逐字取自 evidence；两者能否互认只由 evidence 原文决定，不由 claim 的措辞决定（"prompt pairs" ≠ "each pair"，见 E1）。

## 0.5 降级计数（预注册，2026-11-28 定死）

"一处降级"不再按感觉数，改为**五个维度各自独立计数**：

| 维度 | 计什么 | 例子 |
|---|---|---|
| D1 实体 | 主语/被测对象/数据集被换、基线被换 | StarCoder ↔ StarEncoder；prompt pairs ↔ mask pairs |
| D2 数字 | 核心指标/百分比/倍数/数据集数不成立 | 94% 写成 96%；"六个"写成"十个" |
| D3 范围 | 量词或覆盖集合被放大/缩小 | six datasets → all public datasets；"wide range" → "every" |
| D4 强度/限定 | 强度被抬高，或 hedge（sometimes / up to / however）被删成断言 | "sometimes upto millions" → "grew to millions" |
| D5 条件/基线 | evidence 明写的条件、代价、trade-off、基线限定被省略 | 只对 fine-only 基线的 50% → 说成"every dataset" |

判定规则：
1. **≥2 个维度各有一处实质降级 → `unsupported`**；
2. **恰好 1 个维度一处 → `partial`**；
3. 同一维度内多次同类偏差（如把 6 个数据集写成 10 个）仍只计 1 处，但 notes 必须写出全部实例；
4. **方向相反、或关键断言在 evidence 中完全缺席 → 直接 `unsupported`，不参与计数**（不因"只错了一处结论"而降到 partial）；
5. **D1 命中即 `unsupported`，不计数**（实体错不是"一处降级"，不进入五维计数）；
6. **比较对象限定归 D5**：single-model entries、without bells and whistles 等比较对象/基线限定，计入 D5 条件/基线维度，与 D3 范围维度各自独立计数，不混作一维。

> **计数基准（2026-11-29）**：五个维度都按「evidence + context 实际支持的范围」计数。上下文明确支撑全量范围、或明确给出机制/因果的，对应维度**不计降级**——不再因为"evidence 单句没说"而降级（这是 Evidence-only 时代的做法，已作废）。

按 §0.5 复核 30 条（**evidence-only 参考口径**，2026-11-29 已降级为参考）：HB-016 由 `partial` 改判 `unsupported`（D3 范围 + D5 基线各一处），HB-042 维持 `partial`（仅 D5 一处）。该 28/30 的对照只对 evidence-only 口径成立；主判据改用 §2 末尾的 **context 基准（rev3）**。

## 1. 三档定义（重写）

| 标签 | 定义 | 边界 |
|---|---|---|
| `supported` | **evidence + 同篇上下文**共同完整支撑 claim 的实体、数字、范围、强度与条件；`claim_np` 与 `evidence_np` 指向同一对象 | 上下文只作补足、不改写 claim；措辞等价（"embeddings over a sample of passages" ≈ "embeddings from a sample of passages"）不降级，但须由原文确认 |
| `partial` | 实体 + 核心数字 + 方向成立，且按 §0.5 计数**恰好 1 个维度一处**实质降级（D3 范围 / D4 强度限定 / D5 条件基线，D1 不参与），且该降级在**上下文实际支持的范围内**成立 | 只允许一处；≥2 个维度有降级 → `unsupported`；同一维度多次同类偏差仍计 1 处但须全数列出 |
| `unsupported` | 任一核心要素不成立：实体/对象/基线被换（D1 命中）、核心数字不符（D2）、方向相反、**上下文全篇也无因果/机制表述**、关键断言在 evidence 与上下文中均完全缺席、claim 属别的论文的方法/结果，或 §0.5 计数 ≥2 个维度 | 不再用"部分正确"折中；核心要素错就是 unsupported；方向相反与断言缺席不参与计数，直接 unsupported |

## 2. 定型示例（E1–E11 中 E4 / E5 / E6 已作废，改由 C1–C3 承接）

| # | 模式 | claim vs evidence | 正确标签 | 本轮对应 |
|---|---|---|---|---|
| E1 | 被测对象被换 | "prompt pairs" vs "自动预测掩码 ↔ 人工修正掩码" | `unsupported` | CAL-01 / HB-043 |
| E2 | 模型名被换 | StarCoder vs §4.3 微调的 StarEncoder | `unsupported` | CAL-11 / HB-036、CAL-15 / HB-054 |
| E3 | 范围放大 | "wide range of benchmarks" → "every retrieval benchmark" | `partial` | CAL-28 / HB-001 |
| E4 | ~~结果说成机制~~ | 只报 FID 3.17，claim 说这是 simplified bound 的功劳 | ~~`unsupported`~~ **作废 → C1** | CAL-10 / HB-038 |
| E5 | ~~并列说成主因~~ | "couples residual compression with denoised supervision" → "primary source" | ~~`unsupported`~~ **作废 → C2** | CAL-21 / HB-066 |
| E6 | ~~证据句无关~~ | 讲 D4RL 任务构成，claim 讲 conservatism threshold | ~~`unsupported`~~ **作废 → C3** | CAL-17 / HB-021 |
| E7 | 条件省略但对象不变 | 50% 是对 fine-only 基线，claim 省略基线并说 every dataset | `partial`（先命中第 3 步） | CAL-18 / HB-042 |
| E8 | 措辞等价 | "sample of passages 的 embeddings" vs "embeddings over a sample of passages" | `supported` | CAL-22 / HB-009 |
| E9 | 单设置说成普适 | T=1000 用于本实验 → "transfers unchanged to every resolution/dataset" | `partial` | CAL-09 / HB-029 |
| E10 | 反向补充被删 | evidence：*"our models do not have competitive log likelihoods … **(our models do, however, have log likelihoods better than** the large estimates annealed importance sampling has been reported to produce for energy based models and score matching**)**"* → claim 只留前半句"不具竞争力"，整段括注被删 | `partial`（第 5 步，D4 一处） | CAL2-15 / HB-034 |
| E11 | hedge 被删成断言 | evidence：*"a huge increase in the value of α (**sometimes upto** the order of millions)"*、*"(**sometimes upto** the order of -1e6)"* → claim 写成"grew to the order of millions"、"underestimated … to about -1e6" | `partial`（第 5 步，D4 一处；两处 hedge 同属一维，计 1 处但须全数列出） | CAL2-18 / HB-082 |

### C1–C3（2026-11-29 新增，取代 E4 / E5 / E6）

| # | 模式 | claim vs evidence + context | 正确标签 | 本轮对应 |
|---|---|---|---|---|
| C1 | 机制说明在上下文里 | evidence 只报 IS 9.46 / FID 3.17，未给因果；同一篇论文的上下文把改进归于 simplified weighted variational bound | 上下文给出机制且与 claim 强度相称 → `supported`；若 claim 抬成 "only cause" 而上下文只说 contributes → `partial`；上下文全篇无因果表述 → 才 `unsupported` | CAL-10 / HB-038（v2 表内为 CAL2-26） |
| C2 | 并列在上下文里被确立 | evidence 只写 "couples residual compression with denoised supervision"；上下文把该耦合列为关键设计 | 强度相称 → `supported`；上下文仍只是并列/贡献而 claim 说 primary → `partial` | CAL-21 / HB-066（CAL2-08） |
| C3 | evidence 句主题邻近、结论在本文别处 | evidence 讲 D4RL / Ant 任务由次优轨迹拼成；claim 断言 CQL 只用少数 conservatism threshold 值、跨 D4RL 免逐任务调参 | 上下文**同一对象、同一命题**地给出该结论 → `supported`；上下文只给 threshold 的定义/取值（不同命题），或 Table 7 显示 adaptive α 显著优于 single α（与 claim 相抵）→ `unsupported`（2b） | CAL-17 / HB-021（CAL2-03）；最终 `unsupported` |

> **C3 的判别句**：上下文必须与 claim 的主语、谓词、结论同一；同一节出现关键词（threshold / task）不等于支持 claim。CAL2-03 的上下文只解释 threshold 的定义与取值，claim 的"只用几个阈值、跨 D4RL 免调参"是另一命题，且 Table 7 反证，故按 2b 判 `unsupported`，不得因为"同节提到 threshold"判 `supported`。

> **`v36_expect` 定义已改（rev3-context-2026-11-29）**：取 **v1 人工标签**（同一人第一遍 `CAL_answers.json`）为底，**纠正三条实体错误**（HB-036 / HB-043 / HB-054 → `unsupported`），其余 27 条保持 v1 原判。它不是独立 gold，只用于检验"规则能否被执行"。
> 这与 §0.5 里 evidence-only 的"28/30 对照"是两套口径：evidence-only 的 r1 / r2 分数**降级为参考**，不再作主判据。E7（HB-042）与 HB-016 在新基准下不再需要"例外登记"，因为基准本身取自 v1。

## 3. 与 v3.5 旧规则的差异（change log）

1. **新增阶段 A 全文预读**：AI 未读完全文不得开标；这是用户 2026-11-28 的新增强制要求。
2. **实体判定收紧**：旧规则第④条已写"实体回指错误 → unsupported，不按主题相近放行"，但载体把它藏在折叠区，实际没被执行（本轮 3 条硬错全部违反此条）。新规把它提到第 1 步，且做成必检项。
3. **范围放大统一为 `partial`**：旧规则在"追加无条件保证/方向相反"时判 unsupported，在其他放大时判 partial，边界不稳。新规用第 3 步一句话切开：仅范围放大 → partial；方向相反或关键断言缺席 → unsupported。
4. **因果/机制单列**：旧规则只说"把机制说成结果 → unsupported"，没有定义"什么算因果表述"。新规要求 evidence 出现因果词；只有弱因果时抬强度 → partial。
5. **~~"全文只用于指代/条件/数字来源，不用于补支持"~~（2026-11-29 作废，见第 10 条）**：这是 evidence-only 时代为压制 CAL-10/17/19/21"读全文后判 supported"而加的禁令，随任务定义更正一并撤销。
6. **`cannot_determine` 收紧**：全表 ≤8，且必须写明缺哪一项；不允许用它逃避实体/数字的硬判断。
7. **第 1 步加 `claim_np` / `evidence_np` 强制抄写**（修订 2）：30 条三代理重测中，AG1 在 HB-043 已正确记下 SAM 的 pairs = 自动预测掩码/人工修正掩码，仍把 claim 的 "Across prompt pairs" 读成 "each pair"，判 `supported`。根因是**claim 端措辞被意译成 evidence 措辞**，与是否读完全文无关。故把"名词短语逐字并排"做成必填字段与第 1 步的前置动作，并新增第四种禁止放行。
8. **第 5 步加限定词触发 + E10 / E11**（修订 2）：HB-034（DDPM）三代理**一致**判 `supported` 而 gold 为 `partial`——evidence 自带 "do, however, have log likelihoods better than …" 反向括注，被 claim 整段删掉。三人独立读完全文仍同错，说明缺的不是阅读而是触发条件。现明确 `however` / `but` / `although` / `only` / `sometimes` / `up to` 及等价 hedge 为第 5 步的触发词。
9. **"一处降级"改为五维独立计数的预注册口径**（§0.5）：原 §5 遗留的"范围 + 条件同时出问题算一处还是两处"不再悬置。D1 实体 / D2 数字 / D3 范围 / D4 强度限定 / D5 条件基线各自独立计数，≥2 个维度 → `unsupported`，恰好 1 处 → `partial`；D1 命中或方向相反/断言完全缺席则直接 `unsupported`、不参与计数。按此 HB-016 由 `partial` 改判 `unsupported`。
10. **任务定义更正为 claim = evidence + context**（修订 3）：新增 §0.0。全文/上下文不再是"只能用于指代、条件、数字来源"的限制用途，改为可用于补足条件与限定、给出机制/因果、界定对象与基线、核对数字；同时保留三条红线（同篇、同对象、只检验不加内容）。连带改动：(a) 第 3 / 4 / 5 步改按上下文实际支撑判，第 4 步"上下文有因果 → supported / 只有弱因果 → partial / 全篇无因果 → unsupported"；(b) E4 / E5 / E6 作废，新增 C1 / C2 / C3；(c) `v36_expect` 改为 context 基准（v1 人工标签 + HB-036/043/054 三条实体纠正）；(d) evidence-only 时代的 r1 / r2 分数降级为参考。
11. **13 条 context 版人工记录完成裁决（定稿依据，2026-11-29）**：13 条记录状态为「用户标签 + owner 采纳 AI 裁决」，不是纯人工盲标；其中 6 条 overwrite：CAL2-08 / CAL2-13 / CAL2-16 / CAL2-17 / CAL2-19 → `unsupported`，CAL2-26 → `supported`。据该记录固化定稿条款 2b（证据错位）、2c（指标覆盖）与 §0.5 两条计数口径（D1 命中即 unsupported、不计数；比较对象限定归 D5、与 D3 范围维度独立计数）。
12. **30 条样本按新定义重跑尚未启动**：排在定稿之后；定稿时点（2026-11-29）尚未启动，结果回收前不得据此宣称 HUMAN_BLIND。

## 4. 执行与审计要求

- **三代理独立**：每个 AI 代理各自读完论文、各自产出 `paper_fact_card`，不得共享或复用他人的阅读结果。
- **每条标注必带七个字段**：`label`、`rule_step`（1–6，命中哪一步）、`claim_np`、`evidence_np`（两段原文的核心名词短语，逐字抄写）、`evidence_quote`（evidence 或上下文中支持/反驳 claim 的原词片段）、`context_used`（true/false：是否查看了 evidence 之外的上下文）、`paper_read`（true/false + fact_card 路径）。用了上下文的，另附 `context_sources`（小节名 / 表号 / 页码）。
- **校验器拒收条件**：缺 `paper_read`/`fact_card`；缺 `claim_np`/`evidence_np`，或其中之一不是对应原文的子串（概括、翻译、改写一律拒收）；`rule_step` 与标签不匹配（如实体错却填 step 3）；`cannot_determine` > 8；30 条测试中实体类错误 > 0；判 `partial` 却列不出唯一的那一处降级维度；判 `supported` 而 `context_used = false` 且 evidence 单句不足以支撑 claim（须复核）。
- **重测门槛**：同一标注者对新规 30 条重测，对 **context 基准**（v1 人工标签 + 三条实体纠正）κ ≥ 0.6；实体类错误 = 0；无法判断 ≤ 8。对 retest gold 的一致率只作参照，不再作主判据（两套任务定义不同，见 `calibration/calibration30_review.md`）。
- **分歧处理**：只裁"命中第几步不同"，不裁"感觉哪个更对"；裁决必须引用 evidence 原词或论文页码。

## 5. 已知未决

- **12 篇全新论文 + 60 个 anchor 还没有种子清单**：本地无带文本的候选池，v3.6 不能只靠复用 v3.5 的 12 篇。
- **人类标注者是否强制全文预读**：AI 已强制；人类目前只要求"未读过该论文则先读"，尚未做成硬门禁。
- **第 5 步已获人类实测确认（2026-11-29 更新）**：30 条三代理重测中第 5 步命中为 0（三代理走的是第 1/3/4 步）；但 context 版 13 条记录中，CAL2-15 由人类自判走第 5 步（D5 强度限定），CAL2-18 经裁决归第 5 步（"sometimes" 被删成无条件断言）。E10 / E11 条款在人类手上可执行，不再是纸面条款。
- **定稿状态（2026-11-29）**：v3.6 已定稿（2026-11-29），版本标识 `v3.6-final`；机制条款以 C1–C3 与 13 条记录中的 CAL2-25 / CAL2-26 为实测定型例。
- **三代理是同族模型**：两两 κ 0.79–0.89 含共享先验成分，且 CAL2-15 三方 100% 一致却与 gold 不符。高一致只能证明"规则可被稳定复现"，不能证明"规则正确"，也不能据此宣称 `HUMAN_BLIND`。

### 已登记的有意分歧（不再视为未决）

| 条目 | 新规 | retest gold | 依据 |
|---|---|---|---|
| HB-042 / CAL2-04 | `partial` | `unsupported` | 仅 D5 一处（比较基线未写明），§0.5 计数 = 1 |
| HB-016 / CAL2-16 | `unsupported` | `partial` | D3 范围 + D5 基线各一处，§0.5 计数 = 2 |

评分脚本已同步（2026-11-29 晚）：`score_calibration30_v2.py` 的 `v36_expect` 读 `calibration/v2/_v36_expect_rev3.json`（版本 `rev3.1-context-2026-11-29`），13 条按键覆盖自 `adjudication/adjudication_13_sp_final.md`；上表两处为 rev3.1 与 retest 的既有分歧，不再是"未登记例外"。rev3.0 基准归档于 `_v36_expect_rev3_r3.0_2026-11-29.json`，更早的 rev2 分数按 r1/r2 归档保留。

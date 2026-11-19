# P8 结果解读与下一阶段规划

- **日期**：2026-11-18
- **基线**：HEAD `c3db117`，工作树未 commit
- **证据基准**：`reports/p8-closeout-p8-real/verification.md`、`reports/bench-p8-round4/scorecard.json`、`docs/evaluation/citation-support-full/citation_support_full.md`、`docs/evaluation/2026-11-17-p8-baseline-ab.md` §8
- **结论**：P8-v1 已完成“测量管线”的验证，但**尚未建立可比较的研究质量结论**。下一阶段不应继续补 scorecard 空格，而应先解决“测的东西是否成立”。
- **2026-11-18 执行更新**：P0 artifact 审计、P1 50 条互盲校准、P1b 16 条分歧第三裁决已完成。校准 agreement **68.0%**、Cohen's κ **0.3025（<0.60）**，P1 门禁**不通过**；但 P1b 显示 judge A 更接近第三裁决（**10/16=62.5%** vs 子 agent **2/16=12.5%**），16/16 分歧都不是干净的 supported 对（14 条片段/表格 + 2 条证据错配）。因此低 κ 首先是 **claim 构造失败 + 子 agent 过度 supported**，不是 judge A 普遍判错；`citation_support` 仍降级为筛查。详见 `docs/evaluation/2026-11-18-p8-p0-p1-execution.md` 与 `2026-11-18-p8-citation-calibration.md`。

---

## 0. 结论先行

1. **真实跑通已成立**：5/5 run `COMPLETED`、15 次 LLM 调用、33,525 input / 104,925 output / 138,450 total tokens、5 条 `CONCLUSION_BASIS`、15/15 scorecard `MEASURED`。这说明 bench → provider → describer → supervisor → metrics 的链路已经真实工作。
2. **但现有高分大多是“构造性高分”**：`0/110` unsupported 是 major-claim 分母且 claim 多为逐字抽取；`1007/1007` 是 locatability（引文定位），不是“证据支持主张”；`15/15` facts 是抽取式覆盖，concat 对照同样 15/15；`conclusion 2/2` 是 2 句聚合计数散文，不是结论级追溯。**P0 artifact 审计进一步显示：round4 的 921 条 SUPPORTED claim 全部与 evidence 原句相同（921/921；按 1,004 条全部 claim 计为 91.73%）。**
3. **当前产物更像“claim 账本”，不是“研究 memo”**：`aioir_001` 的 memo 有 **217 个 Finding、217 条 Claim、209,307 字符**；baseline A/B 的报告正文只有 **3,400–4,400 字符、27–30 条 claim**。两者不是同一种交付物，直接比较 completeness / claim 数没有意义。
4. **因此 P8 的正确状态是 `PARTIAL / diagnostic complete`**：它证明了系统能跑、能记账、能落证据；它还没有证明 ResearchOS 比 baseline 更好，也没有证明“证据支持主张”在科学意义成立。
5. **建议的下一步**：冻结 P8-v1 作为“仪表盘校准版本”，不再为 round4 补 39 次 citation 判官；先做 **artifact 分离 + 指标有效性审计**，再用同一模型 `deepseek-flash` 重跑 baseline，最后进入 P9“report-level evaluation”。

---

## 1. 证据盘点：哪些可以当结论，哪些只能当管线证据

| 证据 | 真实程度 | 能说明什么 | 不能说明什么 |
|---|---|---|---|
| 5/5 `COMPLETED`，15 次真实 LLM 调用 | **真实运行** | 端到端链路、provider 接入、supervisor 调度可用 | 输出质量高低 |
| 33,525 / 104,925 / 138,450 tokens，5/5 `complete=true` | **真实 usage** | token 采集、缺字段三态、budget 落库可用 | USD 成本；`cost_usd=0.0` 只是占位 |
| 5 条 `CONCLUSION_BASIS`，5/5 `2/2` | **真实事件 + 近退化指标** | sidecar 能在生命周期收尾写出，memo 字节未变 | 结论句是否真的由 claim 支撑；2 句聚合句不足以做 traceability |
| `citation_support` 921 条，strict 92.18% | **真实模型标注** | 判官链路、双判一致性、错误证据敏感性可用 | 科学真值；98.59% 的 claim 与 evidence 逐字相同，严格率有构造上限；无真人复核 |
| `method_acquisition` 18/18 | **模型标注 + 种子** | 6 篇种子的 L1/L2/L4 可被识别；L3 可标 `CONFIG_GATED` | 判别力；18/18 全是 present，没有 absent/ambiguous 负例；不能当质量优势 |
| `0/110` unsupported | **构造性主指标** | major claims 中没有带 dB/% 且非表片的未支撑项 | 一般 claim 质量；83/1004 all-claim unsupported 是 8.26%；concat 对照也是 0，因为它逐字复制 |
| 1007/1007 locatability | **结构校验** | 引文能回到 chunk + 精确字符偏移 + 已核验 source | 证据是否支持 claim；这是“找得到”，不是“说得对” |
| 15/15 facts | **抽取式覆盖** | 任务要求的 3 个事实能在输出中找到 | 综合报告质量；concat 也 15/15，RAG 只有 1/15，说明它主要测“有没有把原句拿出来” |
| `conclusion 2/2` | **近退化** | 每 run 有 2 句结论，且都能在 basis 里找到 | 结论是否覆盖关键claim、是否可审计；当前结论只是聚合计数 |
| `cost_usd=0.0` | **占位** | 预算字段存在 | 真实 USD；未配 `price_per_million` 时不能读成零成本 |
| Baseline A/B 20/20 `MEASURED` | **真实历史 run，但不同模型** | 完整 prompt 下 A 全语料、B chunk 检索都能跑 | 与 ResearchOS 直接比较；A/B 是 `deepseek-v4-pro`，ResearchOS 是 `deepseek-flash`，跨模型不可比 |

---

## 2. 数字背后的四个结构性问题

### 2.1 交付物错位：claim 账本 vs 研究 memo

- `aioir_001`：**217 个 Finding、217 条 Claim、209,307 字符**，每条 claim 都带 scope、conditions、status、evidence。
- Baseline A/B：**27–30 条 claim、3,426–4,399 字符**的短报告。
- 这意味着：
  - ResearchOS 的 `memo_chars` 不是“报告长度”，而是“claim 账本长度”；
  - `completeness` 在 ResearchOS 上测的是“账本里有没有原句”，在 baseline 上测的是“短报告有没有覆盖事实”；
  - 把 `1004 claims` 与 `30 claims` 放在同一张表里比较 claim 级指标，分母不可比。
- **判断**：在定义“最终交付物”之前，P8 的很多横向比较没有意义。

### 2.2 支持率被构造抬高：claim 与 evidence 逐字相同

- `claim_text == evidence_text`：round3 为 **908/921 = 98.59%**；**round4 P0 审计为 921/921 条 SUPPORTED claim 全部相同（921/1,004 = 91.73% 全部 claim）**。
- 这表示大多数“claim”就是把 evidence 句子原样搬进 claim 字段；`citation_support` 的高分主要证明“引文就是被引句”，不是“证据支持一个更抽象的科学判断”。
- 错误证据对照 50/50 只证明判官能拒绝“明显错误证据”，不能证明它能处理“同主题但不足以支撑”的 hard negative。
- **判断**：`citation_support` 可以作为“引文一致性”指标，不能作为“科学支撑度”指标；除非引入真正的综合 claim 和 hard negatives。

### 2.3 主指标的分母和对照都不具判别力

- `0/110` 只算 major claims；83/1004 的 all-claim unsupported 是 8.26%，两者不能互换。
- `control_concat` 的 unsupported 也是 0，因为每条 claim 都是原句；`citation_locatability` 也是 100%，因为引文就是句子本身。
- `control_concat` 的 completeness 也是 15/15；`control_rag` 只有 1/15。说明当前 completeness 更像“抽取覆盖”，不是“研究综合”。
- **判断**：一个指标如果连“把原文全部倒出来”的对照都能拿满分，它就不能单独作为质量 KPI。

### 2.4 结论层、方法层、矛盾层都还太薄

- `conclusion_claim_coverage`：5/5 都是 `2/2`；每 run 结论段只有 2 句聚合计数散文。它测的是“结论句数量覆盖”，不是“结论主张有没有 claim 支撑”。
- L3：9 条局部拒收（4 `METHOD_POINT_UNLOCATABLE` + 5 `METHOD_DESCRIPTION_REJECTED`），说明方法抽取仍有可观测的失败面；但 scorecard 里 `method_acquisition` 仍是 `NOT_MEASURED`，失败没有进入质量分母。
- `contradiction_recall`：真实语料 0 个正例，`NOT_ESTIMABLE`；夹具 26 对不能当 real recall。
- P6 检索：`fact_chunk_hit_rate = 3/15 = 0.2`；12 条是“正文有短语但 top-24 没覆盖”，0 条语料缺词，3 条 k=6 已命中。检索/排序是 B 的瓶颈，不是语料问题。
- **判断**：结论、方法、矛盾、检索四个层都还没有形成可比较的质量信号；当前只能报告“有没有跑”，不能报告“好不好”。

---

## 3. P8 当前应如何定位

### 建议的定位

> **P8-v1 = 评测仪表盘 v1（diagnostic complete），不是 ResearchOS 的质量结论。**

- 已完成：真实 provider 接入、token 记账、conclusion sidecar、citation 判官链路、method 种子审计、B 检索层离线评测、baseline A/B 两轮历史结果。
- 未完成：round4 的 `citation_support` / `method_acquisition` scorecard 格、`contradiction_recall` 正例、USD 实价、真人 citation 复核、report-level synthesis 评测。
- 不建议把 P8 直接标 `DONE`；也不建议为了把 15/15 填满而再花 39 次判官调用。当前缺的不是数字，是**指标有效性**。

### 三个可选路线

| 路线 | 做法 | 成本 | 风险 | 建议 |
|---|---|---|---|---|
| A. 填满 P8 scorecard | 对 round4 1004 claims 重新生成 packet，跑 921 判官 + 200 双判 + 50 对照；补 method/USD/contradiction | 约 39 次判官调用 + 人工 | 大概率复现 round3 的构造性高分，仍不能证明质量 | **不推荐作为下一步** |
| B. 冻结 P8，转 P9 有效性 | 先做 artifact 分离、hard negative、same-model baseline、report-level metric | 低/中，先离线后小 API | 需要重新定义指标，短期没有“漂亮分数” | **推荐** |
| C. 继续扩任务和模型 | 多任务、多模型、多轮 | 高 | 分母和口径继续漂移，结论仍不可比 | 放到 P9 之后 |

---

## 4. 下一阶段目标：从“跑通”转向“测得准”

### 4.1 目标陈述

P9 的目标不是“让分数更高”，而是建立一套**能区分 ResearchOS、抽取式对照、单次 LLM baseline**的评测：

1. **交付物定义清楚**：claim ledger 与 research memo 分开，分别评分。
2. **同一模型、同一分母**：baseline 与 ResearchOS 都用 `deepseek-flash`；不能拿 v4-pro 历史结果直接比。
3. **指标不能被构造刷满**：逐字复制、全量倒出、空结论都必须能被扣分。
4. **失败可见**：L3 拒收、检索未命中、无证据 claim、超长输出都要进入报告。
5. **成本可算**：token + USD + 每覆盖一个 fact 的成本。

### 4.2 两条产物线

| 产物 | 内容 | 主要指标 | 不应该做什么 |
|---|---|---|---|
| `claim_ledger` | claim、evidence、source、offset、status、conditions | claim precision、locatability、traceability、unsupported rate、重复率 | 不要把它当“报告”算字数或可读性 |
| `research_memo` | 面向人的综合叙述，结论句带 claim id / citation | fact coverage、conclusion support、citation support、长度/冗余、可读性 | 不要用 claim 账本长度冒充报告长度 |

> 现在 `memo` 实际是 ledger。P9 必须先决定：是继续把 ledger 叫 memo，还是新增一个真正的 report 生成层。若不做这一步，report-level 指标无法成立。

---

## 5. 最小可执行计划（按优先级）

### P0：冻结与审计（0 次 API，约 0.5–1 天）

1. 在 `docs/evaluation/2026-11-18-p8-reflection-and-plan.md` 固化本结论；P8 状态保持 `PARTIAL`。
2. 对 5 个 round4 memo 做离线审计：
   - claim 数、Finding 数、memo 字符数；
   - `claim == evidence` 比例；
   - 重复 claim 比例（按 normalized text）；
   - 每个 fact 对应 claim 数；
   - 结论句数 / 结论 claim 覆盖。
3. 抽 20 条 claim 人工读一遍，判断“这是 claim 还是原句搬运”；抽 5 条 conclusion 判断“是否只是计数”。
4. 产出 `reports/p8-closeout-p8-real/artifact_audit.json` + 一页结论。
5. 修正 scorecard 的语义噪声：`cost_usd=0.0` 不应标成 `MEASURED`；建议改为 `NOT_MEASURED` 或 `PLACEHOLDER`（这是口径修正，不是伪造数字）。

**验收**：不调用任何 API；所有数字可从现有 memo/scorecard 复算。

### P1：校准判官与 baseline（小 API，约 1 天）

> **执行状态（2026-11-18）**：50 条互盲标注已完成，agreement 68.0%、κ=0.3025 <0.60，**门禁不通过**；P1b 第三裁决显示 judge A 10/16 vs 子 agent 2/16，根因是 claim 片段/表格化，不是 judge 全面失败。same-model baseline 尚未跑（需要 key 与小 API 预算）。

1. **真人/半真人校准**：从 921 条里抽 30–50 条（supported / partial / unclear / unsupported 各若干），人工标 4 类；与 `deepseek-flash` 判官对比，算 agreement / κ。
   - 若 κ < 0.6：判官只能做筛查，不能当主指标。
   - 若 κ ≥ 0.7：保留判官，但报告仍标 `model-annotated`。
2. **hard negative 对照**：不只做“错证据”，还要做“同主题、同术语、但不足以支撑该 claim”的证据；当前 50 对太容易。
3. **same-model baseline**：用 `deepseek-flash` 重跑 Baseline A/B（同 5 任务、同 prompt、2 轮）；不再引用 v4-pro 的 20 条做新比较。
4. **USD 价目表**：配置 `price_per_million`（input/output 分开），把 `cost_usd` 从占位改成实价；同时报告 `tokens per supported claim` / `tokens per covered fact`。

**验收**：baseline 与 ResearchOS 的 `cost.model` 都是 `deepseek-flash`；报告明确“同模型才可比”。

### P2：指标 v2 与任务矩阵（离线为主，约 2–3 天）

> 规格已单独落盘：`docs/evaluation/2026-11-18-p8-p2-report-ledger-spec.md`；2026-11-18 已实现并落真实产物：`docs/evaluation/2026-11-18-p8-p2-implementation.md`、`reports/p8-closeout-p2/`。核心是 `ClaimLedger` 与 `ResearchReport` 分离，ledger 只作诊断、report 才可与 baseline 横比；`table_fragment` / `figure_caption` / `truncated` 不进入 report 分母。

1. **Report-level 指标**：
   - `conclusion_support`：结论句 → claim id → evidence；没有 claim id 的结论句记 0。
   - `report_citation_support`：只判报告正文中的引用，不判 ledger 全量。
   - `report_fact_coverage`：critical fact 是否出现在 report（不是 ledger）。
   - `redundancy` / `length_budget`：重复 claim、每 fact 字符数、报告长度上限。
2. **Ledger-level 指标**：
   - `claim_precision`（抽检）、`claim_evidence_identity`、`duplicate_rate`、`unsupported_rate`（分 major/all）。
3. **Hard tasks**：
   - 3-source（现状）、10-source、冲突源、缺事实、长文档；
   - 每类至少 2 个任务，避免 5 个任务全是“3 篇短文”。
4. **Contradiction**：构建 10–20 对已知正例；没有正例就把 `contradiction_recall` 从主评分移除，只作附录。
5. **Method**：补 absent / ambiguous 负例；L3 要么启用 describer，要么明确 `CONFIG_GATED` 不进主分。

**验收**：每个指标都有“能被对照刷满”的反例测试；没有构造性 100%。

### P3：P9 正式 run（门禁后执行）

- 同一模型 `deepseek-flash`；
- Baseline A/B、concat、RAG、ResearchOS 四类；
- 2 轮重复；
- 先人工校准，再模型判官；
- 报告同时给 `quality`、`cost`、`failure events`、`denominators`。

---

## 6. 决策门与停止条件

| 门 | 问题 | 不通过就停止/降级 |
|---|---|---|
| G1 artifact | 最终交付物是 ledger 还是 report？ | 未定义前不做 report-level 比较 |
| G2 judge | 人工校准 κ 是否 ≥ 0.6/0.7？ | **当前 judge-vs-subagent κ=0.3025，不通过**：判官只做筛查，不做主指标；P1b 第三裁决 10/16 vs 2/16 表明根因在 claim 构造，需先清 claim 再做独立真人裁决 |
| G3 construction | `claim==evidence` 是否仍 >90%？ | 是：`citation_support` 只作“引文一致性”，不作“科学支撑”；P0 为 921/921 |
| G4 baseline | baseline 与 ResearchOS 是否同模型、同任务、同分母？ | 否：不做优劣结论 |
| G5 discriminative | concat / RAG 是否能被指标区分？ | 否：指标没有判别力，先改指标 |
| G6 cost | USD 价目是否配置？ | 否：只报 token，不报 USD；不能写 0 成本 |

---

## 7. 明确不建议做的事

1. **不要为了填 round4 的 citation 格再跑 39 次判官**：round3 的 921 条已经说明构造性上限；再跑大概率得到相似数字，信息增益低。
2. **不要把 1004 claims 与 baseline 30 claims 直接比**：分母、产物、模型都不同。
3. **不要把 `0/110` 当质量结论**：它是 major-claim 构造性分母；83/1004 才是全 claim 边界。
4. **不要把 `memo_chars` 当报告长度**：它现在是 claim 账本长度；`aioir_001` 有 217 个 Finding、209k 字符。
5. **不要跨模型比较**：v4-pro 的 baseline 历史结果保留标签，但不能与 flash 的 ResearchOS 结果直接比。
6. **不要在 P8 未完成时宣布 DONE**：当前应写 `PARTIAL / diagnostic complete`。

---

## 8. 一页结论

- **P8-v1 的真实成果**：真实 LLM 主流程跑通、token 记账完整、conclusion sidecar 落库、citation 判官链路可用、method 种子审计可用、B 检索层有离线归因。
- **P8-v1 的真实局限**：claim 是逐字抽取、memo 是 claim 账本、结论是 2 句聚合、对照可被构造刷满、baseline 跨模型、矛盾无正例、USD 无实价；**P1 50 条校准 κ=0.3025；P1b 显示 16/16 分歧均为片段/表格/证据错配，低 κ 根因是 claim 构造，citation 判官仍不能作主指标**。
- **下一步不是“补数字”，而是“换问题”**：从“分数是多少”转为“这个分数是否测量了 ResearchOS 的差异化价值”。
- **推荐路线**：P0 离线审计（已完成）→ P1 判官/同模型 baseline 校准（标注已完成，κ 未过关；baseline 待 key）→ P2 指标与任务 v2 → P3 P9 正式 run。
- **当前状态**：P8 保持 `PARTIAL`，工作树未 commit；本轮不发起新的真实 API 调用。

---

## 附录：证据索引

- `reports/p8-closeout-p8-real/verification.md`：round4 真实 run、token、conclusion、L3 事件、边界。
- `reports/p8-closeout-p8-real/evidence.json`：5 个 run 的独立聚合。
- `reports/bench-p8-round4/scorecard.{json,md}`、`bench.db`、`memos/`：round4 产物。
- `docs/evaluation/citation-support-full/citation_support_full.{json,md}`：921 条真实 citation 判定。
- `reports/p8-closeout-p1-real/audit.json`：citation 覆盖/关系独立审计。
- `reports/p8-closeout-p3|p4|p6/verification.md`：token、conclusion、B 检索层验证。
- `docs/evaluation/2026-11-17-p8-baseline-ab.md` §8：baseline A/B 两轮历史结果与 §8.5 模型口径。
- `docs/evaluation/2026-11-17-p8-closeout-status.md`：六项状态总表。
- `docs/evaluation/2026-11-17-p8-unmeasured.md`：未测项与边界。

# ResearchOS — 架构说明（Architecture Snapshot）

> **用途**：当前架构的一目了然快照，随项目进展时刻维护。
> **权威计划**：`ResearchOS-Implementation-Plan.md`（v1.1，另有 HTML 版）。本文件只沉淀"当前事实 + 决策"，不复制计划全文。
> **维护规则**：架构或进度每次变化，必须同步更新本文，并在文末「维护记录」追加一行；人类方向性决策记入 `human_decision.md`。

---

## 当前状态（2026-11-17 · P8 离线计分器完成）

- **阶段**：P0–P7 ✅ · **P8 Evaluation PARTIAL**（离线 scorecard 完成；Baseline A/B 待 LLM 凭据）
- **验收结果**：`pytest` 571 passed / 2 skipped（+2 opt-in 真实网络）；P8 五任务 `local`：15/15 facts、0/110 unsupported major、1007/1007 引文可定位；两类对照 concat 15/15（5,632 claims）、rag 1/15
- **格式覆盖**：PDF · Markdown · README · HTML（含 ar5iv 全文；公式回声已净化）
- **实测口径**：留出集 20 篇 / 13871 块 / 4814 证据 / 1173 主张（1075 支撑）；P5 候选对 1049 → 判定 30（真矛盾 0，预期）；夹具 26 对全通过
- **下一步**：Baseline A/B（需 LLM 凭据）· citation-support 抽样标注 · 6 篇 L1–L4 冻结标注
- **P8 的诚实边界**：主指标 `unsupported_claim_rate` 因 claim 全为逐字抽取而恒 0，本轮不判别；
  source coverage 在 local 模式 `NOT_APPLICABLE`；memo 总量 899k 字符 > concat 812k；
  Baseline A/B、citation support、method acquisition 均 `NOT_MEASURED`
  （`docs/evaluation/2026-11-17-p8-benchmark.md`）
- **P5 的诚实边界**：真矛盾在真实语料上不可观测；夹具标注与规则同源，100% 只能当回归锁；
  代码审查发现并修了白名单门控、run 作用域泄漏、可复现 harness 等 6 项，剩余 5 项待办见
  `docs/evaluation/2026-11-13-p5-review.md`

## 架构定位

> 可度量、可追溯的技术/科研研究系统：结论 → 主张 → 证据 → 权威来源，链断即标 unsupported。
> **reliability · measurability · traceability 优先于 autonomy**；不做聊天机器人，不做多智能体角色扮演。

## 核心不变量（6 条）

1. 证据 ≠ 主张：Source/Evidence/Claim/Hypothesis/Decision 永不合并（P2 新增第三种对象 **SourceCandidate**，同样不可冒充证据）
2. 主要结论必可追溯：finding→claim→relation→evidence→chunk→source version→位置；**证据无位置即拒收**（P3）
3. 状态显式持久化（17 类，含候选、分块、定量证据），聊天记录不是主状态
4. 数据库是唯一事实源，LLM 只收受控上下文视图
5. 确定性代码优先于 LLM（P2 规范化/聚类/核验、P3 分块/偏移/定量抽取全部零 LLM）
6. 评估从第一天开始：能力上线即带 fixtures + 可测测试

## 技术栈

Python 3.12+（conda `reOS` 环境）· FastAPI · Pydantic v2 · SQLAlchemy · SQLite · pytest · httpx · PyMuPDF
（避免：Neo4j / 向量库 / agent 框架 / 队列 / 复杂前端 —— 直到有可度量需求）

## 领域模型（8 个对象）

`ResearchQuestion` · `ResearchWork`（一作多版本）· `SourceVersion`（verified + `source_tier`）· **`SourceCandidate`（发现候选，独立表）** · `Evidence`（必带来源位置）· `Claim`（6 状态 + 4 置信标签）· `ClaimEvidenceRelation`（5 类关系）· `ContradictionAssessment`（5 类关系）

## 包结构（P2 `sources/` · P3 文档与证据层 · P4 主张层）

| 模块 | 职责 | LLM？ |
|---|---|---|
| `sources/normalize.py` | DOI / arXiv / 标题 / 作者纯函数规范化、相似度 | 否 |
| `sources/query.py` | 确定性关键词查询生成（+1 survey 变体） | 否 |
| `sources/providers.py` | `SearchProvider` 协议 + arXiv/Crossref/OpenAlex/Fixture；解析函数与传输分离 | 否 |
| `sources/resolver.py` | 候选聚类 → canonical work、版本合并、歧义拒绝合并 | 否 |
| `sources/verification.py` | verified 四条件 + `SourceTier` 标注 | 否 |
| `sources/discovery.py` | 纯发现循环：预算钩子、故障容错、候选去重 | 否 |
| `documents/loader.py` | PDF / Markdown / README 加载 + 后缀分派 | 否 |
| `documents/html.py` | HTML 加载（stdlib parser；优先 `<main>`/`<article>` 内容） | 否 |
| `documents/chunks.py` | 溯源分块（page/section/chunk_index/content_hash） | 否 |
| `research/evidence_extractor.py` | 原文区间切句 → 证据 + 精确 char 偏移 + `has_location` 校验 | 否 |
| `research/quantitative.py` | 定量证据抽取（指标/数值/数据集/对照/单位 + 无指标词 delta） | 否 |
| `research/scope.py` | 块级 task / dataset 继承（章节标题 + 节内首个点名句），带 provenance | 否 |
| `research/claims.py` | 主张 identity 七维、合并门槛、状态与质量 flag | 否 |
| `research/claim_builder.py` | identity → 分组 → 每条证据一条 SUPPORTS | 否 |
| `research/lexicon.py` | 数据集 / 指标 / 任务词表 + 第三方标识 | 否 |

## 流水线（v4）

```
Question → 查询生成 → Provider[] → SourceCandidate → 规范化 → 去重/合并
        → canonical Work + SourceVersion[] → 核验
        → 加载（PDF/MD/HTML/README）→ 分块（落库）→ 证据（精确偏移 + 位置校验）
        → 定量证据 → 块级 scope → 主张 identity → 合并 → 状态/质量 flag
        → 关系 → 矛盾 → Memo（Scope / Conditions / Grounding / Kept Separate）
```

## 编排

9 种任务类型 · Run 状态机 `CREATED→…→COMPLETED`（含 FAILED/PAUSED）· 动态任务图，允许回退搜索
Supervisor 独占预算（`search_calls` / `sources_discovered`）与事件；provider 失败记 `FAILURE` 而不中断整轮。

## 架构决策（ADR）

| ID | 决策 | 状态 |
|----|------|------|
| ADR-001 | 以计划 v1.1 为权威基线 | ACTIVE |
| ADR-002 | 技术栈：Python 3.12+/FastAPI/Pydantic v2/SQLAlchemy/SQLite/pytest/httpx/PyMuPDF；不加重基建 | ACTIVE |
| ADR-003 | 数据库为唯一事实源（轻量 ResearchRun + 受控 ContextView） | ACTIVE |
| ADR-004 | 确定性代码优先；prompt 版本化 | ACTIVE |
| ADR-005 | 按 17 步开发顺序推进，不跳 Step 17 | ACTIVE |
| ADR-006 | 先垂直切片（本地论文），再接实时搜索 | ACTIVE（P1 已满足，P2 接续实时搜索） |
| ADR-007 | 评估前置，首要指标 unsupported claim rate | ACTIVE |
| ADR-008 | W1 实现细节：LLMProvider 协议 + 确定性启发式 extractor/claim builder；SourceVersion/Claim 加 run_id；句子切分保护小数点 | ACTIVE |
| ADR-009 | 源层独立为 `sources/` 包；候选落独立表 `source_candidates`，结构上杜绝摘要变证据 | ACTIVE |
| ADR-010 | 测试默认离线：录制真实报文 + `httpx.MockTransport` 回放；真实网络测试由 `RESEARCHOS_NETWORK_TESTS=1` 开启 | ACTIVE |
| ADR-011 | SQLite 用幂等加列迁移（`PRAGMA table_info` + `ALTER TABLE`），暂不引入 Alembic | ACTIVE |
| ADR-012 | 标题相似但作者冲突时**不合并**，标 `SOURCE_IDENTITY_AMBIGUOUS`（宁可多一个 work，不制造错误身份） | ACTIVE |
| ADR-013 | arXiv 查询不用整句短语（会零召回），改为逐词 AND，并取头部 2 + 尾部 3 词元（句中修饰词如 "help/ordinary" 会把交集打到 0）；实测三种问题 33/48/168 条且首条相关 | ACTIVE |
| ADR-014 | HTML 用标准库 `html.parser`（偏差于计划 §5 的 bs4），规则：跳过 script/style/nav/footer/header/aside/form，存在 `<main>`/`<article>` 时只收其内部块；真实 arXiv abs 页验证可用，若遇到 readability 级需求再引入 bs4 | ACTIVE |
| ADR-015 | 分块必须落 `chunks` 表：`Evidence.chunk_id` 若指向未持久化的块，追溯链在进程结束即断 | ACTIVE |
| ADR-016 | 定量证据独立成表（`evidence_id + seq` 复合标识），抽取用确定性正则；单位按数值**紧邻**判定，避免给 SSIM 误标 dB | ACTIVE |
| ADR-017 | 位置缺失的证据不入库，记 `CITATION_LOCATION_MISSING` 事件并写入 warnings（§2.2：链不完整必须显式标记，不得静默通过） | ACTIVE |
| ADR-018 | 证据必须是**完整句子**（结尾为 `.!?`，允许其后紧跟引号/括号）。网页里大段导航标签是"长而无句界"的文本，任何长度阈值都拦不住，只有句界判据能把它与散文分开；实测 arXiv abs 页 19→10 条证据，偏移仍逐字成立 | ACTIVE |
| ADR-019 | 追溯类输出（`claims`、`sources`、`inspect-claim`）一律按 `run_id` 作用域查询，禁止全库 `list_all()` 兜底；跨 run 聚合会让一个研究问题的结论混进另一个的审计链 | ACTIVE |
| ADR-020 | 主张的 task / dataset 从**块级上下文**继承（章节标题 + 节内首个点名句），不只从句子抽。实测：10 篇文档 215 条主张，单句完整 identity 命中 0 条；task 单句 17%、继承标题后 50% | ACTIVE |
| ADR-021 | `value_bucket` 进入 identity，数值不一致不合并。合并同键异值会让一条主张内部出现两个矛盾数值，P5 的"比较两条主张"输入模型就再也看不到这个分歧——去重成功、矛盾信号被消灭 | ACTIVE |
| ADR-022 | `UNSUPPORTED` 只表示"无支撑证据"（推测/未来工作）；"有证据但数值未结构化 / 范围不可判定 / 比较无对照"一律 SUPPORTED + LOW + 命名 flag。否则 unsupported 会退化成"低置信度"的同义词 | ACTIVE |
| ADR-023 | **参考文献章节整节剔除**（`References` / `Bibliography`，含罗马数字或阿拉伯数字编号变体）。20 篇留出集里 bibliography 贡献 1889/6703 条证据（28%），28 条还成了主张（`[13] Hadsell, R., …`）。参考文献条目是**别人的标题**，不是本文论断；附录不剔除（含真实实验） | ACTIVE |
| ADR-024 | task 增加**文档级兜底**：章节标题不含任务名时，取文档自身的 task，**优先从摘要读**（后续章节可能研究第二个任务，不能反过来定义论文）。dataset 不做文档级兜底——那是猜不是 scope。20 篇实测：task 有值 11% → 98% | ACTIVE |
| ADR-025 | 推断出的 `self` 主语标记 `subject_inferred`，但**不改变合并键**（flag 是 provenance 不是 identity）。留出集 459 条 self 中 409 条为推断（**P5 重测为 476 / 425**，见维护记录），抽样 12 条仅 2 条真是 `our method`；默认保留（绑文档 id，不会跨文档合并），但下游需能区分"本文声称"与"本文假设" | ACTIVE |
| ADR-026 | `direction` 改为四值，语义是**主张对质量的结论**而非数值移动：`UP`（声称变好）/`DOWN`（声称变差）/`LEVEL`（明确说没有改善）/`None`（只报数值）。`reduce`/`increase` 按**宾语极性**定性（`reduces error`→UP，`reduces PSNR`→DOWN）；否定式先判（`fails to improve`→LEVEL）。旧三值把 `achieves/reaches/reports` 归入 `LEVEL`，留出集 196 条 LEVEL **全部**是这种形式，导致「提高 PSNR」与「报告 30 dB」被判成相反方向。代价：合并门槛 111→73（direction 无值不再满足门槛） | ACTIVE |
| ADR-027 | 实验条件扩为四类（`backbone`/`degradation`/`baseline`/`training`），每类**最多一个值**、**不设默认**、值小写归一；并允许**块级继承**（heading → 节内首个提及），继承必须记 provenance。单句覆盖 2.6% → 四类 13.4% → 加继承 69.1%（heading 仅 5.1%）。继承是"本节有人这么说过"，不是"这条主张用了它" | ACTIVE |
| ADR-028 | 条件相等**分两级**（见 HD-014）：provenance 为 `sentence`/`heading` 时可支持 `TRUE_CONTRADICTION`；为 `section-first-mention` 时不可，降 `INSUFFICIENT_EVIDENCE`。错误是不对称的——继承条件**不相等**仍可否证相同，只有**相等**不可信。用"跳过对比句"的正则收窄只能从 69.1% 降到 62.9% 且会误跳正常设置段，故在判定层而非抽取层区分 | ACTIVE |
| ADR-029 | 配对键为 **subject + task**，不要求 dataset 相同：计划 §17 的 scope 差异范例两条主张 dataset 不同，要求 dataset 相交会让该范例不可配对。`self@` 只允许同一文档内配对（两篇论文的"our method"是两个方法），且需双方都有 dataset 与 metric（预过滤 6177→16）。`MAX_PAIRS=50_000`，截断必须报截断前总量与覆盖率 | ACTIVE |
| ADR-030 | 矛盾评估落库**按 run 作用域**（承接 ADR-019）：`(claim_a_id, claim_b_id)` 唯一索引、`list_by_run` 读取、`replace_for_run` 先删后写使重跑收敛；跨 run 主张对拒收（`cross_run_pair`）。行 id 原为 `con_<a[:10]>_<b[:10]>`，截断会让两对不同的主张撞主键；2026-11-14 起改为 `con_` + sha1 摘要前 16 位（ADR 见维护记录），唯一性仍声明在列上而不是靠主键 | ACTIVE |
| ADR-031 | P5 的矛盾判定用**确定性级联**，不走 LLM，尽管计划 §2.5 把 contradiction judgment 列在「LLM 适用场景」里。理由：判定输入是已落库的七维 identity，输出是五选一的关系，取值空间可枚举；确定性实现让同一输入必然得出同一结论，也让「这条为什么被判成矛盾」能在代码里逐行指出。换 LLM 的入口留在 `ContradictionAssessor` 协议上，P8 需要时替换实现，supervisor 不用改 | ACTIVE |
| ADR-032 | 评估工具放 `scripts/`（`holdout_claim_quality.py`、`holdout_contradiction_quality.py`、`evaluate_contradiction.py`、`compare_annotation_sheet.py`），不建计划 §6 里的 `evaluation/` 包。理由：四者都是离线一次性分析，不被 runtime 引用；建包会把它们变成公开 API，需要版本与稳定性承诺，而当前没有第二个消费者 | ACTIVE |

| ADR-033 | `QuantitativeEvidence` 的**单位**从 `protocol` 拆出为 `unit`（见维护记录 2026-11-15）。计划 §15 给 `protocol` 的语义是**评测协议**，而实现把 `dB`/`percent` 存在该字段里：`value_bucket` 因此产出 `dB:0.44` 这类「伪协议」标签，`inspect_claim` 也把单位当协议报给调用方。拆分**不改变**任何渲染输出与 `value_bucket` 标签（ADR-021 的合并键稳定），`protocol` 在 S4 之前保持为空——空字段比如实标注的错字段更容易被发现 | ACTIVE |
| ADR-034 | 方法获取的 L1/L2/L4 走**确定性**模式（设计 §6），L3 描述留给 LLM（S3）。理由：名字/组件/设置是模式匹配，同一篇文档必须得出同一结果，否则 `MethodProfile` 无法作为 `QuantitativeEvidence.method` 的归因依据；而「这段在讲方法机理」是语义判断，正则必然做不好。为了让「没抽到」可观测，`MethodProfile.missing_layers` **落库**：空字段与未抽取在数据里必须不同形。审计脚本同步改为读 `MethodProfile`——否则新字段坏掉也能验收通过 | ACTIVE |
| ADR-035 | L3 走 LLM，但**只产要点、不产名字/设置**；模型输出先落 `MethodPointDraft`（宽松）、再过 `validate_description` 四道防线成 `MethodPoint`（严格）。理由：一是名字/设置已由确定性路径负责（ADR-034），让模型写名字等于把未经验证的字符串放进归因字段；二是把「宽松解析」与「严格校验」分开，才可能用 fake 输出把四条失败路径各测一遍。预算改为「先查后加」——`llm_calls` 此前全仓库无写入点，上限是装饰 | ACTIVE |
| ADR-036 | `conditions` 的内部表示改为 `dict[kind] -> value` + `dict[kind] -> tier`，`identity_key` 仍是 7 段、第 6 段仍排序拼接；矛盾判定只对**两侧共有**的 kind 要求 tier 确认。理由：S4 新增的 `scale=` / `protocol=` 是高频模式，整条覆盖会让一句 `5-shot` 抹掉继承来的 `training=`（覆盖率直接下降），并把 tier 升到 `sentence`，从而允许一个没有依据的 `TRUE_CONTRADICTION`。代价：旧库里的 `conditions_from=<tier>` 不再被读（按未确认处理），登记为已知限制 | ACTIVE |
| ADR-037 | L3 的 provider 走**一个** OpenAI 兼容客户端（`llm/openai_compat.py`），base_url/model/key 全走配置；JSON 模式、单次尝试、错误上抛 | 多 vendor 支持不该变成多客户端：同一份 JSON 契约下，换 vendor 只是换 base_url。不做重试，因为重试会花掉 supervisor 没计数的调用（设计 §7.3）；**不内置价格表**——价格是配置不是常量，`price_per_million` 未设时 `last_cost_usd` 保持 None，supervisor 就不回填成本，而不是按一个猜出来的单价收费 | ACTIVE |
| ADR-038 | live 流程**复用 discovery 已落库的 `SourceVersion`**，新增 `run_deep_read` 而不改 `run_vertical_slice`；取全文的地址优先级：**provider 给的 `pdf_url`**（OpenAlex location `pdf_url` / Crossref `link` / arXiv `/pdf`）→ `arxiv_id` → arXiv DOI `10.48550/arxiv.<id>` → 显式 `.pdf` URL；缓存文件名取 **PDF URL 的 sha256 前 16 位并带 `v1-` 格式版本**（初版用 `source_version_id`，每次 run 新建行导致同一篇 30 MB 重复下载，实跑实测；格式版本是补课，见 HD-020），失败落 `NETWORK_ERROR` / `SOURCE_UNAVAILABLE` / `PDF_PARSE_ERROR` 并记 `stage=fetch` 的 FAILURE 事件；版本排序**可读性优先**（`pdf_url_for` 能给出地址的先于不能的），其次 tier / year / **内容键**（`arxiv_id`/`doi`/`url`，不是行 id）/ id（**`year` 目前是升序 = 最老优先，方向未拍板，见 HD-021**）；读到 0 篇时仍写 memo 并以非零退出码返回 | `run_vertical_slice` 对每条本地路径新建 work；若把取回的 PDF 当普通路径喂进去，同一篇论文会得到第二个 work，把 `run_source_discovery` 刚建立的「已核验身份」当场作废，memo 的 Sources 段也会重复列同一篇。把切片后半段抽成 `_synthesize` 让两个入口共用，是唯一不需要改既有 3 条垂直切片用例的做法。**只支持 arXiv 系与 provider 直链是诚实的范围**：Crossref/OpenAlex 里没有 `pdf_url` 的位置就是落地页，宁可少读不可假读（ADR-017 同一原则）；反过来，provider 已经给了直链却不用，是把「世界让能读的」写成「我们读不到」。四处细节都是实跑或文献倒逼：① tier 排序使 3/3 落在 DOI 落地页（OpenAlex 自己的 best-OA tie-breaker 也是「有 pdf_url 的胜」）；② 行 id 作排序键使两次 run 读出两篇不同论文（2501.12981 → 2205.08839），对应 arXiv 2609.26977 的 row-order invariance；③ 只认 `arxiv_id` 时，arXiv provider 超时那一轮 36 verified 里 0 个可读，而其中 6 条带 OpenAlex 给的 arXiv DOI；④ 缓存键改格式必须显式失效，否则旧文件像 OxyMake 说的那样静默变成不再命中的垃圾 | ACTIVE |

| ADR-039 | P8 benchmark 放 `src/research_os/benchmark/`，不沿用 ADR-032 的「评估工具只放 `scripts/`」规则。**偏离登记四点**：① **消费方清单**：只有 `cli.py` 的 `bench` 子命令与 `tests/` 引用本包；`supervisor.py` / `main.py` / `reporting/` / `sources/` 均不 import（`rg "research_os\.benchmark" src` 只命中 `cli.py` 与包内自身），与 ADR-032「不被 runtime 引用」的判据一致；② **非公开 API 承诺**：`benchmark/__init__.py` 只做内部导出，不进入 `research_os` 顶层 API，不承诺版本与稳定性，允许随评估需求改签名；③ **第二消费者门槛**：出现非 CLI 的 runtime 消费者（或第二个独立调用方）之前不开放公共接口；一旦出现，重新评估是否迁到 `scripts/` 或抽独立分发；④ **不走 `scripts/` 的理由**：benchmark 不是一次性分析，它有任务 schema、指标状态机、CLI 子命令、独立 DB 与 39 条测试，属于 §20 的持续能力；放 `scripts/` 会迫使 `cli.py` 反向 import 脚本目录，仓库内无此先例。理由与 P0 审验处置见计划 §1 第 0 条 / §8 | ACTIVE |

## 阶段状态

| Phase | 周 | 内容 | 验收 | 状态 |
|-------|----|------|------|------|
| P0 Foundation | W1 | 脚手架·模型·SQLite·repository·LLMProvider·事件·health | pytest 全绿 + /health 200 | ✅ DONE |
| P1 Vertical Slice | W1 | 本地论文→证据→主张→memo | 6 主张（4 SUPPORTED/2 UNSUPPORTED）·链可查 | ✅ DONE |
| P2 Source Discovery | W2 | 搜索抽象·规范化·版本合并·canonical work·核验 | 真实跑 26 候选/23 works；arXiv+会议版合并；verified 可分 | ✅ **DONE**（元数据面 2026-11-12 落地；全文取回与「一条命令」2026-11-16 收口，ADR-038，实跑 `run_e6c4b65ce27d` 见 `docs/evaluation/2026-11-16-p2-live-run.md`） |
| P3 Evidence Quality | W2 | 多格式加载·分块落库·精确偏移·定量证据 | 分块带溯源；证据偏移逐字可验证；定量成表 | ✅ DONE |
| P4 Claim Synthesis | W3 | 块级 scope·identity 键·按身份合并·支撑性标记 | Rain100H/SIDD 不合并；跨源同值合并；4 SUPPORTED/2 UNSUPPORTED | ✅ DONE |
| P5 Contradiction | W3 | 四值方向·四类条件与继承·候选配对·级联判定·run 作用域落库 | 26 fixtures 全通过（回归锁，非独立验证）；留出集 1049 候选对 → 30 判定，真矛盾 0（预期） | ✅ DONE |
| P6 Research Memo | W3 | 结构化 Markdown memo | §18 九段全部存在；主要发现带引用 | ✅ DONE（结构达标；Scope 段文案仍是 Week-1 硬编码，见已知限制 24） |
| P7 Falsification | W4 | 反证搜索（证伪导向；只出线索，不出判定） | 对重要主张执行 | ✅ DONE（2026-11-17；真实 `run_4b2bd0da29b4`：3 attempts / 18 provider 调用 / 0 leads，memo 走 `report`；HD-023） |
| P8 Evaluation | W4 | Baseline A/B vs ResearchOS 基准 | 5 项指标+成本 | ⏳ **PARTIAL**（离线 scorecard DONE：5 任务 15/15 facts / 0-110 unsupported / 1007 引文可定位；Baseline A/B 与 citation-support 待凭据/标注；见 `docs/evaluation/2026-11-17-p8-benchmark.md`） |

## 接口

HTTP：`POST /research` · `GET /research/{run_id}` · `/report` · `/claims` · **`/sources`**
CLI（主接口）：`research-os run/status/claims/report/inspect-claim` · **`discover/sources`** · **`falsify`**

## 已知限制（P2–S4；数字按 2026-11-16 实测口径，勿引旧快照）

1. 发现只保证身份可核验，不保证主题相关（查询为确定性关键词；相关性/改写属 P7）。
2. 作者元数据缺失时按标题合并，可能把同名不同作合并（当前 22 个 work 中暂无此例，但机制上可能）。
3. Crossref 会把 SSRN/Research Square 预印本挂到 `WEB` tier（有 DOI 无 venue），排序时低于正式发表。
4. PDF 章节标题未识别（section 为空），仅页级溯源；需字体启发式，误判风险高，留待后续。
5. 句子切分对 `et al. 2023` 这类缩写会误判句界；分块/分页处被截断的半句因无句界会被丢弃（宁可漏收，不可错收）。
6. 通用网页的**散文档**站点文案（如 arXivLabs 说明段，本身是完整句子）仍会入证据；标签碎片已由句界判据挡掉，剩下的是主题相关性问题，属 P7。
7. 定量抽取只认 ASCII 指标词与数字，表格结构不还原；无指标词的增益已由 `delta` 通道覆盖（P4），但表格与图注中的数值仍抽不到。
8. 跨源合并在真实语料上几乎不触发：需要同一方法在同一数据集上被他人复现。验收证据来自 `tests/fixtures/claim_merge/`，不来自真实论文。
9. `SELF` 默认依赖第三方标识黑名单（previous/baseline/SOTA…），漏判会把前人方法的结果算到本文方法头上；相关通道只会降置信，不会纠正归属。20 篇实测 476 条 self 中 425 条是**推断**而来（标 `subject_inferred`），抽样 12 条仅 2 条为真自指，其余是机理描述与图注。
10. 段落级回指只覆盖"段首点名"一种；代词与别名指代抽不到。
11. **dataset 是主张层的瓶颈**：82% 的主张拿不到 dataset（论文用 "this dataset" / "Table 2" 指代），合并门槛满足率 7%（P5 前置修正后重测；原为 83% / 10%）。补齐需要表格解析或代词消解，不属 P4/P5。
12. 跨源合并实测不触发：20 篇里 73 个可合并键，跨文档命中 0 组。验收靠构造夹具，不靠真实论文。
13. `QuantitativeEvidence.protocol` 自 2026-11-15 起为空：单位已迁到 `unit`（ADR-033），评测协议要等 S4。读到空的 `protocol` 是**已知**状态，不是抽取失败。
14. 方法 L1/L2 在 agent_in_mc 上仍有残差：`lexicon.py` 只有图像复原词表，S2 只铺了 `patterns.py` 的领域组结构（`DOMAINS` 为空）。扩 MC 词表是独立立项，不在四阶段内。
15. 一篇多方法只收一个 `name`，其余进 `aliases` 并记 `METHOD_MULTI_NAME`；同层同 chunk 并列时 `name` 留空并记 `METHOD_NAME_AMBIGUOUS`。**归属没有解决**，只是不再假装解决了。`MineCollab` 这类「是产物但严格说是 benchmark」的边界项按同一规则收下。
16. L1 只认命名句式：名字只写在图注/标题里的论文（留出集 `2310.18293`，真名 `UtilityIR` 只出现在 "Overview of proposed UtilityIR"）抽不到，`missing_layers` 记为 `["L1"]`。`QuantitativeEvidence.method` 的第三方名可能是片段（`Liquid-Mamba`、`CEA-IR-S`），按设计 §10.3 只报行级覆盖率，**不宣称精度**。行级实跑：170 行里 100 行有 `method`，其中 36 行等于解析名字。
17. **L3 现已测量，但是单一模型单次录制**：40 篇录制在 `tests/fixtures/method_descriptions/`（`deepseek-flash`，42 次调用，173 KB），**现役口径覆盖 `14/20` 与 `14/20`**（换成整句判据后的数；收紧前是 `19/20`+`20/20`，代价见 18a）。三点限制写清：① 换模型或改 prompt 就是另一份数据——录制键是 prompt 摘要，改 prompt 会让旧录制全部 miss；② 一次录制不等于稳定（`2506.22736` 空答复、两篇首测漏 `chunk_id`）；③ 没有人工抽查，四道防线只保证可定位，不保证说得对。离线复现：`scripts/method_acquisition_audit.py --describer recorded`。
18. 四道防线是**形式判据**：`quote` 能定位、`statement` 与它有词重叠，不等于 `statement` 说得对。两批模型间盲评（`15/5/0`、`17/3`）都只是**模型判模型**；2026-11-16 那份「人工一致率 50%、kappa 0.20」**已作废**——它判的是半句引文（非整句），引文口径改了之后不再可比。人工锚点表 `docs/evaluation/2026-11-16-l3-annotation2.json` 目前 **8/10 已填**（e02/e03/e06/e07 缺 note、e09/e10 空），`score_l3_annotation.py` 会硬拒未填满的表。**结论：L3 只可报覆盖率（`14/20`+`14/20`），不可报支持率**；85% 这个数在锚点补齐前不要对外当结论引用。见 `2026-11-15-l3-description-coverage.md`。
18a. **整句判据已生效，代价是覆盖率**：290 条旧录制要点里仅 15 条（5.2%）是完整句，73.8% 从句子中间开始、丢了主语（`analyze failed …` 对应 `…, allowing LTLCrit to analyze …`）。三条防线（逐字 / ≥4 词 / 唯一）都不检查句界，所以全部放行。**「引文必须是整句」是范围变更而非修 bug**：第一次做（`2dc4c6b`）撞了 5 条严格照设计写的夹具，回滚（`0da3e5b`）；按「先改设计 §7.4 → 改夹具 → 改 prompt → 重录 → 重测」的顺序走完后**重新落地（`66f11a9`，设计 §7.4 第 4 条 / D33）**，`_locates` 现在检查首尾句界（标题行不计入句内）。效果：完整句率 98.1%，覆盖 `19/20`+`20/20` → **`16/20`+`17/20`**（下降是规则在起作用）。接着加三条陈述禁令，初版「图注宁可少给」压到 `11/20`+`15/20`，**判为不值并回调**为「某块不支持就跳过该要点」，得 `14/20`+`14/20`、模型间支持率 85%（17/3）——**这是现役配置**。
18b. **「陈述实词必须出现在引文里」这条自动检查试过、不采用**：20 条标定里最严一档仍误伤 33%（忠实改写会换词，而泛化是「少词」、规则只看「多词」）。要可重复地测「说得对不对」，只能把盲评放进流水线，那是一次额外的模型调用/篇——是度量，不是产品行为。记录在 `2026-11-15-l3-description-coverage.md` §8。
19. 存量数据库里的 `conditions_from=<tier>` 标记**不迁移**：S4 起读 `condition_tier=<kind>:<tier>`，旧行按「没有已确认 kind」处理。这是安全方向（不会凭空产生矛盾），但意味着**旧 run 的评估结果不能与新 run 直接比矛盾数**。
20. provenance 按 kind 之后，`identity_key` 第 6 段仍可能出现「同一句在不同 section 下 key 不同」的情况——继承是按 kind 补齐的，但 section 不同则继承值不同。这不是缺陷，是 ADR-027 的「继承即 section 上下文」原样延续。
21. S4 报告里 `identity_key` 唯一数 / 合并组数**没有 before**：既有报告没有这两个指标，本轮未新增采集脚本，因此只以「主张数 / 合并门槛 / 候选对」三格并列代替，不虚构 before。
22. **审计的「存下来的字符区间」是假 100%**：`method_acquisition_audit.py` 的 `L3_linked` 数的是 `system_side` 返回的**内存对象**（`point.char_start is not None`），从不经过 `SqlMethodProfileRepository` 读回，所以库里存没存都恒为 `159/159`。要测「存下来的链接率」必须新增一条从仓库读回的统计——这是已知的度量缺口，不是缺陷修复。
23. **L3 人工锚点未完成**（8/10）：`docs/evaluation/2026-11-16-l3-annotation2.json` 的 e09/e10 为空，`score_l3_annotation.py` 硬拒（`unfilled or invalid verdict`）；e02/e03/e06/e07 有 verdict 但缺 note。锚点补齐前，85% 支持率只有模型间一致性，没有人工对照。
24. **live 模式能读的面比能核验的面窄，且**``**依赖 arXiv 系元数据**：取全文只支持 arXiv id、arXiv DOI（`10.48550/arxiv.<id>`）或显式 `.pdf` URL。2026-11-16 实跑（`run_e6c4b65ce27d`）的 33 个 verified 版本里只有 **18** 个可读，其余是 DOI 落地页/`WEB` tier（Crossref 给的出版社页）。arXiv DOI 路由已补（同日两轮 arXiv provider 握手超时的 run 里，36 个 verified 有 6 条带 `10.48550/arxiv.*`、其余全不可读，为此新增）。**机制在我们的 provider 层**：`parse_openalex_payload` 的 `_SELECT` 不含 `locations`/`best_oa_location`，`url` 无条件写 `https://doi.org/{doi}`（OpenAlex 定义的 landing page），Crossref 侧也没取 `link` 数组——全文地址在入库前就被丢掉了，`pdf_url_for` 只能靠 DOI 形态猜。业界对照见 `docs/research/2026-11-16-p2-prior-art.md`（OpenAlex 官方 `pdf_url: null when only a landing page is known`）。**该机制已按 HD-020 Task 1 修掉**：`SourceCandidate.pdf_url` / `SourceVersion.pdf_url` 落库往返，OpenAlex 取 location 级 `pdf_url`（不用 `oa_url`，它可能也是落地页），Crossref 取 `link` 里 `application/pdf`，arXiv 取 `/pdf` 路由；`pdf_url_for` 以此为第一优先。**复测（`run_aeaad45142e9`，33 verified）**：同一批两种口径对比 **可读 8 → 18（+10，零损失）**，新增的 10 篇全是「出版社 DOI + pdf_url 指向 arXiv/PMC」（本轮读到的 TransWeather 就是其中之一，`arxiv_id` 为空、修前必然不可读）。注意旧的「18/33」是第 ③ 轮那批（旧口径），与本批的 18 不可混读。**仍不可读的是「既无 pdf_url、也无 arXiv 系标识」的出版社页**（本批 33 篇里仍有 15 篇）：扩到开放获取与 content API 是独立立项（涉 key 与费用），不是本轮的 bug。上限一开就会把额度花在读不到的源上，所以排序是「可读性优先」（ADR-038）。
25. **`SourceVersion.local_path` 记录的是相对 CWD 的路径**（实跑落库为 `data\pdfs\<name>.pdf`）。从仓库根运行可解析，换目录或换机器就读不到；memo 的 Sources 段会原样打印这个相对路径。
26. **本机到 arxiv.org 的链路不稳，会决定 live 的成败**：2026-11-16 一天内既出现过 30 MB PDF 正常下载（73.9 s），也出现过 `_ssl.c:993 handshake operation timed out`（连续两轮，arXiv + Crossref 同时失败→只剩 OpenAlex→`with_arxiv=0`→必然 FAILED），以及 PDF 下载 20 分钟无进展。**这是环境而非代码**：失败轮次都正确落了 `NETWORK_ERROR` 事件、出了 memo、返回退出码 1。评估 live 吞吐必须先记录当次网络状况。**已量出主因（2026-11-16 晚，`docs/evaluation/2026-11-16-p2-live-run.md` §9.3）**：`HEAD arxiv.org/pdf/2003.06792` 2 秒返回 10 069 708（握手/连接正常），`GET` 同一地址 **60 秒只读到 983 040 字节 ≈ 16 KB/s**，10 MB 需约 10 分钟；第 ⑨ 轮 5.5 MB / 275 s ≈ 20 KB/s 与之吻合。**结论**：此前所有「下载挂起」都是**传输速率**问题，不是 bug；但也因此**多篇（`--max-sources 3`）在本机链路上不具备可测条件**。**分层的四组对照见 §9.7**：国内 `npmmirror` 3 340 KB/s（本机带宽充足）、海外 `Cloudflare` 186.9 KB/s（出口至少 ~1.5 Mbps）、arXiv 21.7 KB/s（另一时刻 70.4 KB/s，同址相差 3.2 倍）、RTT 250–281 ms；`arxiv.org` 解析到 `151.101.*`、`export.arxiv.org` 到 `146.75.47.42`，**两者同属 Fastly**（不是「同一后端」而是同一 CDN）。并发 1/2/4 条为 70.4 / 70.4 / 102.4 KB/s——**不是恒定 per-IP 限速**（否则并发不会涨），是国际链路拥塞 + 高 RTT 下的单流吞吐；且 arXiv 条款要求**单连接**，多流不可用。代码侧闸门已落地（HD-022-A，2026-11-16）：下载改为**流式**（`session.stream` + `iter_bytes`，写 `.part`、边写边算 sha256、失败删残留），**`5 KB/s` over `20 s` 滚动窗口（从首字节起算）为主闸门，`900 s` 总时长只作兜底**——`120 s` 只够 ~1.88 MiB，会把第 ⑨ 轮唯一读成功的 5.52 MiB 那篇（约 353 s）判死，而 16 KB/s 是可用链路、真正要拒的是速率趋零。**镜像不可期**：`export.arxiv.org` 与 `arxiv.org` 同为 `Server: Google Frontend`，同一 10 MB PDF 各测 20 s 得 20.0 vs 18.1 KB/s；arXiv 公开镜像网络已于 2024-09-15 关闭（`https://info.arxiv.org/help/mirrors.html`），故不改默认地址（会令 `v1-` 缓存键全部失效），只在**连接阶段失败且一个字节都没收到**时用 `export.arxiv.org` 重试一次（同一次探测里 `arxiv.org` 冷握手耗 16.75 s）。另 `HEAD` PMC 直链返回 200 但 Content-Length = 1 816（非 PDF），`%PDF` magic 会拒——属可解释失败。**同一批数据还暴露一处自相矛盾，已修**：`MAX_BYTES=40 MB` 与 `MAX_SECONDS=900 s` 不能同时成立（21 KB/s 下 900 s 只够约 18 MB，40 MB 需 32 分钟）。现在在**第一个完整速率窗口**用 `Content-Length` 外推：`elapsed + remaining/rate > max_seconds` 即失败（`would need ~Xs at Y B/s … budget Zs`），20 s 就能判定「做不完」，不必等满 900 s；判据是实测速率而非固定常量，故链路变快不会误杀。
27. **arXiv 速率条款**：条款要求「每 3 秒最多 1 次请求、单连接」。串行一直满足；间隔已按 HD-020 Task 2 补上（`ArxivProvider._wait_for_terms`，`ARXIV_MIN_INTERVAL = 3.0`）。**边界**：节流是**实例级**，覆盖同一次 run 内的多个 query，不覆盖两次独立 CLI run（两个进程不共享状态），所以不能声称「跨 run 合规」。另：⑥⑦ 的超时发生在 TLS 握手阶段（Crossref 同时失败），**不据此归因限流**；这条记录是为了避免将来真被限流时归因被污染。**2026-11-16 补一条实测**：同一 PDF 并发 1/2/4 条完整 GET 的合计吞吐为 70.4 / 70.4 / 102.4 KB/s（4 条仅 1.45×）——这既是「不是 per-IP 恒定限速」的证据，也是**不能用多连接提速**的证据：收益与「单连接」条款冲突，不做。

28. **预览不是证据：HTML 只用于「先看全篇」，不能替代 PDF**：`fetch_html` 取 arXiv HTML（`v1h-` 独立缓存、`data/html/` 独立目录），抽出文本写入 `SourceVersion.preview_path`，**永不进 chunks/claims**；事件是 `SOURCE_PREVIEWED` 而非 `SOURCE_FETCHED`，所以「读了几篇」不受影响。可用条件与 PDF 同源：`arxiv_id`、arXiv DOI，或 `pdf_url`/`url` 里含 `arxiv.org/(abs|pdf|html)/<id>`——**缺最后一条时**「出版社 DOI + `pdf_url` 指向 arXiv」的论文（LeRF 2020）会全部跳过，首轮真跑 `run_19ac39f79b81` 的 `data/html` 为空即是此故。完整度见 §9.8：同篇 HTML 覆盖 PDF 不同数字 87%，另一篇 12%（`Table` 18→1，表格被 LaTeXML 丢），因此**不能当证据来源**。真实复跑 `run_fef9995a59a9`：整轮 17.5 s（preview 与 PDF 双缓存命中，对照首轮 745 s），`v1h-b9e7d2259a5e2430.txt` 54 434 B / 37 587 chars / 513 blocks。**2026-11-17 补**：HTML 路径已接域名回退（与 PDF 同条件：`NETWORK_ERROR` 且 `bytes_read == 0`；`export.arxiv.org/html/<id>` 与主站同字节，实测 591 904 B / 1 090 blocks / 71 769 chars，1.1 s vs 3.0 s），缓存键仍按 canonical；`data/html` 淘汰改为显式 `prune-html --keep N`（`prune_html_cache`，`.html` 与其 `.txt` 同删，**不自动跑**）；memo Scope 增 `N source(s) were previewed as text but not read`（按 `preview_path and not local_path` 计数，不按事件）。**2026-11-16 大规模实测补记**：4 篇抽样两篇冷启成功——`2504.14249` 591 904 B / 21.531 s / 71 769 chars / 1 090 blocks，`2411.07445`（无 `arxiv_id`，从 `pdf_url` 认 id）481 276 B / 8.797 s / 47 989 chars / 1 010 blocks，合计 1 073 180 B / 30.328 s，热命中 0 请求；失败两类为 `HTTP_404`（无 HTML 转换，不重试）与 `NO_ARXIV_IDENTITY`（零请求）。边界：HTML 路径**未接**域名回退（`_alternate_urls` 只服务 PDF）；`data/html` 无淘汰 / 容量策略；2023 年前论文普遍无 HTML 转换。

## 维护约定（代码注释规则）

1. 每个模块保留模块级 docstring：说明职责 + 关联计划条目（如 `plan §15`）。
2. 每个公共类 / 公共函数保留 docstring：做什么 + 关键约束（为什么这么做）。
3. 非显然的实现细节必须用注释说明原因（如小数点句子切分保护、run_id 归属、幂等加列迁移、歧义不合并）。
4. 修改代码时必须同步更新受影响的 docstring 与注释；新增文件必须带模块 docstring。
5. 注释与代码一致、不写废话；注释语言与代码一致（英文），文档（README/架构）用中文。

## 维护记录

| 日期 | 变更 |
|------|------|
| 2026-10-18 | 建档：按计划 v1.1 初始化快照与 ADR-001~007；确立时刻维护规则（本次重写为一目了然快照式） |
| 2026-10-18 | W1 完成：P0+P1 DONE（23 tests / uvicorn 200 / 垂直切片 6 主张）；新增 ADR-008；环境改用 conda reOS（HD-005） |
| 2026-10-18 | 补全公共接口 docstring（cli/main/chunks/tasks/loader）；确立代码注释维护规则（HD-006） |
| 2026-11-12 | W2/P2 完成：新增 `sources/` 包（normalize/query/providers/resolver/verification/discovery）、`SourceCandidate` 对象与表、`source_tier` 幂等迁移、supervisor 发现编排、CLI `discover/sources`、API `/sources`；测试 23→80；ADR-009~012 |
| 2026-11-12 | 小测发现并修复 arXiv 零召回缺陷（整句短语搜索 → 逐词 AND + 头2尾3 词元，ADR-013）；测试 80→83；真实小规模复测 15 候选/12 works/2 合并 |
| 2026-11-12 | W2/P3 完成：HTML 加载（stdlib + `<main>` 过滤）、`chunks` 表、证据精确字符偏移、位置缺失拒收、定量证据表与抽取；测试 83→101；ADR-014~017 |
| 2026-11-12 | P3 收尾修两个真实缺陷：① `claims` 曾全库列主张（跨 run 污染），改为按 run 作用域（ADR-019）；② 真实 arXiv abs 页 19 条证据中 10 条是站点导航标签，加"完整句子"判据后降为 10 条（ADR-018）。真实复跑 38 块 / 10 证据 / 1 主张 / 偏移逐字成立；测试 101→106 |
| 2026-11-12 | W3/P4 完成：`research/scope.py`（块级继承）、`research/claims.py`（identity 七维 / 合并门槛 / 状态 flag）、claim_builder 改为按身份分组、memo 增 Scope/Conditions/Grounding 与 `# Claims Kept Separate`、定量抽取补 `delta`（无指标词）、ar5iv 公式回声净化；测试 106→147；ADR-020~022 |
| 2026-11-12 | P4 留出集（20 篇未见论文，清单 `docs/evaluation/holdout-ids-2026-11-12.txt`）跑通：20 文档 / 13871 块 / 4814 证据 / 1160 主张（1063 SUPPORTED）；合并门槛 111/1063（10%）；跨文档合并 **0** 组。暴露并修复三处实现缺陷：参考文献进证据（ADR-023）、task 继承率被 `key()` 的 `"None"` 字面量伪装成 100%（ADR-024）、`Motivated/Extensive/Proposed` 被当方法名 + 推断主语不可区分（ADR-025）；测试 147→163 |
| 2026-11-13 | W3/P5 完成：`research/conditions.py`（四类条件）、`research/contradiction.py`（候选配对 + 级联 + 评估器协议）、`scope.py` 条件继承、`claims.py` 四值方向与单位词过滤、`storage` 唯一索引与 run 作用域、memo 矛盾段与 `inspect-claim` 对端、`scripts/evaluate_contradiction.py`；测试 163→239；ADR-026~030；HD-014 |
| 2026-11-13 | P5 前置修正改写了 P4 的部分数字：留出集重测为 1173 主张（1075 支撑）、合并门槛 **73（7%）**、跨文档合并仍 0。合并率下降是四值方向的代价（只报数值的句子不再声明方向），不是回退 |
| 2026-11-13 | P5 实测：候选对 1049 → 判定 30（真矛盾 0 / 实验不可比 2 / 范围不同 18 / 互补 5 / 证据不足 5），跳过 917 缺 dataset + 102 缺 metric，`self@` 预过滤丢弃 6601。30 条判定里 25 条的条件来自 `section-first-mention`，**没有一对是双方句子明写**——这是 HD-014 的直接依据 |
| 2026-11-13 | P5 存储决策落地：`(claim_a_id, claim_b_id)` 唯一索引（不靠 `con_<a[:10]>_<b[:10]>` 主键，截断会撞）、`list_by_run` run 作用域、`replace_for_run` 先删后写使重跑收敛、跨 run 对拒收 |
| 2026-11-13 | P5 独立代码审查（3 个只读子代理 + 实跑验证）：修 HD-014 门控改白名单、`list_by_run`/`replace_for_run` 双侧 run 约束、COMPLEMENTARY 证据位置、旧库去重迁移、夹具引文回归锁、留出集 P5 harness 入库；测试 239→249。剩余方向词表盲区、FAILURE 事件等 5 项列入审查记录 |
| 2026-11-14 | P5 补齐（subagent-driven，10 任务）：失败事件四类（`CROSS_RUN_PAIR` / `CONTRADICTION_UNRESOLVED` ×2 / `CITATION_LOCATION_MISSING`）、三组混淆矩阵并拒绝未知 source、幂等内容断言、主张对主键改摘要、评估路径脱离 CWD、四处空断言改值断言、补三个覆盖缺口；测试 249→319。新增 ADR-031/032 |
| 2026-11-15 | 方法获取能力度量（subagent-driven，6 任务）：新增只读审计脚本、标注夹具（160 格，owner-derived 且先冻结）、回归测试 7 条与评估报告；测试 319→326。标注经三轮独立审验修订（160/0/0 → 146/1/13 → 158/0/2 → 159/0/1）。HD-016。§2.5 未逐项登记 deviation ADR 列为待办 |
| 2026-11-15 | S1 `protocol`→`unit` 语义拆分（5 任务）：`unit` 字段与列、数据守卫式幂等回填、写入/读取/渲染三侧同步翻转、`inspect-claim` 输出键改名、ADR-033；测试 326→333（收集 328→335），`value_bucket` 与 memo 渲染逐字未变。审计脚本只改了一处 docstring（依据换成「`protocol` 处处为空」），四层数字逐格与 2026-11-14 报告一致 |
| 2026-11-15 | S2 方法获取（确定性 L1/L2/L4，10 任务）：`research/patterns.py` + `research/methods.py`（名字/组件/设置 + `missing_layers`）、`MethodProfile`/`MethodSetup`/`MethodPoint` 三模型、`method_profiles`/`method_points` 两表与仓储、竖切第 3 步、行级 `method` 填充、memo `# Methods` 段 + 两个归因计数、审计脚本改读 `MethodProfile`；测试 333→374（收集 335→376）。实测 160 格：L1 0→16/20（两域）、L2 19→20 与 10→20、L4 11→19（19 格）与 14→20，L3 仍 0（S3 未做）；`gaps` 105→48。新增 ADR-034 |
| 2026-11-15 | S3 L3 接线（8 任务）：`MethodDescriber` 同步协议 + `AsyncProviderDescriber`（事件循环探测）、`MethodPointDraft`/`MethodDescriptionResponse`/`DescriptionAttempt`、四道防线 `validate_description`、预算「先查后加」与 4 个 `METHOD_*` 失败类型、录制回放 provider（键 = 去 id 的 prompt 摘要）+ 拒绝伪造的录制脚本、`llm_provider`/`llm_model`/`llm_api_key`/`llm_fixture_dir`、审计 `--describer` 与 L3 原因；测试 374→408（收集 376→410）。**L3 覆盖仍为 0/20 且报「LLM 未启用」**（无 provider，见已知限制 17）。新增 ADR-035 |
| 2026-11-15 | S4 方法获取收官（7 任务）：`conditions` 六类（`scale=`/`protocol=`）、按 kind 的 provenance 与继承、`condition_tier=` 落库、矛盾门按共有 kind 确认、两个离线脚本跟随、三份 before/after 报告；测试 408→418（收集 410→420）。实测：主张 1173→1173、门槛 73→73、`TRUE_CONTRADICTION` 0→0、方法四层与 `gaps` 48 逐格不变；455 条 claim 第 6 段带新 kind 但主张数不变。新增 ADR-036 |
| 2026-11-15 | L3 第一次真实测量：录制 40 篇（`deepseek-flash`，42 次调用，173 KB 夹具入库），收紧 prompt 让 `chunk_id` 必填，L3 从 `0/20`+`0/20` 到 **`19/20`+`20/20`**，`gaps` 48→**9**；新增原因 `LLM 空答复`（D32）与录制侧「无法解析的 chunk_id 记 -1」；测试 428→430（收集 430→432） |
| 2026-11-16 | L3 两次改口径 + 全文链接（会话增量）：① 整句引文**重新落地**（`66f11a9`，设计 §7.4 D33；此前 `2dc4c6b`→回滚 `0da3e5b`），5 条夹具改整句、prompt 加整句要求、40 篇重录，完整句率 98.1%，覆盖 `19/20`+`20/20` → `16/20`+`17/20`；② 三条陈述禁令初版压到 `11/20`+`15/20`，判为不值，回调为「某块不支持就跳过该要点」，得 **`14/20`+`14/20`（现役）**、模型间支持率 85%（17/3）；③ `MethodPoint.char_start/char_end` + `source_url` 落库（两列 + 迁移 + 往返用例）、memo 渲染 `_[4.2 · chars 8120-8206]_([source](url))`；测试 428→**450**（收集 430→452）。审计链接率仍读内存对象，恒 `159/159`（已知限制 22）；人工锚点 8/10（已知限制 23） |

| 2026-11-16 | P2 收口计划入库（只写计划，未落代码）：`docs/superpowers/plans/2026-11-16-p2-fulltext-closeout.md`，6 任务 = `sources/fetch.py`（arXiv PDF 定位/下载/缓存/摘要 + 三类失败）/ `SqlSourceVersionRepository.update`（只写 `local_path`）/ `run_deep_read` + `_synthesize` 逐字抽出（不建第二个 work）/ `run --live`（与 `--source` 互斥）/ memo Scope+Gaps 据实 / 实跑收尾。阶段表 P2 行改「元数据面 DONE、全文与单命令收口中」；取回计数复用**既有** `sources_deep_read`（此前零写入点），不加字段不加迁移。HD-018。ADR-038 与已知限制 24 的关闭留给计划 Task 6。测试基线未动（450 passed / 452 collected） |
| 2026-11-17 | **HD-022-E 缺口收口**（`docs/evaluation/2026-11-16-preview-large-scale.md` §6）：① `fetch_html` 接入 `_alternate_urls`（与 PDF 同条件，仅 `NETWORK_ERROR` 且 `bytes_read == 0`），依据 `export.arxiv.org/html/<id>` 与主站**同字节**（591 904 B / 1 090 blocks / 71 769 chars，1.1 s vs 3.0 s），缓存键仍 canonical；② memo Scope 增 `N source(s) were previewed as text but not read`，**按最终状态**（`preview_path and not local_path`）计数——按事件数会把「预览后又读回 PDF」误报为没读，真实 `run_fef9995a59a9` 验证该句不出现；③ 新增 `prune_html_cache(keep=50)` + CLI `prune-html --keep N --cache-dir`，`.html` 与其 `.txt` 同删、**显式执行**（预览可重下、删除不可逆），实跑 `removed 0 file(s)`。测试 514 → **518 passed / 2 skipped**（+1 回退、+3 prune/CLI）。真实主站失败仍未触发，回退只有单测证据 |
| 2026-11-16 | **HD-022-E 预览层落地**（用户批准「先看全篇」，而非「HTML 替代 PDF」）：`fetch.py` 新增 `fetch_html` / `arxiv_html_url` / `_arxiv_id_from_url` / `HtmlFetched`；`_download_to` 通用化（`magic: bytes \| None`，HTML 传 `None` 复用同一道速率/时长/ETA 闸门，返回 `(size, sha256)`）；缓存 `v1h-<sha16>.html` 与 `v1-….pdf` 分名分目录。数据面 `SourceVersion.preview_path`（`models` / `tables` / `_ADDED_COLUMNS` / repo 的 `create`·`_to_domain`·`update` 三处）+ `EventType.SOURCE_PREVIEWED`。`supervisor._preview`（`html_to_pages` → `<stem>.txt`，`repo.update`，1 条事件，commit），`run_deep_read(preview=True)` 在 `fetch_pdf` 之前调用；memo 仅在「有预览、无全文」时标 `(preview only: …)`。**落地时抓到的真缺口**：`arxiv_id` 为空（LeRF 2020 只有出版社 DOI + `pdf_url`）会让 preview 静默跳过——首轮 `run_19ac39f79b81` 报 `fetched 1 / failed 0` 却 `data/html` 为空；补 `_arxiv_id_from_url` 后复跑 `run_fef9995a59a9` 成功（17.5 s、双缓存命中、272 311 B HTML → 54 434 B / 37 587 chars / 513 blocks 文本、`SOURCE_PREVIEWED` 1 条）。测试 496 → **502 passed / 2 skipped**（`test_fetch.py` +4 条、新增 `tests/unit/test_preview.py` 2 条）。`MAX_SECONDS=900` 仍无用例覆盖；域名回退仍无真实触发记录 |
| 2026-11-16 | **HD-020 落地**（4 任务，`docs/superpowers/plans/2026-11-16-hd020-live-fidelity.md`）：① 全文字段进数据面——`SourceCandidate`/`SourceVersion` 加 `pdf_url`（表 + `_ADDED_COLUMNS` 迁移 + 两个 repo 往返），OpenAlex 取 location 级 `pdf_url`（**不取 `oa_url`**，文档说它可能是落地页）、Crossref 取 `link` 的 `application/pdf`、arXiv 取 `/pdf` 路由，resolver 透传，`pdf_url_for` 以此为第一优先；② `ArxivProvider` 加 3 秒间隔（实例级，clock/sleep 可注入），覆盖同 run 内多 query；③ `_cache_name` 加 `v1-` 格式版本（哈希不变，故现存两个文件可无损改名：`6a2744f248adefb2.pdf`→`v1-6a2744f248adefb2.pdf`、`563c7ae95b1e3aaa.pdf`→`v1-563c7ae95b1e3aaa.pdf`，改名后在真实目录上零请求命中、`sha256=949875e6…` 不变）；④ memo Scope 段写明选源规则（`most-readable-first` + tier/year/内容键），本地运行不写。测试 **475→487 passed / 477→489 collected**。**第 ⑨ 轮（`run_aeaad45142e9`）复测成功**：33 / 30 / 33、`fetched 1 / failed 0` / COMPLETED / exit 0 / 275 s，读的是 TransWeather（出版社 DOI + `pdf_url` 指向 arXiv，修前必然不可读）；同批可读面 **8 → 18（+10，零损失）**。**多篇吞吐仍未测得**（仍是 1 篇，限制 26） |
| 2026-11-16 | **业界先例对照**（`docs/research/2026-11-16-p2-prior-art.md`）：P2 收口暴露的 5 处问题没有一处是本仓库独创——① DOI 落地页不可读 = OpenAlex 官方 `pdf_url: null when only a landing page is known`，且其 `best_oa_location` 的 tie-breaker 第 3 条就是「有 pdf_url 的胜」，与 ADR-038「可读性优先」同构；② 缓存键用行 id = OxyMake(arXiv 2606.20989) 说的「键缺一个维度」，它同时要求键带格式版本 tag（我们漏了，改键使旧 `sv_*.pdf` 静默失效）；③ 排序用行 id = arXiv 2609.26977 定义的 input-order tie-break（稳定排序不足以 row-order invariant，键不得依赖存储位置），修法与论文一致；④ arXiv DOI 形态与 `/abs` 分歧有官方文档；⑤ **未遵守 arXiv「每 3 秒 1 次/单连接」条款**（`discovery.py` 无间隔）——但 ⑥⑦ 的超时发生在 TLS 握手，不据此归因限流。另核对出 `parse_openalex_payload` 丢弃了 `pdf_url`（限制 24 的机制来源）。四项待拍板记入 HD-020 |
| 2026-11-16 | **最小验证集**（`docs/evaluation/2026-11-16-p2-live-run.md` §9）：① 同一候选集合下选择确定——两次 `discover`（`run_7caf74e6d59b` / `run_c284a0c4f48a`）都是 54/50/54，按论文身份比较 **54 篇完全重合、第 1 名一致**，HD-019 第 4 条（内容键）成立。② **跨 run 第 1 名会变，但原因不是排序**：第 ⑨ 轮 33 篇是这 54 篇的子集（只增不减），第 1 名从 TransWeather(2022) 变成 LeRF(2020)，因为 `key` 里 `year` **升序 = 最老优先** → 记为 **HD-021（PROPOSED）**（HD-019 只定了位置顺序、没定方向）。③ `--max-sources 3`（`run_92493101ac1d`）在取全文 6 分钟无进展、CPU 4.2 s 被停：`HEAD` 该篇 2 秒返 10 069 708（连接正常），`GET` **60 秒仅 983 040 字节 ≈ 16 KB/s**（10 MB 需约 10 分钟）→ 证明「下载挂起」是**传输速率**而非 bug，3 篇在本机链路不可测；停下后查库 `versions = 0`（`cli.py` 单事务回滚，**缺陷 C 首次实测**）→ 与「下载无总时长预算」一并记为 **HD-022（PROPOSED）**。④ 缓存命中在真实 run 仍未观测（54 集合把已缓存的 TransWeather 排在第 2）。另修正一处口径：按 `SourceVersion.id` 比交集必然为 0（id 每轮新铸），跨 run 集合比较必须用身份（`doi`/`arxiv_id`/标题） |
| 2026-11-16 | **HD-022-B 落地**（live 落盘点，`docs/superpowers/plans/2026-11-16-hd021-hd022-read-order-and-download-budget.md` §4）：4 个提交点——`cli.py` discovery 之后 1 个、`run_deep_read` 循环内 3 个（取全文失败 / 解析失败 / 一篇读完且计数之后）；顺序是关键（第 4 个必须在 `sources_deep_read += 1` 之后，否则出现「`local_path` 已落盘、计数未加」）。新增 `tests/unit/test_live_commits.py` 2 条，均用**文件库 + 独立 engine**（`:memory:` 走 `StaticPool` 单连接，未提交写入也可见，会假绿），且**都做过变异探针**：删 CLI 的 commit → 独立连接读到 0 行、用例红；删循环 commit → 「第一篇已可见」红。人工 kill 实测 `run_4432973a9340`（54 候选，discovery 后 `Stop-Process -Force`）：`versions=54` / `with_local_path=0` / `sources_deep_read=0` / 57 条 discovery 事件 / `RESEARCHING`，对照第 ⑪ 轮 `run_92493101ac1d` 的 `versions=0`——**缺陷 C 关闭**。测试 487→**489 passed / 491 collected**。另：审验（`docs/superpowers/plans/2026-11-16-hd021-hd022-review.md`）纠正两处前提——本仓库 `expire_on_commit=False`、`run`/`version` 是 Pydantic 模型（`Session.refresh()` 会抛错） |
| 2026-11-16 | **HD-022-A 落地**（下载闸门，`docs/superpowers/plans/2026-11-16-hd021-hd022-read-order-and-download-budget.md` §3）：`fetch.py` 的 `fetch_pdf` 改**流式**（`session.stream` + `iter_bytes` 逐块写 `.part`、边写边算 `sha256`、收尾 `read(4)` 校验 `%PDF` 后 `os.replace`、任何失败在 `finally` 删 `.part`），签名新增 `max_seconds` / `min_rate` / `clock`。**主闸门是速率**：`MIN_RATE_BYTES_PER_S=5_000`、`RATE_WINDOW_SECONDS=20.0`，窗口以**首字节到达**为起点，窗口内速率不足即 `NETWORK_ERROR`（带 `B/s`、窗口时长、已读字节）；`MAX_SECONDS=900.0` 只兜底「永不结束」。**为何不用 120 s**：16 KB/s × 120 s 仅 ~1.88 MiB，会把第 ⑨ 轮唯一读成功的 5.52 MiB（约 353 s）判失败；慢（可用链路）与停滞（趋零）必须分开。**镜像结论**：`export.arxiv.org` 与 `arxiv.org` 同后端（`Server: Google Frontend`），同一 10 MB PDF 各 20 s 实测 **20.0 vs 18.1 KB/s**，官方镜像网络 2024-09-15 已关闭 → **不做默认镜像**（换地址会让 `v1-` 缓存键全 miss），只在连接失败且**零字节**时用 export 重试一次（缓存键仍按规范地址，经镜像读到的文件对主站调用仍是命中）；已收到字节的停滞不重试。用例 12→18 条，变异探针（`if rate < min_rate` / `if elapsed > max_seconds` 改成永不成立 → 两条红；改常量不变红 → 说明测试测的是逻辑，故「停滞」条改为不传 `min_rate` 以覆盖默认常量）。测试 **489→495 passed / 2 skipped / 497 collected**。**真实复测 `run_9ae1b5a26b0e`**（`--max-sources 1`）：54/50/54、`fetched 1 / failed 0`、COMPLETED / exit 0 / **745 s**，读 LeRF 2020（10 069 708 字节，与 `HEAD` 的 Content-Length 一致），闸门未中途掐断（16–20 KB/s 下这篇本就需 500–625 s）；`arxiv.org` 一次成功，域名回退暂无真实触发记录 |
| 2026-11-16 | P2 收口落地（6 任务，`35a6847`…，`6bcf595`/`c608be4`/`1e7b8c0`）：`sources/fetch.py`（arXiv PDF 定位/下载/校验/缓存 + 三类失败）、`SqlSourceVersionRepository.update`（只写 `local_path`）、`run_deep_read`（复用已发现版本、不建第二个 work、`_synthesize` 从垂直切片逐字抽出、`sources_deep_read` 首个写入点）、`run --live`/`--max-sources`（与 `--source` 互斥、拒绝分支前置到 `init_db()` 之前）、memo Scope/Gaps/Executive 三段据实；测试 450→**475**（收集 452→**477**），既有 `test_vertical_slice.py` 3 条零改动。**实跑 8 轮**（1 成功、4 失败、3 中断，全部记录在评估报告）：① 3/3 读不到且 CLI `KeyError: 'report_path'`；③ `run_e6c4b65ce27d` **fetched 1 / failed 0 / COMPLETED / exit 0**（74 主张 / 425 证据 / 33 verified 中 1 篇读完）；④ 3 篇跑 16 分钟卡住 → 查出缓存键按行导致同篇 30 MB 重复下载；⑥⑦ arXiv 与 Crossref TLS 握手超时 → 36 verified 中 0 个可读，但失败路径正确出 memo + 退出码 1；⑧ 54 候选后下载 20 分钟无进展被停。四处修正：失败分支写 memo 并返回 `report_path`；排序可读性优先且内容键（`_deep_read_order` 抽成纯函数，两条用例锁「同一批候选两次 run 读同一篇」）；缓存文件名改 PDF URL 摘要（真实目录上验证两个不同行 id 零请求命中同一文件）；`pdf_url_for` 认 `10.48550/arxiv.<id>`。新增 ADR-038；已知限制改记 24/25/26/27（可读面 18/33 且机制在 provider 丢 `pdf_url`、`local_path` 相对 CWD、arxiv.org 链路不稳、arXiv 速率条款未遵守） |
| 2026-11-16 | **HD-022-E 大规模测试收口**（`docs/evaluation/2026-11-16-preview-large-scale.md`、`2026-11-16-preview-mutation.json`）：新增 12 条用例（`test_html_fetch_limits.py` 7 条 + `test_preview_semantics.py` 5 条），测试 502→**514 passed / 2 skipped / 516 collected**。真实抽样 4 篇：2 篇冷启成功合计 1 073 180 B / 30.328 s（`2504.14249` 591 904 B / 21.531 s / 71 769 chars / 1 090 blocks；`2411.07445` 从 `pdf_url` 认 id，481 276 B / 8.797 s / 47 989 chars / 1 010 blocks），热命中 0 请求；失败 `HTTP_404`、`NO_ARXIV_IDENTITY` 各 1。变异探针 10 条 **killed 10 / survived 0**；真库只读复核 528 行 / 1 行 `preview_path` 非空；未发现新实现缺陷。无新依赖，`pyproject.toml` 未改 |
| 2026-11-17 | **P7 Falsification 落地**（计划 `docs/superpowers/plans/2026-11-17-p7-falsification.md`，审验 `…-review.md` 打回后重写）：① 数据面 `FalsificationVerdict`（`ALL_KNOWN` / `NEW_SOURCES`，**无 `SUSPECT`**）、`EventType.FALSIFICATION_SEARCHED`、`FalsificationAttempt`、`falsification_attempts` 表（新表由 `create_all` 建，未登记 `_ADDED_COLUMNS`）、`SqlFalsificationAttemptRepository`；② `sources/counter_query.py` 按 **7 段身份键**取 `subject` / `dataset`（段 0 不可用时 `"" == "None" == startswith("self@")` 三谓词，回退 `method_profiles.name` → 句内方法名样 token → 论文标题前 5 词）；③ `Supervisor.run_falsification`（后置只读：不改 `run.status`/`current_phase`、不记预算、不改 `Claim.status`；已知源按 `_version_key` 同规则剔除；每 claim 一个提交点）；④ memo `# Falsification`（Uncertainty 之后、Gaps 之前）+ CLI `falsify <run_id> [--max-claims] [--fixture]`。**依据是实测而非估计**：582 条真实标题上 `negative`/`fail to`/`does not`/`worse`/`limitation` 各 **0** 命中、`degrad` 57% 但全是主题词（故删），214 条摘要上 `degradation` 100%、`limitation` 28%（多为 "limitations of existing methods"，故不收）；选样门槛（含 `dB`/`%` 且不含 `Rows =`/行首 `Method`）把验收 run 的 48 条压到 5 条取前 3。测试 518→**531 passed / 2 skipped**（+14 条），三条变异探针（删已知源剔除 / 去 SUPPORTED 过滤 / leads 恒空）在副本上 **3/3 killed** 且各绑唯一用例。真实 `run_4b2bd0da29b4`：claims 3 / attempts 3 / searches **18**（3×2×3 providers，旧稿按单 provider 写成 6）/ leads 0；`report` 渲染出段。**残留**：`self@` 回退只能取句内第一个方法名样 token，`c_82f3037dd0c4` 因此取到 baseline `CBDNet`（记档）。另修正一处**测试污染**：新用例最初未挂 `db` fixture，14 个测试 run/18 attempts 落进真实库，已备份并清理（TEMP 备份 `research_os.db.bak-20261117-p7test`），全部用例补 `db` |
| 2026-11-17 | **P8 离线计分器落地**（计划 `docs/superpowers/plans/2026-11-17-p8-evaluation.md`，审验 `…-review.md`）：① `src/research_os/benchmark/{tasks,metrics,runner,controls,baselines}.py`（任务 JSON + `sha256` 语料钉、7 项指标 + `forbidden`/`method` 状态机、local runner、concat/rag 抽取式对照、Baseline A/B prompt 与录制报告读取）；② `benchmarks/tasks/aioir_001..005.json`（5 任务 × 3 facts，15 条全部逐字语料校验）；③ CLI `bench --tasks --out [--task] [--controls] [--db]`，默认独立 `reports/bench/bench.db`；④ 零新表/零迁移。**实跑 5 任务 + 2 对照**（语料钉一手 PDF/HTML 后重跑）：ResearchOS 15/15 facts、0/110 unsupported major、1007/1007 引文可定位、1,004 claims、899,872 memo chars、8.22 s；concat 15/15（5,632 claims / 813,057 chars）；rag top-12 1/15（60 claims / 12,270 chars）。**主指标不判别**（claim 全为逐字抽取，unsupported 恒 0）；Baseline A/B / citation-support / L1–L4 / contradiction recall 未测。测试 532→**571 passed / 2 skipped / 573 collected**（+39）。**审验打回后的 P0 处置**：ADR-039 补四点；计划补 `create_run` 前置；拒绝「major 加 SUPPORTED」（分子会恒 0），保留 status-agnostic 并用合成 `1/2` 用例提供判别力；`citation_integrity` 改名 `citation_locatability` 并单列 `citation_support: NOT_MEASURED`；空 contradiction probes 改 `NOT_MEASURED`；AnyIR/WeatherPrompt 语料钉从派生 `.txt` 改一手 `.html`；`documents_read` 加 `Path.exists()`。三条变异探针在仓库副本上实跑 **3/3 killed**，各绑唯一红用例。报告 `docs/evaluation/2026-11-17-p8-benchmark.md`；HD-024 |


本批次标注于 2026-11-14 深夜冻结，最终修订与文档同步发生在 2026-11-15 上午；维护记录取提交日，报告/spec 文件名沿用决策日 11-14。

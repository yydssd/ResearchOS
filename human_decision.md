# ResearchOS — 人类决策记录（Human Decision Log）

> **目的**：记录项目所有者（人类）做出的、影响项目方向 / 范围 / 约束的决策，使人类决策与 Agent 技术决策边界清晰、可审计。
> **分工**：由实现派生的技术决策（ADR）登记在 `architect.md` §7；本文件只记录人类明确做出的决定。
> **权威参考**：`ResearchOS-Implementation-Plan.md`（v1.1，下称"计划"）；`architect.md` 为本项目架构的单一事实来源。

---

## 记录格式

每条决策包含：日期 · 决策内容 · 上下文/理由 · 状态（`ACTIVE` / `SUPERSEDED`）· 影响。被替代的决策标记 `SUPERSEDED` 并保留，不删除。

## 决策日志

### HD-001 项目落地目录与权威计划基线
- **日期**：2026-10-18
- **决策**：ResearchOS 项目落地于 `D:\ResearchOS`；以 `ResearchOS-Implementation-Plan.md`（v1.1，含同版 HTML）为权威计划文件，项目所有工作（阶段、验收、开发顺序）均参照该计划执行。
- **理由**：项目所有者明确指定存放位置并要求参照 plan 文件，避免工作方向漂移。
- **状态**：ACTIVE
- **影响**：所有实现以计划 §1–§37 为验收依据；计划更新须同步（见 architect.md 维护约定）。

### HD-002 维护架构说明与人类决策日志
- **日期**：2026-10-18
- **决策**：维护 `architect.md`（架构单一事实来源）与 `human_decision.md`（人类决策日志）两份活文档，随项目演进持续更新。
- **理由**：项目所有者明确要求，保证架构与人类决策全程可追溯。
- **状态**：ACTIVE
- **影响**：新增方向性决定先登记于此；架构变更登记于 architect.md §7。

### HD-003 当前目标为 MVP-1（Evidence Research System）
- **日期**：2026-10-18
- **决策**：以计划 §4 的 MVP-1（证据研究系统：Question → Search → Verification → Evidence → Claims → Claim–Evidence Graph → Contradictions → Memo）为当前交付目标；遵循计划 §30 的 17 步开发顺序与 §31 的四周路线，不跳跃到 Step 17（Coding Agent 集成）。
- **理由**：计划既定目标与路线；项目所有者选择按计划推进。
- **状态**：ACTIVE
- **影响**：Phase 0–8 按计划逐阶段推进，先完成第一垂直切片（P1）再接实时搜索。

### HD-004 architect.md 必须一目了然并时刻反映进展
- **日期**：2026-10-18
- **决策**：`architect.md` 用于记载项目**当前**的架构：格式必须一目了然（快照式，非计划复述），内容必须与项目实际进展一致，且每次架构/进度变化都必须时刻维护更新（并在文末维护记录追加一行）。
- **理由**：项目所有者明确要求，避免文档与实现脱节、成为不可读的冗余长文。
- **状态**：ACTIVE
- **影响**：architect.md 已重写为精简快照式；后续任何阶段推进、ADR 变更、技术栈调整都必须同步更新该文件。

### HD-005 使用 conda 环境 reOS 运行项目
- **日期**：2026-10-18
- **决策**：项目运行环境改用 conda 新建的 `reOS` 环境（Python 3.12，位于 `D:\Anaconda\envs\reOS`），不使用 venv。
- **理由**：项目所有者明确要求使用 conda 环境。
- **状态**：ACTIVE
- **影响**：所有命令以 `D:\Anaconda\envs\reOS\python.exe` 执行；已弃用的 `.venv` 已删除；包以 editable 模式安装（`research-os` 0.1.0）。

### HD-006 为项目时刻维护好注释
- **日期**：2026-10-18
- **决策**：代码注释必须随项目时刻维护——模块 docstring、公共类/函数 docstring、非显然实现细节的原因注释都要齐全，并在每次代码改动时同步更新。
- **理由**：项目所有者明确要求。
- **状态**：ACTIVE
- **影响**：已补全 cli/main/chunks/tasks/loader 等公共接口注释；规则写入 architect.md「维护约定」，后续新增/修改代码按此执行。

### HD-007 第二天（W2）范围限定为 Phase 2 源层
- **日期**：2026-11-12
- **决策**：第二天只做计划 §14 的 Phase 2「Source Discovery and Verification」——搜索抽象、候选模型、DOI/arXiv/标题/作者规范化、版本合并、canonical work、核验与 source tier；**不**同时推进 P3（多格式加载、定量证据）。
- **理由**：项目所有者确认按计划单阶段推进，先把源层做扎实再叠加证据质量，避免单日交付范围过大。
- **状态**：ACTIVE
- **影响**：W2 的 P3 顺延为下一工作日任务；P2 验收以"≥10 候选、版本合并、verified 可分"为准。

### HD-008 项目纳入 git 版本控制
- **日期**：2026-11-12
- **决策**：为 `D:\ResearchOS` 初始化 git 仓库，W1 代码与文档作为基线提交，此后按阶段提交（本次拆为 4 个提交）。
- **理由**：项目所有者选择初始化 git，便于回滚、审计与逐阶段追溯。
- **状态**：ACTIVE
- **影响**：`research_os.db`、`reports/`、`.pytest_tmp/` 等运行时产物继续由 `.gitignore` 排除；`docs/superpowers/` 下的设计与计划文档纳入版本管理。

### HD-009 第三天（W2 后半）范围限定为 Phase 3 证据质量
- **日期**：2026-11-12
- **决策**：本日只做计划 §15 的 Phase 3「Evidence Quality」——多格式加载（HTML / README）、文本分块落库、**逐字可验证的字符偏移**、位置缺失证据一律拒收、定量证据（数据集 + 指标 + 数值）结构化；**不**推进 P4 主张归一化、P5 矛盾判定、P6 memo 深化。
- **理由**：承接 HD-007 的单阶段推进原则。P3 是"证据可追溯"这一核心不变量的最后一段硬基础——若偏移不可验证就进入主张层，后续所有结论的溯源都会变成近似而非精确。项目所有者认可先把它做死。
- **实现派生决策**（登记于 architect.md ADR-014~017，不属人类决策）：HTML 结构抽取用标准库 `html.parser` 而非引入 bs4；位置缺失的处置选择"拒收 + 记事件"而非"降级保留"；定量抽取用确定性启发式而非 LLM；单位判定只看数值紧邻窗口。
- **状态**：ACTIVE
- **影响**：`Evidence.chunk_id` 从此必须可解析到 `chunks` 表；`SourceCandidate.abstract` 明确不得成为 Evidence；W3 起 P4 主张层可以建立在"每条证据都能回到原文精确字符区间"的前提上。

### HD-010 第四天（W3 起点）范围限定为 Phase 4 主张合成
- **日期**：2026-11-12
- **决策**：本日只做计划 §16「Claim Synthesis」——块级 scope 继承、主张 identity 键、按身份合并、支撑性/质量标记、memo 呈现；**不**推进 P5 矛盾判定、P6 memo 结构重排、P7 反证搜索。合并判据按人类选择定为**确定性规则优先**（不引入 LLM 归一化），且数值进入 identity（同一 identity 但数值不同不合并）。
- **理由**：承接 HD-007/HD-009 的单阶段推进原则；矛盾判定的质量完全依赖本层的范围区分是否做对，先把它做死再叠加。
- **过程说明**（不改变决策，属实现发现）：设计初稿在 10 篇真实论文上完整 identity 命中 0/215，据此改为块级继承，并把"数值入 identity""`UNSUPPORTED` 只表示无支撑证据"等结论登记为 architect ADR-020~022，而非新的人类决策。
- **状态**：ACTIVE
- **影响**：P5 的输入被定义为"同 scope、方向或数值不一致"的主张集合；真实语料上跨源合并几乎不触发，其验收证据来自构造夹具。

---

### HD-011 留出集暴露的缺陷按"P4 修补"处理，不另开阶段
- **日期**：2026-11-12
- **决策**：20 篇未见论文的留出评估跑完后，暴露的三处问题（参考文献被当证据；task 继承率失真的信号 bug + 文档级兜底；`Motivated`/`Extensive` 被当方法名、推断主语不可区分）就地作为 **P4 修补**处理完再进 P5，**不**把 dataset 覆盖率低、代词/表格指代当作 P4 的待办去解。
- **理由**：前三条是"结论→主张→证据"链上的**正确性缺陷**（错误证据、错误身份、不可区分的归属），会让 P5 建立在错的前提上；后一条是**能力边界**（论文用 "this dataset"/"Table 2" 指代，需要表格解析或代词消解），把它塞进 P4 会让本阶段无限膨胀，且它不损害已产出结论的可信度——只是让 83% 的主张无法参与合并。
- **过程说明**（不改变决策）：留出集三轮指标变化——证据 6703→4814（剔除参考文献）、task 覆盖 11%→98%（文档级兜底）、合并门槛 184/1090(17%)→111/1063(10%)（假方法名被剔除后，真实满足率反而更低）。跨文档合并三轮均为 0 组。
- **状态**：ACTIVE
- **影响**：P5 的输入明确为"111 条满足门槛的主张 + 936 条仅有无结构数值的主张"两类，矛盾判定不能假设 dataset 一定可得；dataset 补全登记为独立技术债（architect 限制 11）。

---

### HD-012 P5 判定不得建立在“标签相同/相反”上，先修 P4 的方向语义
- **日期**：2026-11-13
- **决策**：项目所有者否决了 P5 规格初稿的三条判定逻辑——① `UP` vs `LEVEL` 不是对立关系（`LEVEL` 当前全部是“报告了一个数值”，「提高 PSNR」与「报告 PSNR 为 30 dB」可以同时成立）；② 方向相同不足以判 `COMPLEMENTARY`，更不能给 `HIGH`；③ 缺失 `conditions` 不得当作“条件相同”。据此先把 P4 的 direction 语义改为四值（`UP` / `DOWN` / `LEVEL`=明确无改善 / `None`=无数值方向断言），再让 P5 在**范围被证实相同**的前提下判真矛盾。
- **理由**：这三条都是“用一个不可靠的信号替代证据”。direction 是词表抽取的结果，`LEVEL` 的语义被 `achieves/reports` 污染；conditions 覆盖率仅 2.6%，空列表只说明没抽到。若不修，P5 会把「不同设置的独立结果」或「一句数值陈述」判成领域分歧，直接损害整个系统的可信度。
- **代价（实测并接受）**：direction 修正后 P4 合并门槛从 111 条降到 75 条（36 条 `reports X dB` 失去方向）；真实语料上 `TRUE_CONTRADICTION` 预期为 0，该类召回只能由构造夹具验证。
- **状态**：ACTIVE（**2026-11-13 已实施**：`direction` 四值化、`reduces error`/`reduces PSNR` 宾语极性、否定式优先；见 ADR-026）
- **影响**：P5 规格 §4 增加“前置修正”与 TDD 要求；验收从“总准确率 ≥85%”改为分别报 `TRUE_CONTRADICTION` 的 precision / recall、5×5 混淆矩阵、跳过比例与两轮独立标注一致率。

---

### HD-013 真矛盾不可达时，先补 conditions 而不是放宽门槛
- **日期**：2026-11-13
- **决策**：面对「按严格门槛真矛盾在真实语料恒为 0」，选择**在 P5 内扩充 conditions 抽取**（backbone / degradation / baseline / training 四类），而不是①接受空跑、或②放松「双方条件必须显式相等」的门槛。
- **理由**：空跑会让 `TRUE_CONTRADICTION` 成为一个永远为空的类型，给人「已覆盖」的错觉；放宽门槛则等于回到「用缺失当证据」，与 HD-012 冲突。补条件是唯一能同时保住语义与产出的路径。
- **实测代价（已接受）**：conditions 覆盖 2.6% → 13.4%（四类模式）→ **64.3%**（加块级继承）。但严格门槛下可达性**仍为 0**，且根因不在 conditions：语料 1063 条主张里只有 2 条 `LEVEL` + 16 条 `DOWN`（1.7%），98.3% 为非负向（`UP` 或仅报数值的 `None`），方向对立对结构性不存在。报告必须写明「该类召回无法在真实语料验证」。
  - **口径补记（2026-11-13 傍晚）**：以上是决策当时的测量。前置修正后同一批 20 篇重测为 **1075** 条支持主张、`UP 372 / DOWN 16 / LEVEL 2 / None 685`，非负向仍为 98.3%（1057/1075）；块级条件覆盖按块统计为 69.1%。结论不变，当前数字以 `docs/evaluation/2026-11-13-p5-contradiction.md` 为准。
- **状态**：ACTIVE（**2026-11-13 已实施**：四类条件 + 三级继承，覆盖率 2.6% → 69.1%；见 ADR-027。重测合并门槛为 73 而非预估的 71）
- **影响**：P5 计划新增前置修正任务（direction 语义、conditions 扩充、subject 单位词过滤 `dB`→`db`）；P4 合并门槛由 111 降至 73。

---

### HD-014 条件相等分「证实」与「假设」两级，继承只用于否证相同
- **日期**：2026-11-13
- **背景**：P5 Task 3 落地「三级继承」后，块级 conditions 覆盖率从 2.6% 升到 69.1%（实测 13871 块）。但其中 `heading` 只占 5.1%，其余 64% 全靠 `section-first-mention`——即「本节首个提到条件的句子这么说」。而这句恰好常常是消融/对比句（「With a CNN backbone the gain disappears」），后文「The full model reaches 32.8 dB」会被盲继承成 `backbone=cnn`，与被消融的变体相反。
- **决策**：**不在抽取层收窄**，改在**判定层**分级。`conditions_from` 为 `sentence` / `heading` 时，条件相等可支持 `TRUE_CONTRADICTION`；为 `section-first-mention` 时，条件相等**不足以**支持，降为 `INSUFFICIENT_EVIDENCE`（cascade 第 7 行）。继承条件**不相等**仍然有效。
- **理由**：① 用「跳过对比/消融句」的正则收窄只能把覆盖率从 69.1% 降到 62.9%，代价是 `Implementation Details` 这类正常设置段被一起误跳——坏交易；② 错误是不对称的：继承条件不同，足以否证「同一实验」；继承条件相同，不足以证明。把对称的 `==` 改成有方向的判断，才是与 HD-012/HD-013 一致的做法；③ 「假设相同」与「用缺失当证据」是同一错误的两个方向。
- **代价（已接受）**：`TRUE_CONTRADICTION` 从此实际要求双方 `sentence`/`heading` 级条件，可达性进一步收紧——但真实语料上它本就是 0（HD-013），所以没有减少任何真实产出，只是把「不许瞎断言」落到了代码里。
- **状态**：ACTIVE
- **影响**：P5 规格 §5 级联表新增第 7 行、原第 7 行改为 7b；§9 语义验收第 5b、7 条重写；D13 重写；§10 限制 8 补充实测数据。P5 计划 Task 5 的级联实现必须按新表执行。

---

### HD-015 夹具准确率不得当作 P5 的质量结论
- **日期**：2026-11-13
- **背景**：P5 的 26 条夹具全部通过，`TRUE_CONTRADICTION` precision / recall 都是 100%，看起来是强证据。但标注是照 spec §5 的级联表推出来的，与实现同源；协议要求的第二轮盲标没有做（`ANNOTATION.md` pass log 记为 not performed）。
- **决策**：这个 100% 在 README、architect、spec、评估报告四处都**必须**写成「回归锁，非独立验证」，并在评估脚本的运行输出里直接打印这句说明。**不**把「≥85% 准确率」当成本阶段的验收通过条件。
- **理由**：用户此前已指出「由规则反推构造样本会让准确率虚高」。把虚高的数字写成成绩，比没有数字更糟——它会让后续阶段误以为矛盾判定已经过验证。真实可用的证据只有两条：留出集的五类分布，以及 24 段真实引文的逐字可查。
- **状态**：ACTIVE
- **影响**：`docs/evaluation/2026-11-13-p5-contradiction.md` §2.1；`scripts/evaluate_contradiction.py` 末尾固定提示；P8 Evaluation 若要验收矛盾判定，必须先补独立标注。

---

### HD-016 方法获取能力先做只读度量，标注与系统产出流程隔离
- **日期**：2026-11-14
- **背景**：`Agent in MC` 主题 20 篇全新论文留出集暴露定量通道归零；复审权威计划发现 §15 的 `method` 字段只是常量占位、§16 七维度里 architecture/training setup/model scale/evaluation protocol 无落点、§2.5 把 evidence extraction 等列为 LLM 场景而实现全是确定性词表。
- **决策**：「方法获取」范围取广义 (b)（身份 + 描述 + 实现细节 + 可复现设置）；路径走 C 先度量、不动实现；标注基准选 owner-derived，显式声明非独立／非盲标；只算可获取率 `A` 与系统覆盖率 `C`，**不建 gold label、不算正确率**；标注阶段与系统产出严格流程隔离（`labels.json` 冻结后才写审计脚本）。
- **理由**：HD-015 的 self-consistency 教训——`present` 是 `C` 的分母，若标注时看到系统产出，分母会被无意识地往系统侧靠；仅声明「非独立／不算正确率」不足以防自证，防线必须落在流程与提交顺序上。改词表或引入 LLM 会连带改写全部实测数字，需独立度量周期，不在本批次顺手做。
- **状态**：ACTIVE
- **影响**：新增 spec / plan / 标注夹具 / 审计脚本 / 评估报告；`architect.md` 维护记录同步；§2.5 未逐项登记 deviation ADR 与既有 `coverage` 口径列为独立待办。

---

### HD-017 L3 引文改判据（整句 + 三禁），接受覆盖率下降
- **日期**：2026-11-16
- **背景**：L3 首测拿到 `19/20`+`20/20` 之后做形式检查：290 条要点里只有 15 条（5.2%）是完整句，214 条从句子中间开始、丢了主语（`analyze failed …` 对应 `…, allowing LTLCrit to analyze …`）。三条防线（逐字／≥4 词／唯一）按设计 §7.4 判定全部放行——它们不检查句界。诊断：prompt 只要求「≥4 词 + 唯一」，模型就在引「承载主张的最小片段」。
- **决策**：① 把「引文必须是整句」写进设计 §7.4 第 4 条（D33）并实现（`66f11a9`）。此前 `2dc4c6b` 因撞 5 条严格照旧设计写的夹具而回滚（`0da3e5b`），改按「先改设计 → 改夹具 → 改 prompt → 重录 → 重测」的顺序重做。**接受覆盖率下降**：`19/20`+`20/20` → `16/20`+`17/20`（完整句率 98.1%）。② 追加三条陈述禁令（不得引入引文之外的对比、不得放宽/收窄对象、不得把 `can/may` 说成 `does/is`）；**否决**初版的「图注宁可少给要点」（压到 `11/20`+`15/20`），改为「某块不支持就跳过该要点，不因此跳过整篇」，得 `14/20`+`14/20` 作现役配置。
- **理由**：三条防线是形式判据，能保证「可定位」但不保证「说得对」；半句引文让任何下游人工核对都失去意义（判的是片段，不是论断）。覆盖率下降是规则在生效的证据，不是退化——用「少抽但对得起引文」换掉「多抽但抽错」，符合 §2.2 与 HD-015 的口径。初版禁令的代价（掉 5 格）与收益（支持率未变）不成比例，故回调。
- **状态**：ACTIVE
- **影响**：设计 §7.4 第 4 条 + D33；`research/method_description.py::_locates` 加首尾句界检查（标题行不计入句内）；5 条夹具改整句；40 篇重录（173 KB）；`architect.md` 已知限制 17/18/18a 与维护记录同步。**L3 仍只可报覆盖率**：85% 是模型判模型，人工锚点 8/10（已知限制 23）。

---

### HD-018 P2 收口范围：先补「取回全文 + 一条命令」，不顺手做 P7/P8
- **日期**：2026-11-16
- **背景**：计划 §14 / §31-Week-2 的交付物 `Question → live search → verified works → **deep read selected sources**` 只完成了前半段：`sources/` 能发现并核验元数据，但全仓库**没有任何取回全文的代码**（`grep download|fetch|pdf_url|fulltext` 零命中），最后一段仍靠人工把本地路径传给 `run_vertical_slice`；§36 的单命令、≥5 基准任务、Baseline A/B、5 项指标报告、反证搜索均未开始。用户以「ok」批准把下一阶段定为 P2 收口。
- **决策**：① 范围 = 取回全文 + 一条命令端到端 + memo 的 Scope/Gaps 两段据实；**不含** P7 反证搜索、P8 基准与 §23 Reviewer。② 实现约束写死（计划 D1–D8，实现中不得变通）：复用 discovery 已落库的 `SourceVersion`、**不建第二个 work**；不改 `run_vertical_slice`，另开 `run_deep_read` 并把切片后半段抽成 `_synthesize`；只取可标识定位的 PDF（arXiv id / `.pdf` URL），其余记 `SOURCE_UNAVAILABLE` 而不是跳过；缓存键 `source_version_id`，命中即不发请求；CLI `--live` 与 `--source` 互斥、冲突非零退出。③ 取回计数写进**既有** `ResearchBudget.sources_deep_read`（`models.py:285`，此前全仓库零写入点而 `exceeded():293` 在读它），**不加字段、不加迁移**。④ 计划文件 `docs/superpowers/plans/2026-11-16-p2-fulltext-closeout.md`（6 任务）。
- **理由**：P2 的「元数据已核验」与「能读到全文」是两件事，前者已完成、后者为零。不补全文，P8 的 5 项指标没有输入、P7 的反证也没有可针对的原文；先做 P8 等于在同一份人工传参上把基准做两遍。排序据此定为 P2 收口 → P8-a（5 任务 + 4 项确定性指标）→ P7（反证搜索）→ P8-b（Baseline A/B）。
- **状态**：ACTIVE
- **影响**：`sources/fetch.py`（新）、`SqlSourceVersionRepository.update`（只写 `local_path`）、`supervisor.run_deep_read` + `_synthesize`（逐字抽出）、`EventType.SOURCE_FETCHED`（普通事件，不新增 `FailureType`）、memo `RunGraph.discovery_stats`/`fetch_stats`、CLI `run --live`/`--max-sources`；`architect.md` 阶段状态 P2 行改为「元数据面 DONE、全文与单命令收口中」，ADR-038 与已知限制 24 的关闭在实现落地后由计划 Task 6 登记。`pyproject.toml` **不需要改**：httpx 与 PyMuPDF 已在依赖内，基准任务用 JSON 不用 YAML（§35 依赖纪律）。

---

### HD-019 实跑倒逼的三处口径修正（取代 HD-018 的缓存键约束，待用户复核）
- **日期**：2026-11-16
- **背景**：HD-018 批准后按计划落地，联网实跑三次（记录见 `docs/evaluation/2026-11-16-p2-live-run.md`）：① `--max-sources 3` → `fetched 0 / failed 3` 且 CLI `KeyError: 'report_path'`；② 中途停止；③ `--max-sources 1` → `fetched 1 / failed 0 / COMPLETED / exit 0`。①②暴露的是设计口径问题，不是网络问题。
- **决策**：三处修正，均已实现并由用例锁定：
  1. **失败分支也写 memo 并返回 `report_path`**。原设计只让成功路径产出 memo；失败路径返回 `memo=""`、无 `report_path`，CLI 打印它时抛 `KeyError`，把「读不到」变成「崩溃」，恰好违反验收表第 4 条。
  2. **版本排序改为可读性优先**：`(有 arxiv_id ? 0 : 1, tier, year, id)`。原 D4 口径是 tier 优先；但 `OFFICIAL_PUBLICATION` 的字典序在 `PREPRINT` 之前、且官方版本多是 DOI 落地页（`pdf_url_for` 返回 `None`），于是 3 个额度全给了读不到的源——3/3 失败是可预期结果。这条**修改了 HD-018 未明写的排序口径**。
  3. **缓存文件名取 PDF URL 的 sha256 前 16 位**，取代 HD-018 写死的 `source_version_id`。每次 run 都为同一篇论文新建 `SourceVersion` 行，键必然不同：实测同一篇 arXiv 2501.12981 的 30 425 655 字节 PDF 在 `data/pdfs/` 里存在**两份**（`sv_0dc6f4b68fe5.pdf`、`sv_2bdf576982d3.pdf`）。**这一条明确取代 HD-018 的「缓存键 `source_version_id`」约束。**
  4. **排序第 4 键改为内容键**（`arxiv_id`/`doi`/`url`），不再用行 id。行 id 每轮新铸，实测同一问题两次 run 选中两篇不同论文（2501.12981 → 2205.08839），使 ADR-038 写的「同一批输入读同样的源」跨 run 不成立。排序抽成 `_deep_read_order()` 以便单测。
  5. **`pdf_url_for` 认 arXiv 的 DOI 形式**（`10.48550/arxiv.<id>`）。实测两轮 arXiv/Crossref 握手超时、只剩 OpenAlex 时，36 个 verified 全不可读，而其中 6 条带着这种 DOI——不认它，等于对着一篇手上有 id 的论文说「读不到」。
- **理由**：三条都有实测数字支撑（同一输出/同一目录可复现），且都不改变「宁可少读不可假读」的原则。排序与缓存键改变的是**效率与命中率**，不是证据口径；失败写 memo 改变的是**可观测性**。
- **状态**：ACTIVE（待用户复核）。若用户否决任一条，回退面很小：排序一处 sort key、缓存键一处 `_cache_name()`、失败分支一处写盘。
- **影响**：`ADR-038` 已按本决策改写（含排序与缓存键）；`architect.md` 已知限制 24/25 记录可读面与 `local_path`；多篇吞吐与跨 run 联网命中**未验证**，已写进评估报告 §5。

---

### HD-020 业界先例对照后的四项待拍板（pdf_url 收不收、arXiv 要不要节流、缓存键要不要版本段、memo 要不要写选源规则）
- **日期**：2026-11-16
- **背景**：针对 P2 实跑暴露的 5 处问题做外部调研（`docs/research/2026-11-16-p2-prior-art.md`）。结论：五处没有一处是本仓库独创，前四处业界有明确规范（OpenAlex `pdf_url` 的 null 语义与 best-OA 排序、内容寻址缓存键、row-order invariance、arXiv DOI 指向 `/abs`）；第五处是我们对 arXiv 明文条款的违反。核对本地代码另查出两件事：`parse_openalex_payload` 的 `_SELECT` 与 `url` 赋值**在入库前就把全文地址丢了**（限制 24 的机制），`discovery.py` 的 query 循环**对 arXiv 无 3 秒间隔**。
- **决策（四项，逐项独立，可只批其中一条）**：
  1. **discovery 保留 `pdf_url`**（OpenAlex 每个 location 的 `pdf_url` / `best_oa_location.pdf_url`；Crossref `link`），`pdf_url_for` 优先用它、DOI 形态推断退为兜底。理由是免费字段、直接抬高可读面；**代价是改变「哪些源被称为可读」的口径**，且会连带改 memo 与评估数字。
  2. **arXiv provider 加 3 秒节流**（单连接已有）。理由是合规 + 避免将来真被限流时归因污染；**代价是每次 live 多等约 3 秒**（2 个 query）。注意：⑥⑦ 的超时发生在 TLS 握手，**不能**用「被限流」解释它们。
  3. **缓存键加 `v1` 版本段**（`_cache_name` 内部）。理由是 OxyMake 的做法——键格式变更应显式失效，而我们是隐式失效（旧 `sv_*.pdf` 变成不再被命中的垃圾，靠手工复制文件补上）；**代价是现存 5 个缓存文件再次全部失效**（其中 3 个是 30–39 MB）。
  4. **memo 写明选源规则**（「读完的这几篇是按什么顺序选的」）。理由是 arXiv 2609.26977 把 tie 规则列为报告的一部分；对照本仓库，memo 只说「33 verified 中 1 篇读完」，读者无法判断这 1 篇是可读性最高的还是碰巧排前的。改动是一句文本 + 一条用例。
- **理由**：这四项都能单独成立、单独回退，且都不触及证据口径（不改变「什么算证据」）。放在一处是为了让用户一次看到代价：1 与 3 会改动既有产物（可读面数字、缓存文件），2 会改动 live 时长，4 只改文案。**不擅自实施**的原因：1 与 3 会重写已经交付的评估数字，须由用户决定是「先修好再评」还是「先记着、等 P8 一起改」。
- **状态**：ACTIVE（用户「都可以加上」= 四项全批，已全部落地，计划 `docs/superpowers/plans/2026-11-16-hd020-live-fidelity.md`）
- **落地结果**：① `pdf_url` 进了数据面（`SourceCandidate`/`SourceVersion` + 两张表 + `_ADDED_COLUMNS` 迁移 + repo 往返），OpenAlex/Crossref/arXiv 三家都产出它，`pdf_url_for` 以它为第一优先；② `ArxivProvider` 3 秒间隔（实例级，`clock`/`sleep` 可注入）；③ `_cache_name` 带 `v1-`，现存两个可确定的文件已无损改名并在真实目录上零请求命中；④ memo Scope 段写明 `most-readable-first` 规则。测试 475→**487**（收集 477→**489**）。**第 ⑨ 轮复测（`run_aeaad45142e9`）成功**：33 verified 中两种口径对比 **可读 8 → 18（+10，零损失）**，`--max-sources 1` 读到 TransWeather（出版社 DOI、`arxiv_id` 为空，修前不可读），275 s / exit 0。**多篇吞吐仍未测得**；ADR-038 与限制 24/27 已同步改口径。
- **影响**：四项落地时的具体选择——① 排除 `oa_url`（只用 location 级 `pdf_url`，因为 OpenAlex 明说 `oa_url` 可能是落地页）；② 节流放在 provider 实例层（覆盖同 run 内多 query；两次独立 run 是不同的进程，不共享状态，故**不声称跨 run 合规**）；③ 键格式以 `v1` 起步，现存两个 URL 可确定的缓存文件已无损改名；④ 用例 `test_the_scope_says_how_sources_were_chosen`。ADR-038 的地址优先级与缓存键、限制 24/27 均已同步改口径；评估报告 §8 记录「未联网复测」。

---

### HD-021 排序第 3 键 `year` 的方向（最老优先 vs 最新优先）

- **日期**：2026-11-16
- **背景**：最小验证集（评估报告 §9）跑了两次同一问题的 `discover`：`run_7caf74e6d59b` 与 `run_c284a0c4f48a` 都是 54 候选 / 50 works / 54 verified，按论文身份比较 **54 篇完全重合**、第 1 名一致，说明排序是确定的。但把这两轮与第 ⑨ 轮（33 篇）对照，第 1 名从 **TransWeather 2022** 换成了 **LeRF 2020**，而 ⑨ 的 33 篇正是这 54 篇的子集（召回只增不减）。原因是 `_deep_read_order` 的 key 为 `(0/1 可读性, tier, year or 0, 内容键, id)`，**`year` 升序 = 年份越小越靠前**：多出一篇 2020 的可读官方版本，就把 2022 的挤到第二。
- **待决策**：`year` 方向如何定？
  1. **降序（新优先）**：符合「这个方法现在还成立吗」的默认直觉；代价是综述/奠基性工作可能被排到后面，且会再次改变已交付的「读了哪一篇」记录。
  2. **保持升序（老优先）**：若原始意图是「先读奠基工作」，则应把这一意图写进 docstring 与 ADR-038，并接受「召回一变、第一名就变老」。
  3. **换成引用数/影响力**：需要额外字段与一次 API 调用，属新立项范围，不是排序键的微调。
- **另外一处同源语义**：`year or 0` 使**缺年份的记录排在所有有年份的前面**。本批 33/54 篇 `no_year = 0`，未被触发；但只要换一个主题就可能触发。
- **理由**：这不是「实现细节」，而是「读哪篇」的语义。HD-019 第 2 条只定了 `(可读性, tier, year, id)` 的**位置顺序**，从没讨论 `year` 的方向，ADR-038 也只写「其次 tier / year / 内容键」——所以现在改它不构成推翻旧决策，但必须由用户定方向。
- **状态**：**PROPOSED（待拍板，未实施）**
- **影响**：改动面极小（`supervisor.py` 的 `key()` 一处、`test_supervisor*.py` 里排序用例、ADR-038 一句话、memo Scope 段的措辞）；实施后需重跑一次 `discover` 验证第 1 名变化方向。

---

### HD-022 下载闸门与 live 单事务（16 KB/s 与「中断即零记录」）

- **日期**：2026-11-16
- **背景**：`--max-sources 3` 第三次尝试（第 ⑪ 轮 `run_92493101ac1d`）在取全文阶段 6 分钟无进展、CPU 只走 4.2 秒，停。随后单测链路：`HEAD arxiv.org/pdf/2003.06792` **2 秒返回 10 069 708**（连接与握手正常），而 `GET` 同一地址 **60 秒只读到 983 040 字节 ≈ 16 KB/s**，按此速率 10 MB 需约 10 分钟。第 ⑨ 轮 5.5 MB / 275 s ≈ 20 KB/s，吻合。另外 `HEAD` PMC 直链返回 **200 但 Content-Length = 1 816**（非 PDF），`%PDF` magic 会拒——属可解释失败，不是缺陷。停下后查库发现 `run_92493101ac1d` 的 versions = **0**。
- **待决策**：
  1. **给下载加总时长或最低速率闸门**（如 max 120 s / 或 < 5 KB/s 持续 10 s 即 abort，记 `NETWORK_ERROR` 并落 `stage=fetch` 失败事件）。理由是 `timeout=30.0` 只是单次 socket 操作超时，16 KB/s 的滴流可以合法地跑 10 分钟；现状是「能读完的就是慢，读不完的无法区分」。
  2. **把 live 流程拆事务**（至少 discovery 先 commit 一次，取全文各自 commit）。现状单 `session_scope()` 包住整条流程，进程被杀即整轮回滚——不只是「崩溃丢结果」，而是**连诊断数据都没有**（选中了哪几篇、下载到哪一步，全部查不到）。
- **理由**：两条都不是性能优化，而是**可观测性**：本轮两次都因为「查不到库里有什么」而只能靠猜。1 让失败有明确类别与时长上界；2 让中断也留下可审计的中间态。
- **状态**：**ACTIVE**——两项均已落地并实测。
- **落地结果（第 2 项）**：4 个提交点（CLI discovery 之后 1 个 + `run_deep_read` 循环内 3 个），2 条新用例，**两条都做过变异探针**：删掉 CLI 的 commit → 独立连接读到 `0` 行、用例变红；删掉循环里的 commit → 另一条「第一篇已可见」变红。人工 kill 实测 `run_4432973a9340`（54 候选，discovery 完成后 `Stop-Process -Force`）：`versions=54`、`with_local_path=0`、`sources_deep_read=0`、57 条 discovery 事件、status=`RESEARCHING`；对照第 ⑪ 轮 `run_92493101ac1d` 的 `versions=0`，「中断即零记录」修掉了。测试 487→**489 passed / 491 collected**。
- **落地结果（第 1 项，下载闸门）**：`fetch.py` 改为**流式**下载（`session.stream` + `iter_bytes`，写 `.part`、边写边算 sha256、收尾 `os.replace`、失败在 `finally` 删 `.part`），并加两道闸门：`MIN_RATE_BYTES_PER_S = 5_000` + `RATE_WINDOW_SECONDS = 20.0`（滚动窗口，从**首字节**起算；窗口内速率低于下限 → `NETWORK_ERROR`，消息带 `B/s`、窗口时长、已读字节）与 `MAX_SECONDS = 900.0`（总时长兜底 → `NETWORK_ERROR`，`gave up after`）。超 `MAX_BYTES` 或非 `%PDF` 仍是 `SOURCE_UNAVAILABLE`——那是文档的事实，不是链路的事实。
  - **为什么总时长是 900 s 而不是 120 s**：16 KB/s × 120 s 只够 ~1.88 MiB，会把第 ⑨ 轮唯一读成功的 5.52 MiB 那篇（约 353 s）判失败。慢 ≠ 停滞：16 KB/s 是可用链路，真正要拒的是「速率趋零」。
  - **镜像源实测与结论**：`export.arxiv.org` 与 `arxiv.org` 是同一后端——两者 20 s 各读同一 10 MB PDF 得 **20.0 KB/s vs 18.1 KB/s**，响应头都是 `Server: Google Frontend`；arXiv 的公开镜像网络已于 **2024-09-15 关闭**（`https://info.arxiv.org/help/mirrors.html`），不存在可「优先」的更快镜像。因此**不把默认地址换成镜像**（换了只会让 `v1-` 缓存键全部失效）；改为**连接阶段失败且一个字节都没收到时**用 `export.arxiv.org` 重试一次（同一次探测里 `arxiv.org` 冷握手耗了 16.75 s，历史上还连续两轮 TLS 握手超时），缓存键仍按规范地址，所以经镜像读到的文件对后续从主站发起的调用仍是命中。
  - **用例与判别力**：`tests/unit/test_fetch.py` 12→18 条，新增「停滞判速率」「慢而稳不误杀（16 KB/s）」「永不结束判总时长」「缓存命中不触时钟」「连接失败回退另一域名」「已收到字节不再回退」。变异探针：把 `if rate < min_rate` / `if elapsed > max_seconds` 改成永不成立 → 前两条**立刻变红**；把两个常量改成 `0` / `inf` 则**不变红**（用例显式传阈值，测的是逻辑），故「停滞」一条改为不传 `min_rate`，让默认常量也被覆盖。
  - **测试**：489 → **495 passed / 2 skipped / 497 collected**。
  - **真实链路复测**：`run_9ae1b5a26b0e`（`--max-sources 1`）54/50/54、`fetched 1 / failed 0`、COMPLETED、exit 0、**745 s**，读 LeRF 2020（10 069 708 字节，与 `HEAD` 的 Content-Length 一致），落盘 `v1-438c5c0e00eaed3f.pdf`；16–20 KB/s 下这篇本需 500–625 s，**闸门没有中途掐断**——「慢而稳定能读完」得到实测确认；本轮 `arxiv.org` 一次成功，**域名回退只有单测覆盖**。
  - **ETA 闸门（同一决策的补充）**：`MAX_BYTES=40 MB` 与 `MAX_SECONDS=900 s` 本来自相矛盾（21 KB/s 下 900 s 只够约 18 MB）。现于第一个完整速率窗口用 `Content-Length` 外推，超预算立即失败（`would need ~Xs at Y B/s … budget Zs`），把 900 s 盲等压到 20 s；判据取实测速率，链路变快不会误杀（有专门用例：16 KB/s、400 KB 必须成功）。测试 495 → **496 passed / 498 collected**。
  - **「先看轻量版再决定下载」的实测边界**：arXiv HTML 体积小 11–70 倍、同速率下 14–22 s 可下完，但**完整度不稳定**——LeRF 2020 的 HTML 覆盖 PDF 里 87% 的不同数字（`Table` 18/18），`2501.12981` 只有 **12%**（`Table` 18/1，表格整体丢失）。据此**当时否决了「HTML 替代 PDF」**；**但用户随后批准的是「预览层」而非替代**（见下条 HD-022-E）：预览放行、纳入 `preview_path`，PDF 仍按需——「预览后仍要下 PDF」不再是缺点，而是设计。见评估报告 §9.8。
  - **HD-022-E 缺口收口（2026-11-17，依据 `docs/evaluation/2026-11-16-preview-large-scale.md` §6）**：① **HTML 域名回退接上**——`fetch_html` 与 PDF 共用 `_alternate_urls`，且只在「连接失败且零字节（`bytes_read == 0`）」时回退；依据是 `export.arxiv.org/html/<id>` 与主站**同字节**（`2504.14249`：591 904 B / 1 090 blocks / 71 769 chars，1.1 s vs 3.0 s），缓存键仍按 canonical，故经 export 读到的文件对主站调用仍是命中。② **memo 增加汇总口径**：Scope 段 `N source(s) were previewed as text but not read.`（仅 N>0 出现），**按最终状态统计**（`preview_path and not local_path`）而不是 `SOURCE_PREVIEWED` 事件数——否则「预览后又成功读回 PDF」的那篇会被误报为没读；真实库 `run_fef9995a59a9`（同一篇 preview+read 双有）验证该句不出现。③ **`data/html` 增加显式淘汰**：`prune_html_cache(cache_dir, keep=50)` + CLI `prune-html --keep N --cache-dir`，按 mtime 保留最新 N 个、`.html` 与其 `.txt` 同删；**不在抓取时自动删**（预览可重下，删除不可逆）。测试 514 → **518 passed / 2 skipped**（+1 回退用例、+3 prune/CLI 用例）。**真实主站失败仍未触发**，回退路径只有单测证据。
  - **HD-022-E 预览层（用户批准后落地）**：取全文前先 `fetch_html`（arXiv HTML，独立缓存 `v1h-<sha16>.html`、独立目录 `data/html/`），抽出文本写成 `<stem>.txt` 记为 `SourceVersion.preview_path`；**不进 chunks / claims**，事件发 `SOURCE_PREVIEWED` 而非 `SOURCE_FETCHED`，所以「读了几篇」的口径不变。memo 只在「有预览、无全文」时标 `(preview only: …)`。**落地时抓到一个真缺口**：`arxiv_id` 常常为空——LeRF 2020 只有出版社 DOI `10.1007/…` + `pdf_url=https://arxiv.org/pdf/2003.06792`，首轮真跑（`run_19ac39f79b81`）的 `data/html` 因此是**空的**（preview 静默跳过，`fetched 1/failed 0` 却零预览）。修法：arXiv id 还从 `pdf_url`/`url` 的 `arxiv.org/(abs|pdf|html)/<id>` 里认（`_arxiv_id_from_url`）。**复跑 `run_fef9995a59a9`**：54/50/54、`fetched 1 / failed 0`、COMPLETED，`v1h-b9e7d2259a5e2430.html` 272 311 B + `.txt` 54 434 B（37 587 chars / 513 blocks），`SOURCE_PREVIEWED` 1 条；**同一轮 PDF 直接命中缓存**（`v1-438c5c0e00eaed3f.pdf` 已在盘，整轮 17.5 s vs 首轮 745 s）——这是「缓存命中在真实 run 从未观测」的第一次实测。测试 496 → **502 passed / 2 skipped**（`test_fetch.py` +4、新增 `test_preview.py` 2 条，后者用文件库断言 `preview_path` 落盘、`local_path is None`、`fetched == 0`、`sources_deep_read == 0`、memo 含 `preview only`）。回退即删 `preview_path` 字段与 `_preview` 调用。
  - **HD-022-E 大规模测试（2026-11-16）**：新增 **12 条**用例（`test_html_fetch_limits.py` 7 条：默认 900 s 总预算、超 `max_bytes`、速率地板、落地页体、二进制体、跨行共享缓存、HTTP 500；`test_preview_semantics.py` 5 条：空抽取静默跳过、on 落盘 +1 事件、off 目录空 +0 事件、预览不进 chunks/claims、旧库迁移），副本基线 **514 passed / 2 skipped / 516 collected**。真实抽样 4 篇：两篇冷启成功合计 **1 073 180 B / 30.328 s**——`2504.14249` 591 904 B / 21.531 s / 27 490.8 B/s / 71 769 chars / 1 090 blocks；`2411.07445` 无 `arxiv_id`、从 `pdf_url` 认 id，481 276 B / 8.797 s / 54 709.1 B/s / 47 989 chars / 1 010 blocks；热命中 0 请求 0.0 s。失败两类：合成 `1801.04012` → `SOURCE_UNAVAILABLE / HTTP_404`（0.750 s，不重试）；无 arXiv 身份 `10.2139/ssrn.5365629` → `SOURCE_UNAVAILABLE / NO_ARXIV_IDENTITY`（零请求，GuardClient 一被调用即抛）。变异探针 10 条 **killed 10 / survived 0**（预览开关、`repo.update` 持久化、memo `preview only` 标注、`pdf_url` 认 id 分支、空抽取早返、`v1h-` 缓存命名空间、事件类型、时长 / 字节 / 速率三闸门）。真库只读复核：`source_versions` **528 行**、`preview_path` 非空 **1 行**；临时库 memo 探针（`fetched 0 / failed 1`，`SOURCE_PREVIEWED` payload `chars 37 587 / blocks 513`）Sources 段原文：`- Learning Enriched Features for Real Image Restoration and Enhancement (conference) — https://arxiv.org/abs/2003.06792 (preview only: data\html\v1h-b9e7d2259a5e2430.txt)`。**未发现**新实现缺陷。残留：2023 年前论文普遍无 HTML；HTML 域名回退未实现也无真实触发（`_alternate_urls` 只服务 PDF）；memo 只有单篇 `(preview only: …)`、无「N 篇已预览」汇总口径；`data/html` 无淘汰策略。报告 `docs/evaluation/2026-11-16-preview-large-scale.md`，变异明细 `docs/evaluation/2026-11-16-preview-mutation.json`。
- **审验纠正的前提**：本仓库 `session_factory` 是 `expire_on_commit=False`，且 `run`/`version` 是 Pydantic 模型——`Session.refresh(run)` 会抛错，commit 后不需要刷新（原计划写反了，已改）。
- **如实记档的残留**：下载成功→解析成功之间的**未捕获**异常仍整轮回滚（只留磁盘 PDF）；半完成轮的 `SOURCE_FETCHED`/`local_path` 会被事后 memo 计入「read」；memo 文件先于提交落盘，存在短暂文件/DB 不一致。
- **影响**：第 2 项改动 `src/research_os/cli.py`（discovery 后 commit）、`src/research_os/orchestration/supervisor.py`（循环内 3 处 commit）、新增 `tests/unit/test_live_commits.py`（2 条）；无 schema 变更、无新字段、回退即删 4 处 `commit()`。第 1 项改动 `src/research_os/sources/fetch.py`（流式 + 双闸门 + 域名回退）、`tests/unit/test_fetch.py`（+6 条）；无 schema 变更，回退即恢复原 `session.get`/`response.content` 实现。**残留代价**：16 KB/s 下 10 MB 一篇约 625 s、40 MB 上限一篇约 43 min，都在 900 s 兜底之内但会让单轮很慢——这是链路事实，不是闸门失效。

### HD-023 P7 反证搜索：只出线索，不出判定（2026-11-17）

- **背景**：`ResearchOS-Implementation-Plan.md` §19 的 P7 要求「尝试推翻」。第一版计划被审验打回（`docs/superpowers/plans/2026-11-17-p7-falsification-review.md`：4 条 P0 全落在 counter-query 生成与选样/判定），用户指示「按审验结果来」。
- **决策**：
  1. **verdict 只有两态**：`ALL_KNOWN`（搜回来的候选全在 run 的 sources 里）与 `NEW_SOURCES`（有新候选）。**没有 `SUSPECT`**——关键词命中不是判定，`leads` 只记录命中词与字段（title/abstract），memo 固定一句「read the paper before calling a claim refuted」。
  2. **选样门槛**：`status==SUPPORTED` + `identity_key` 非空 + `claim.text` 含 `dB`/`%` + 不含表格残片（`Rows =` / 行首 `Method`）。在验收 run 上把 48 条压到 5 条，取前 3；旧写法 `order by id limit 3` 实际选中的是三条 LaTeX 表格行。
  3. **counter-query 按 7 段身份键取段**（`subject|task|dataset|metric|direction|conditions|value_bucket`），subject 不可用谓词 `== "" or == "None" or startswith("self@")`（真实库 334 条 SUPPORTED 里 144 条命中）。回退顺序：`method_profiles.name` → `claim.text` 里的方法名样 token → 论文标题前 5 词。
  4. **后置只读**：`falsify` 不改 `run.status` / `current_phase`，不记预算，不改任何 `Claim.status`；memo 验证走 `research-os report <run_id>`。
  5. **已知源剔除**复用 `resolver._version_key` 顺序（doi > arxiv > `normalize_title|year`），不用按 provider 分桶的 `dedupe_candidates`。
- **依据（真实库实测，不是估计）**：
  - 582 条 `source_versions.title` 上 `negative`/`fail to`/`does not`/`worse`/`limitation`/`revisited` **各 0 命中**；`degrad` 332 条（57%）且全是「degradation-aware」主题词，同时它还是 `claims.py` 的方向词——一词两用，故从词表删除。
  - 214 条 `source_candidates.abstract` 上 `degradation` 214/214、`limitation` 60（多为 "limitations of existing methods"）也在删除之列；真正可用的只有 `fail to`(8)/`does not`(13)/`limited`(10)。最终词表：`fail to, fails to, does not, cannot, limited by`。
- **落地结果**：
  - 数据面：`FalsificationVerdict`、`EventType.FALSIFICATION_SEARCHED`、`FalsificationAttempt`、`falsification_attempts` 表（新表由 `create_all` 建，**未**登记 `_ADDED_COLUMNS`）；`SqlFalsificationAttemptRepository`。
  - `sources/counter_query.py`（纯函数）+ `Supervisor.run_falsification` + memo `# Falsification` 段（Uncertainty 之后、Gaps 之前）+ CLI `falsify <run_id> [--max-claims] [--fixture]`。
  - 测试 **14 条**；三条变异探针各绑唯一红用例（删已知源剔除 → `test_falsification_all_known`；去 SUPPORTED 过滤 → `test_falsification_skips_non_supported`；leads 恒空 → `test_falsification_lead_distinction`），在仓库副本上 **3/3 killed**。全量 **518 → 531 passed / 2 skipped**。
  - 真实 run `run_4b2bd0da29b4`：`claims 3 / attempts 3 / searches 18 / leads 0`；query 实为 `lp-kpn negative ablation`、`lp-kpn fails on dnd`、`CBDNet negative ablation`、`CBDNet fails on dnd`、`mirnet negative ablation`、`mirnet fails on lol`。
- **如实记档的残留**：① `c_82f3037dd0c4` 的 subject 段是 `self@`，回退到句内第一个方法名样 token 时取到 **baseline `CBDNet`** 而非本文方法（句内回退分不清「我们」与「对比对象」）；② `leads 0` 是常态而非失败——本领域语料没有标题级反证词；③ 只做 title/abstract 级，不下载全文。
- **影响**：新增 `src/research_os/sources/counter_query.py`、`tests/unit/test_falsification.py`、`tests/fixtures/falsification/{all_known,leads}/candidates.json`；改 `domain/enums.py`、`domain/models.py`、`storage/tables.py`、`storage/repositories.py`、`orchestration/supervisor.py`、`reporting/memo.py`、`cli.py`。回退即删 `falsify` 子命令、memo 段、`run_falsification` 与新表（无读点）。

### HD-024 P8 评估：先做可复核的离线计分器，Baseline A/B 不伪造（2026-11-17）

- **背景**：`ResearchOS-Implementation-Plan.md` §20 要求 Baseline A/B + ResearchOS 对比，§21 要求 citation correctness/completeness、unsupported major rate、source coverage、contradiction recall、traceability、cost、L1–L4 method acquisition。本机**没有 LLM 凭据**（`RESEARCHOS_LLM_PROVIDER=none`，无 `.env`），Baseline A/B 无法生成报告。
- **决策**：
  1. **先把可确定性复核的部分做实**：5 个 AIOIR 种子任务（每任务 3 篇本地语料、3 条 critical fact、`sha256` 钉住内容）+ local-mode scorecard + 两条抽取式对照（`concat` / `rag`）。**它们不是 Baseline A/B**，scorecard 的 `variant` 字段明确区分。
  2. **Baseline A/B 只实现 prompt 与录制报告读取**，真实执行标 `NOT_MEASURED (no LLM credential)`；没有录制文件时**不生成任何基线数字**。等凭据到位后用同一套指标重算。
  3. **local 模式的 `source_coverage` 强制 `NOT_APPLICABLE`**：语料是任务喂进去的，报 100% 等于测任务文件，不是测检索能力。`live` 才 `MEASURED`。
  4. **`citation_locatability` 只报“可定位”**（chunk + 精确字符偏移 + verified source），note 固定写明它不证明“证据支持主张”；后者单列 `citation_support: NOT_MEASURED`。改名是审验 P0-04 的要求：§21 的 citation correctness 是语义判定，不能拿偏移检查冒充。
  5. **`contradiction_recall` 五个任务为空 → `NOT_MEASURED`**：P5 已在真实语料实测 0 条真矛盾；不构造“已知矛盾”来刷分母，但缺的是冻结标注集，不是结构上不该有分母（审验 P0-05）。
  6. **`method_acquisition` L1–L4 `NOT_MEASURED`**：5 任务 6 篇论文没有 present/absent/ambiguous 标注；40 篇 holdout 审计是另一个分母，不搬用。
  7. **benchmark 包放 `src/research_os/benchmark/`**（ADR-039）：ADR-032 只约束一次性脚本；benchmark 有 CLI、任务文件、测试与可重复 scorecard，是持续能力。ADR-039 按审验 P0-01 补了消费方清单、非公开 API 承诺、第二消费者门槛、不走 `scripts/` 的理由。
  8. **审验 P0-03 的 major 修法拒绝采纳**：给 major 加 `status == SUPPORTED` 会让“未支持 major”分子结构性恒 0，指标彻底失效；P7 的四元合取是反证选样门槛，不是本指标分母。保留 status-agnostic 数值门槛，判别力靠合成 `1/2` 红用例。
- **实测结果**（`reports/bench-p8/scorecard.json`，`docs/evaluation/2026-11-17-p8-benchmark.md`，语料钉一手 PDF/HTML 后重跑）：
  - ResearchOS：**15/15 facts**、**0/110 unsupported major**、**1007/1007** 引文可定位、1,004 claims、900,355 memo 字符、8.22 s（5 任务合计；round3 复跑 `reports/bench-p8-round3/final2-a`，两次 run `memo_chars` 逐任务一致）。
  - `control_concat`：15/15 facts、0/5,632、5,632/5,632、5,632 claims、813,057 字符。
  - `control_rag`（top-12）：**1/15 facts**、60 claims、12,270 字符。
  - **Baseline A/B 完整 prompt 两轮**（2026-11-17 晚，DeepSeek `deepseek-v4-pro`）：20/20 `MEASURED`；A run1 `3/30` unsupported、`27/30` loc、`4/15` completeness，run2 `1/30`、`29/30`、`3/15`；B run1 `1/27`、`26/27`、`0/15`，run2 `1/28`、`27/28`、`1/15`。合并 A `4/60`、`56/60`、`7/30`；B `2/55`、`53/55`、`1/30`。**A 的 completeness 高于 B**，不能据此说 B 更强；两轮仍有非确定性。Baseline scorecard 的 `citation_support` 仍全 `NOT_MEASURED`，三向对比未成立；ResearchOS 侧已另做全量实测（见下条），不能回填 Baseline 格。详见 `docs/evaluation/2026-11-17-p8-baseline-ab.md` §8。
  - **2026-11-18 收口补记**：ResearchOS 的 `citation_support` 已用 `deepseek-flash` 实测 921 条（strict 92.18%、lenient 94.25%、κ 0.7119、50 对错误证据 50/50；`claim==evidence` 908/921，仍是构造性上限）；round4 真实主流程 5/5 `COMPLETED`，15 次 LLM 调用，33,525 input / 104,925 output / 138,450 total tokens，5 条 `CONCLUSION_BASIS`（各 2/2，近退化）；P8 种子 `method_acquisition` 18/18（`PROVISIONAL`，L3 `CONFIG_GATED`）；round4 scorecard 的 citation/method 格仍 `NOT_MEASURED`，`contradiction_recall` 仍 `NOT_ESTIMABLE`；`cost_usd=0.0` 不是实价，P8 仍 **PARTIAL**。
  - **2026-11-18 P0/P1 执行补记**：P0 审计确认 round4 memo 是 claim 账本（1,004 claims / 915,012 字符，921 条 SUPPORTED 全部为 evidence 原句）；P1 用 50 条互盲独立标注校准 judge A，**agreement 68.0%、κ=0.3025（<0.60）**，P1 门禁不通过。P1b 对 16 条分歧做第三裁决（MainAgent，非独立真人）：**judge A 10/16=62.5%，子 agent 2/16=12.5%**，16/16 为片段/表格/证据错配，**低 κ 根因在 claim 构造**，不是 judge 全面判错。`citation_support` 降级为 **SCREENING ONLY**，不再补 round4 判官；见 `docs/evaluation/2026-11-18-p8-p0-p1-execution.md`、`2026-11-18-p8-citation-calibration.md`。
- **如实记档的残留**：
  - **主指标不判别**：claim 全是证据句的逐字复制（`claim_builder` 只在可测量/推测标记命中时建 claim），`unsupported` 恒 0；继续拿它当质量提升证据是自欺。验收 run 的 0/110 也是恒等式。
  - **memo 比 dump 更大**：ResearchOS 900,355 > concat 813,057（约 10.7%）；结构化没换来更短报告，换来的是 claim identity/relation/status 与逐条可追溯。
  - **RAG 的 1/15 是检索饿死**：按问题词元取 top-12 句，命中的多是引言；真正的 Baseline B 仍需 LLM + chunk 检索，不能把这组数当 Baseline B。
  - 第一版有 4 条 fact 误把“单编码器/门控”这类 L1–L4 方法组成当 claim 事实；已改成可测量断言（0.19 dB、24.75 dB、achievement 句），属 benchmark 设计修正。
- **影响**：新增 `src/research_os/benchmark/{tasks,metrics,runner,controls,baselines}.py`、`benchmarks/tasks/aioir_001..005.json`、`tests/{unit,integration}/test_benchmark_*.py`；改 `cli.py`（`bench` 子命令）、`architect.md`（阶段表 + ADR-039）；无新表/列/迁移。测试 **532 → 611 passed / 2 skipped / 613 collected**（reOS 3.12.15 / pytest 9.1.1；round3 修复后）。三条变异探针在仓库副本上实跑 **3/3 killed**（删 verified 检查 / local coverage 恒 100% / 缺 fact 仍算覆盖）；探针 2 有第二证人。回退即删 benchmark 包、`benchmarks/`、`bench` 子命令，零 schema 变更。

### HD-025 P2 报告层：ClaimLedger 与 ResearchReport 分离，cost 未配价目不再写 0（2026-11-18）

- **背景**：P0 审计确认 round4 1,004 条 claims 的“memo”实际是机器账本，921 条 SUPPORTED 全部与 evidence 原句相同；继续拿 ledger 条数当报告质量，会把“引文拼贴”误读成“研究报告”。
- **决策**：
  1. **账本与报告分 artifact、分分母**：`ClaimLedger` 保留全量 claims 作诊断；`ResearchReport` 只选 5–20 条（当前 12 条）SUPPORTED、report-eligible claim，`table_fragment` / `figure_caption` / `truncated` 不进入报告分母。
  2. **`render_memo` 不动**：round3/round4 的 memo 字节与旧行为保持兼容；新报告由 `render_research_report` 独立渲染。
  3. **`report_citation_support` 单列且必须重新校准**：不从 ledger 的 `citation_support` 继承；在 report-level judge + 真人校准完成前固定 `NOT_MEASURED`。
  4. **`cost_usd` 三态**：`ResearchBudget.cost_price_configured` 未配置时返回 `None / NOT_APPLICABLE`，不再用 `0.0` 冒充零成本；真实成本大于 0 时自动置 `MEASURED`。
- **实测**（round4 5/5，0 API）：ledger 217/182/243/180/182 → report 各 12 条；critical fact coverage 0.667/0.667/1.0/1.0/0.667；`report_verbatim_rate` 5/5=1.0；`report_citation_locatability` 5/5=1.0；`report_citation_support` 5/5 `NOT_MEASURED`；`cost_usd` 5/5 `NOT_APPLICABLE`。
- **代价/残留**：report 仍是抽取式“引文拼贴”，不是生成式综合；`report_verbatim_rate=1.0` 是当前基线，不是质量结论；`claim_kind` 仍是启发式。
- **影响**：新增 `src/research_os/reporting/artifacts.py`、`scripts/render_p8_reports.py`、`tests/unit/test_report_ledger_metrics.py`（13 passed）；改 `benchmark/metrics.py`、`benchmark/baselines.py`、`domain/models.py`、`orchestration/supervisor.py`；产物 `reports/p8-closeout-p2/`；实现记录 `docs/evaluation/2026-11-18-p8-p2-implementation.md`。未 commit，P8 仍 PARTIAL。

### HD-026 P3 Report Synthesis：先离线基线，再用真实 `deepseek-flash` 验证（2026-11-18）

- **背景**：P2 的 `report_verbatim_rate=1.0` 说明报告仍是 evidence 原句拼贴；直接做 report-level citation judge 只会测“引文等于原句”，因此需要先让报告句不再是逐字复制。
- **决策**：
  1. **新增 `ReportClaim` 与 `render_report_claims`**：渲染器不再假设报告句一定绑定一个 ledger claim；合成句必须带 `evidence_ids` / `claim_ids` / `mode`。
  2. **LLM 合成采用严格 schema + 后校验**：拒绝未知 evidence/claim id、未知数字、逐字复制、过短/过长/重复句；校验器只放行可追溯句。
  3. **无 key 时只跑确定性离线基线**：`synthesize_offline` 做归因 + 少量安全改写；`--mode llm` 无 key 直接失败，不静默回退。真实 key 通过一行临时文件传入，脚本只读不打印。
- **实测**（round4 5/5，真实 `deepseek-flash`）：5 次调用、prompt 6,763 / completion 14,138 / total 20,901 tokens、`rejected=0`；claim 数 5/7/7/8/8；`report_verbatim_rate=0.0`；`report_citation_support` 5/5 `NOT_MEASURED`；`cost_usd=None`。离线基线独立保存在 `reports/p8-closeout-p3-offline/`。
- **边界**：`report_verbatim_rate=0` 只证明不是原句，不证明质量；`report_critical_fact_coverage` 仍是 P2 的 exact-phrase 口径，对改写句会低估（aioir_005 语义已覆盖 cf1 却显示 0.333）；真实支持判定仍要 report-level judge + 真人校准。
- **影响**：新增 `src/research_os/reporting/synthesis.py`、`scripts/render_p3_synthesis.py`、`tests/unit/test_report_synthesis.py`（5 passed）；改 `reporting/artifacts.py`（`ReportClaim` / `render_report_claims`）、`llm/openai_compat.py`（尊重 `response_model`）；产物 `reports/p8-closeout-p3/`、`reports/p8-closeout-p3-offline/`；文档 `docs/evaluation/2026-11-18-p8-p3-report-synthesis.md`。未 commit。

### HD-027 P3b Report-level judge：双判 + 错误证据对照 + 子 agent 校准（2026-11-18）

- **背景**：P3 已让 35 条报告句不再是 evidence 原句，但 `report_citation_support` 仍是 `NOT_MEASURED`；不能拿 P1 的 921 条 claim-level 结果继承，也不能拿 `0 rejected` 冒充支持率。
- **决策**：
  1. **从 rendered markdown 建独立 packet**：不复用 ledger claim 行；每条 report claim 只带报告实际印出的 evidence citation，避免把未展示的证据算进判定。
  2. **A/B 全双判**：35 条全部进入 `double`，A/B 两份 packet 字节相同；另建 35 对同任务、不同来源的错误证据对照，要求判官拒绝。
  3. **不按多数票掩盖争议**：A 全 supported、B 1 partial、子 agent 1 partial 时，保留逐条争议并用证据裁决；不用 majority 把两条 partial 洗成 supported。
- **实测**：
  - A 35 supported；B 34 supported + 1 partial；raw agreement **0.9714**（34/35）；Cohen κ **0.0**（A 只用 supported，prevalence-degenerate）；PABAK **0.9429**。
  - 错误证据对照：A **35/35** unsupported，B **35/35** unsupported——不是“见句就给 supported”。
  - 独立子 agent 盲标：34 supported / 1 partial（`aioir_004:03`，源脚注说 DeepUPE5 结果错误）。
  - 两条证据裁决：`aioir_005:01` partial（报告丢 “reducing diffusion steps” 限定）；`aioir_004:03` partial（同段脚注说 [100] 的量化结果错误）。裁决后 **33 supported / 2 partial**，strict **0.9429**、lenient **1.0**。
  - 8 次 judge/contrast 调用：43,402 prompt / 13,819 completion / 57,221 tokens。
- **边界**：这是模型 judge + 独立模型标注，不是真人校准；κ=0 属退化分布，`report_citation_support` 仍是 **SCREENING_ONLY**，不能当主指标。κ≥0.60 仍需 ≥30 条真人标签。
- **影响**：新增 `scripts/judge_report_support.py`、`scripts/score_report_support.py`、`scripts/calibrate_report_support.py`、`tests/unit/test_report_support_packet.py`（6 passed）；`run_citation_judge_api.py` 增加 `--api-key-file`；产物 `docs/evaluation/report-support-full/`；文档 `docs/evaluation/2026-11-18-p8-p3-report-synthesis.md`。未 commit。

### HD-028 P3c：覆盖口径与判定有效性分开治理（2026-11-19）

- **背景**：P3b 的 `report_critical_fact_coverage` 仍是 `must_match` 精确子串，`aioir_005:01` 语义已覆盖（“a PSNR drop to 24.75 dB”）却记 0.333；report-level κ=0（A 全 supported）且无真人校准。若直接把 0.333 改成 0.667，等于用改数字伪装质量提升。
- **决策**：
  1. **exact 与 loose 并列，不覆盖旧值**：`report_critical_fact_coverage` / `report_completeness` 保持 exact；新增 `report_critical_fact_coverage_loose`，规则是“所有数字 token 命中 + 至少一个锚词 + 来源匹配”。note 固定写明“paraphrase-robust coverage proxy; not a semantic support judgment”。
  2. **规格进任务 JSON，不进代码硬编码**：15/15 fact 加 `loose_match`，数字必须是纯数字 token（拒绝 `%`/`dB`/单位），加载时用本地语料校验锚词；换任务可审计、可回归。
  3. **独立标注者不等于真人**：用户选择由独立子 agent 盲标，因此结果只记 `model-annotated`，`human_calibration=false`，gate 恒 `SCREENING_ONLY`；不因“多一个模型标注者”升级 `report_citation_support`。
  4. **两条争议由用户裁决，但不冒充 30–50 条校准**：`aioir_005:01`（丢 “reducing diffusion steps” 限定）与 `aioir_004:03`（来源脚注称 DeepUPE5 量化结果有误）均 `partial`；strict **33/35=0.9429**、lenient **1.0**，记 `user-adjudicated (2 claims)`。
  5. **hard-negative 只做候选**：同 run、非被引 evidence、共享 ≥2 内容词；每条 `expected="insufficient"`、`needs_adjudication=true`，不得直接算 precision/recall。
- **实测**：全量 **705 passed / 2 skipped / 707 collected**（+17 条 P3c 用例）；coverage exact **10/15=0.6667**、loose **12/15=0.8000**（差异仅 `aioir_003:cf2`、`aioir_005:cf1`）；独立标注 34 supported/1 partial，vs A κ `null`、B 1.0、既有子 agent **−0.0294**，consensus <0.60 → `SCREENING_ONLY`；hard-negative 候选 34/35（`aioir_004:02` 无候选，未充数）；P3/P3b 原件与 packet 重建字节全部不变；0 API、0 key 泄漏。
- **实质发现**：两个模型标注者把两条争议**反向**判（既有子 agent：`aioir_004:03` partial、`aioir_005:01` supported；本次独立标注相反），raw agreement 0.9429 但 κ 为负。**该指标在当前 prevalence 下靠再加模型标注者无法收敛，真人校准仍是唯一门禁路径**。
- **边界**：loose 是覆盖代理，不是语义支持；`report_citation_support` 仍 `SCREENING_ONLY`；`report_unsupported_rate` / USD / contradiction recall 仍未测；P8 仍 **PARTIAL**，不宣布 DONE。
- **影响**：改 `src/research_os/benchmark/{tasks,metrics}.py`、`src/research_os/reporting/synthesis.py`、`benchmarks/tasks/aioir_001..005.json`；新增 `scripts/{recompute_report_coverage,build_report_calibration_pack,score_annotator_labels,build_report_hard_negatives}.py`；新增 `tests/unit/{test_report_coverage_recompute,test_annotator_labels,test_report_hard_negatives}.py` 并改两个既有测试；产物 `docs/evaluation/report-support-full/p3c/`、`reports/p8-closeout-p3c/coverage.{json,md}`、`docs/evaluation/report-support-full/user_adjudication.{json,md}`；验收 `docs/evaluation/2026-11-19-p8-p3c-acceptance.md`；计划 `docs/superpowers/plans/2026-11-19-p3c-metric-validity.md`。验收通过后按用户授权 commit。

### HD-029 P3c 复核：4 条 claim、loose 副指标与 κ 门禁（2026-11-19 第二轮）

- **背景**：首轮 P3c 交付后，用户逐条复核 claim 证据、hard-negative 缺口、κ 门禁与标注表可读性，要求先落地裁决再谈后续。
- **决策**：
  1. **4 条 claim 裁决**：`aioir_004:08` supported（σ/数值串是 PDF 抽取重复伪影；展示层清洗为 `σ=15, 25, 50`，原始串只留 JSON 审计）；`aioir_003:02` supported（论文表格与所引基线指标对照可直接确认；属作者自报比较、非独立复现）；`aioir_005:01`、`aioir_004:03` 维持 partial。scope n=4，总量仍 **33 supported / 2 partial**，strict **33/35=0.9429**、lenient **1.0**。
  2. **loose 口径**：合理，作为**副指标/诊断**；exact 仍是主指标；loose 不替代 exact、不称“语义支持”、不用于升级 `report_citation_support`。
  3. **hard-negative 缺口**：`aioir_004:02` 的 `no_candidate` 不应存在；根因是 `MIN_TERM_LEN=4` 排除 3 字母全大写缩写（DND/SIDD/VDN）。修复后 n=**35**、`no_candidate=0`，`004:02` 命中 VDN 句 `e_1f17bc10356e`；仍是候选、非真值。
  4. **κ 门禁**：按“A + A/B 各至少一个定义 κ”落地；单侧常数但 chance<1 时按公式计算（judge A=**0.0**，不是 null）；human gate 要求 A/B 均非 null 且 `min(κA,κB)>=0.60`，subagent 只作诊断；当前 consensus=0.0 → `SCREENING_ONLY`。
  5. **标注与抽样**：标注表整理为 `p3c/annotation_sheet_clean.csv`（35 行、单行、无 excerpt/乱码）；hard-negative 抽样复核交独立子 agent（`model-annotated`，5 plausible / 1 not / 0 unclear）。
- **实测**：全量 **718 passed / 2 skipped / 720 collected**；coverage exact **10/15=0.6667**、loose **12/15=0.8000**；κ A=0.0 / B=1.0 / subagent −0.0294；hard-negative 35/35；clean CSV 35 行。
- **边界**：P8 仍 **PARTIAL**，`report_citation_support` 仍 `SCREENING_ONLY`；A=0.0 会挡住 human gate，需先修 judge A 的 prompt；30–50 条真人标签仍未做；hard-negative 不是真值。
- **影响**：新增 `src/research_os/reporting/display_clean.py`、`scripts/build_annotation_views.py`、`p3c/annotation_{pack_clean.json,sheet_clean.csv,review.md}`、`p3c/hard_negative_sample_review.json`、`docs/evaluation/2026-11-19-p8-p3c-review-decisions.md`；改 `score_annotator_labels.py`、`build_report_hard_negatives.py`、`recompute_report_coverage.py` 及对应测试；未改冻结 packet / P3 原件。

### HD-030 P3c v3.5：v6 单口径、用户验收 effective 与人工盲标方案（2026-11-22）

- **背景**：v3.4 的 15 条 unsupported 经审计均属 A 类构造缺陷；v3.5 以“禁止在关键句内变异”重建 180 条 fresh packet（V100 + N80），用 v6 单口径校准 report-level citation-support 判官。
- **决策**：
  1. **路线 1（v6 单口径）**：A_v6 为主判，A_v2 只作配对诊断，不参与 gate；不改冻结 prompt、阈值、packet 或标签。
  2. **用户审验 AI 标注**：用户确认 80 条 AI 标注正确，随后明确确认 `effective=true`；gold 仅改 metadata，items sha 不变，状态 `HUMAN_REVIEWED_AI_GOLD_V6_BOUNDARY`，标签仍 **44 supported / 23 partial / 13 unsupported**。
  3. **两条 StarCoder 回指歧义**：`v35:n:starcoder:01`、`v35:n:starcoder:03` 的指标主体是 StarEncoder，claim 写 StarCoder；用户已审验按 supported 计入，addendum 保留技术记录，不触发 v3.6、不回写标签。
  4. **人工盲标方案**：新增 `HUMAN_BLIND_REVIEW_PLAN_V35.md` 与 88 行去标识盲表，状态 `PLANNED / NOT_EXECUTED`；通过后也只能声明 `HUMAN_BLIND_N80_V100_DETERMINISTIC`，不把本批说成 180 条全人工 blind gold。
  5. **边界不升级**：`report_citation_support` 仍 `SCREENING_ONLY`，P8 仍 `PARTIAL`；`HUMAN_REVIEWED_AI_GOLD` 不可与 v3.3 人工 gold 等价。
- **实测**：A_v6 **75/80、κ 0.8952、BA 0.9191、specificity 36/36、unsupported 11/13**；A_v2 62/80（仅诊断）；gate `PASS` accepted；成本 P3+P4 最终轮 260,040 tokens；全量 pytest **887 passed / 2 skipped / 889 collected / 1 warning**（修复 20 个 task 注册后“5 个 core task”测试过滤与 coverage 脚本按 packet 取 task）。
- **边界**：v3.5 PASS 只证明 A_v6 与 v6 规则一致，不证明 v6 边界有效；`GATE_POLICY_V35` 仍是 provisional 预注册原文，本次 effective 是 post-registration acceptance；`cost_usd` 已由 HD-031 于同日收口为 list-price 估算，`contradiction_recall`、citation-level 真人校准仍未收口。
- **影响**：`docs/evaluation/p3c_heldout_v35/`（packet/gold/report/USER_REVIEW/addendum/blind plan）；验收 `docs/evaluation/2026-11-22-p8-p3c-v35-acceptance.md`；同步 `README.md`、`architect.md`、`docs/evaluation/2026-11-17-p8-closeout-status.md`、`docs/evaluation/p3c_heldout/P3C_HANDOFF.md`；提交 `6eab5eb`（effective）、`719a55c`（盲标方案），本次验收收口另行提交。

### HD-031 P8 `cost_usd` 实价口径：官方 list price 估算，不回写原始 evidence（2026-11-22）

- **背景**：round4 `evidence.json` 的 `cost_usd=0.0` / `cost_usd_status=MEASURED` 是未配 `price_per_million` 的历史占位；P2 已把重算值改为 `None / NOT_APPLICABLE`，但 P8 仍没有可复现的美元成本。
- **决策**：
  1. **价格是配置，不是常量**：新增 `config/pricing/deepseek_2026-09-10.json`，保存官方 DeepSeek USD list price（`deepseek-flash` 峰时/闲时、cache-hit/cache-miss），来源与生效日期可追溯。
  2. **显式假设，不自动推断**：重算脚本要求显式 `--model` / `--tier` / `--cache`；本批 round4 记录时间 2026-11-18 20:46（北京时间，周三）落在闲时，cache-hit 比例未知，采用保守 `cache_miss`；不用当前时钟推断历史时段。
  3. **独立产物，不改原始证据**：`reports/p8-closeout-cost/cost.{json,md}` 逐 task 映射 run id、token、单价与成本；原始 `evidence.json`、`scorecard.json`、`bench.db` 均不修改。
  4. **口径标记**：成本状态为 `MEASURED_ESTIMATE`，明确写 “list-price estimate, not invoice”；不冒充厂商账单或真实结算金额。
- **实测**：round4 5 个 run、33,525 input / 104,925 output / 138,450 tokens，**$0.067984**；区间 **$0.063056–$0.135968**（off-peak/cache-hit 至 peak/cache-miss）。定向 `test_pricing.py` 13 passed；全量 pytest **921 passed / 2 skipped / 923 collected / 1 warning**。
- **边界**：cache-hit 比例未知、法定节假日边界未处理、账户折扣与真实路由未纳入；P8 仍 **PARTIAL**，成本项收口不等于 citation/method/contradiction 收口。
- **影响**：新增 `config/pricing/`、`src/research_os/pricing.py`、`scripts/recompute_cost_usd.py`、`tests/unit/test_pricing.py`；同步 `README.md`、`architect.md`、`docs/evaluation/2026-11-17-p8-closeout-status.md`、`docs/evaluation/p3c_heldout/P3C_HANDOFF.md`、`docs/evaluation/2026-11-22-p8-cost-usd.md`。

### HD-032 P1 全文引用支持审验：v1 175 分保留，C02/C08 修复与 v2.1 规则只作候选（2026-11-24）

- **背景**：P1 先以 900 字窗口做 5 任务筛查（175 条 claim：ResearchOS 60 / Baseline A 60 / Baseline B 55），23 条异议主要来自上下文截断。用户要求改成每组完整论文全文重判，并对 A_v6 的 16 条改判逐条人工回填；随后要求继续修 C02/C08，并授权在审验完成后 commit。
- **决策**：
  1. **全文口径优先，v1 官方 175 分不替换**：15 组各送完整解析论文，A_v6/A_v2 各 15 calls。全文 A_v6 strict **167/175（95.4%）**、A_v2 **164/175（93.7%）**；原 23 条窗口异议在全文下 **23/23 一致**，旧盲表标 `SUPERSEDED_BY_FULLTEXT`。`report_citation_support` 仍 `NOT_MEASURED`，不写“ResearchOS 引用更正确”。
  2. **16 条改判全检按人工回填记账**：16/16 回填，与 A_v6 **14/16 一致**；不一致两条为 C02（A_v6 `unclear` / 用户 `supported`，根因 `Fig.` 后误断句）与 C08（A_v6 `partial` / 用户 `unsupported`，根因 LERF 脚注 5 明确称 DeepUPE 23.04 为 incorrect）。strict supported 13/16（81.3%）、lenient 14/16；这是改判全检，不是随机抽样，不外推 175 条总体。
  3. **C02 只修共性断句缺陷**：`sentence_spans` 保护 `Fig.` / `Table` / `Eq.` / `Sec.` / `e.g.` / `i.e.` / `et al.` 等缩写后的句点，`et al.` 后接大写新句仍断；数字残句分类规则不改，避免误伤 “1, an image…” 正常句。影响面 15 组 175 claims：988 处缩写边界、175 条缩写数字残句全部合并，但 claim evidence 只有 C02 受影响；C02-only 敏感性 **168/175（96.0%）**（ROS 58/60），仅作候选。
  4. **C08 一拆二，修复项不进 175 分母**：C08A（MIRNet 23.73 dB）两边 supported；C08B（优于 DeepUPE 23.04 dB）原始修复跑两边 partial，v2.1 refined 两边 unsupported，严格人工口径 unsupported。修复项不进 v1 175 分母，不改官方分数。
  5. **v2 176 条是独立修正 packet，不冒充修复效应**：C02 换完整句、C08 一拆二，其余 173 条原样复制。实际 A_v6/A_v2 均 **169/176（96.0%）**，A/B 一致 172/176（97.7%）、κ 0.703；但 174 条共有 claim 中 7 条漂移、5 条在未改 group。3 个漂移 group / 48 条 repeat 后，A_v6 变化 2 条、A_v2 0 条；repeat 校正 A_v6 **167/176（94.9%）**、A_v2 169/176（96.0%）。因此 v2 的 A_v6 96.0% 不稳定，v2 不替换 v1。
  6. **v2.1 只做任务级规则补丁，不改冻结基础 prompt**：单一核心断言依赖原文明示 `incorrect` 的数值时判 `unsupported`；复合句/多值表格只有部分被否定时仍 `partial`。只重跑 LERF 1 组 / 29 条，其余 147 条沿用 v2；初版过严规则误伤 4 条复合句，已弃用，最终只用 `refined/`。refined A_v6 **169/176（96.0%）**、A_v2 **168/176（95.5%）**、lenient 98.9% / 99.4%、A/B 一致 173/176（98.3%）、κ 0.793。
  7. **审验完成后才提交**：先做 JSON/标签/HTML 链接校验、全量 pytest 与 `git diff --cached --check`，再提交 `6e6153c`；`reports/` 被 `.gitignore` 忽略，不作为入库产物。
- **实测**：全量 pytest **951 passed / 2 skipped / 953 collected**，exit 0。v1 官方：A_v6 167/175（95.4%），ROS 57/60、BA 56/60、BB 54/55；A_v2 164/175（93.7%），ROS 53/60、BA 56/60、BB 55/55。v2：176 条，A_v6/A_v2 169/176；fix-only A_v6 169/176、A_v2 165/176（93.75%）。v2.1 refined：A_v6 169/176、A_v2 168/176。修复项：C02-FIX 与 C08A 两边 supported，C08B 严格 unsupported。
- **边界**：v1/v2/v2.1 的分母不同（175 / 176 / 176），不可混算；v2 的 A_v2 +4 条来自重跑/模型状态偏移，不是修复效应；v2.1 是任务级规则候选，不是正式判官替换；C08B 在原始 `fix_review` 的 `labels_a_v6/v2` 仍是 partial，只有 v2.1 `refined` 是 unsupported；`report_citation_support` 仍 `NOT_MEASURED`，5 任务面板该格不变。全部结论仍是筛查/候选，不是独立人工盲标。
- **状态**：ACTIVE
- **影响**：新增/修改 `src/research_os/research/evidence_extractor.py`、`tests/unit/test_evidence_offsets.py`、`scripts/{build,judge,score,repeat}_p1_support_fulltext_v2*.py`、`docs/evaluation/2026-11-23-p1-fulltext-support.md` 等；提交 `6e6153c` 含 31 files / 6,661 insertions / 1 deletion；`reports/full-paper-test-llm/p1-support-fulltext{,-v2,-v2-1}/`、`spotcheck-changes/` 为本地 git 忽略产物。同步 `README.md`、`architect.md` 当前状态与测试计数。


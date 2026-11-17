# P7 Falsification 计划审验报告

- **审验对象**：`docs/superpowers/plans/2026-11-17-p7-falsification.md`（143 行，提交 `997b79c`）
- **基线**：`master` @ `997b79c`；计划声明的基线 `02f3592` 即其父提交，工作区干净（`.pytest_tmp*` 已被 `.gitignore` 覆盖）
- **审验方式**：两个切片独立核对（① 计划引用的代码事实；② 测试与验收的可判别性），主审另做设计面判断与真实库普查。全程只读：未改 `src/`、未改计划、未 commit、未跑 `--live`、未访问 arxiv.org。真实库以 `mode=ro` 连接 `D:/ResearchOS/research_os.db`。
- **基线自测**：`pytest -o addopts="" -q -rs` → **518 passed / 2 skipped / 520 collected，22.66 s**，与计划第 7、124 行一致；被 skip 的 2 条是 `tests/integration/test_live_providers.py:29`、`:35`（`RESEARCHOS_NETWORK_TESTS=1` 网络门控）。

---

## 1. 结论

**打回 —— 改完再开工。P0 阻断项 4 条，全部落在 §2.2（counter-query 生成）与 §2.3（选样 + 判定），即 P7 的「核心机制」；P7 的「骨架」是好的。**

这份计划的边界判断全部成立，且是它最值得保留的部分：不下载全文（§19 只要求 *search*，`ResearchOS-Implementation-Plan.md:955-982`）、不改 `Claim.status`（§19 的 inspect 与实际能力之间的差距被如实承认）、不做 LLM 判定。数据面、CLI、memo、测试四处骨架也都能照现有范式落地。

但**不能照现状开工**，因为「从 `identity_key` 的段生成 counter-query」这个 P7 的唯一实质机制，在真实库上产出的是 `"self@sv_c37f54b95bc2 negative ablation"` 这类字符串；而选样规则会把三条 LaTeX 表格残片当成「重要主张」送去反证。这不是措辞问题：实施者按计划写出的代码能通过计划自带的全部验收项，却搜不出任何有意义的东西。

不是「重新设计」整个 P7——§1 的模型/表/事件/CLI/memo 都可用，需要重写的是 §2.2 的取词与 §2.3 的选样、判定两处。

---

## 2. 先说站得住的部分

| 主张 | 核对结果 | 证据 |
|---|---|---|
| 加 `EventType` 值只改 `enums.py` | 成立 | `domain/enums.py:114-137`；`events.event_type` 为 `VARCHAR(32) NOT NULL`，**无 CHECK、无 DB 枚举**；repo 写入恒取枚举值（`storage/repositories.py:817`）、回读 `EventType(...)`（`:830`）；消费点全是具名比较，无穷尽 switch |
| 新表不需要迁移工具 | 成立（但计划写法错，见 P1-04） | `database.py:48-50` `Base.metadata.create_all`；新表只需在 `storage/tables.py` 加一个 `Row` 子类 |
| `falsify` 子命令与既有 CLI 模式一致 | 成立 | `cli.py:237-243`（`sub.add_parser` + `add_argument("--fixture")` + `set_defaults(func=...)`）、`:82-96`（`_cmd_discover` 用 `build_providers(["fixture"], fixture_dir=...)` 注入 Supervisor）、`:267-268` dispatch；全文件无 `--db` 参数、无 `_load_db` helper |
| 新增 `# Falsification` 段不破坏 §18 九段 | 成立 | `memo.py:571-662` 实际已有 11 段，比 §18（`ResearchOS-Implementation-Plan.md:932-945`）多出 Claims Kept Separate / Quantitative Evidence / Methods 三段，有先例；唯一编号是 `## Finding i`（`memo.py:607`），不受影响 |
| 每条 claim 一个提交点沿用 HD-022-B | 成立 | `human_decision.md:225`：HD-022-B 落地为「4 个提交点（CLI discovery 后 1 个 + `run_deep_read` 循环内 3 个）」，并有 2 条用例与变异探针 |
| `SearchProvider` 签名 | 成立 | `sources/providers.py:45-48` `search(self, query: str, limit: int) -> list[SourceCandidate]` |
| 候选有摘要字段 | 成立，但**只有 arXiv 路径可靠** | `domain/models.py:115` `abstract: str \| None = None`；arXiv 填（`providers.py:97`）、Crossref 有时填（`:253`/`:264`）、**OpenAlex 完全不填**（`:311-314` 的 `_SELECT` 不含 `abstract`） |
| 真实库有足够样本做验收 4 | 成立 | 334 条 SUPPORTED 且 `identity_key` 非空，分布在 10 个 run（见 §5） |
| 基线 518/2/520 | 成立 | 实跑，见页首 |

---

## 3. 问题清单

### 3.1 P0（阻断，必须改）

**P0-01 `identity_key` 的段序与索引被写反，照写必取错段**
- 位置：计划 §2.2 第 71 行（`<method>|<dataset>|<metric>|<value>|<direction>|…`）、第 75 行（`"<method> fails on <dataset>"`）。
- 证据：`research/claims.py:107-126`。真实为 **7 段**，0-based：`0=subject, 1=task, 2=dataset, 3=metric, 4=direction, 5=conditions, 6=value_bucket`；`dataset`/`metric` 是逗号 join 的集合（`:114-115`），`value_bucket` 在**最后**一段。仓库自己的解析先例按 `parts[0]/parts[2]/parts[3]` 取（`memo.py:350`；`research/contradiction.py:58-64` 的 `_parts`/`_subject` 还带一道 `len(parts) >= 7` 的守卫，可直接复用）。
- 后果：按计划写的顺序，`"<dataset>"` 会取到第 2 段——那是 **task**（真实值如 `image restoration`），于是生成 `"... fails on image restoration"`。真实 `identity_key` 样例：`epll|image restoration|dnd,sidd|psnr,ssim||backbone=convolutional;baseline=cbdnet;…|psnr=33.51;ssim=39.88`。
- 修法：§2.2 改为「按 `ClaimIdentity.key()` 的 7 段索引取 `0/2/3`」，并指明 `seg2` 是逗号连接的 dataset 集合、需先 `split(",")`。

**P0-02 第 1 段不是方法名，而是「主语槽位」——43% 的样本产出无意义 query**
- 位置：计划 §2.2 第 71-73 行（「取第一段 method」「非 `unknown`/空」可用）。
- 证据：`claims.py:139`（`_subject`）与 `:237-243`（自指改写为 `f"self@{source_version_id}"`）。真实库普查（334 条 SUPPORTED 且非空）：**`self@sv_…` 129 条、空串 13 条、字面 `"None"` 2 条**，合计 **144/334 = 43% 不可用**；其余 190 条中还有大量非方法名的抽取垃圾（`seconds`/`cnns`/`uciqe`/`denoising`/`super-resolution`/`ycbcr`/`additional`/`enhancement`/`concat`/`multi-scale`/`making`）。
  - 按 run：`run_4b2bd0da29b4` 的 48 条里 20 条是 `self@sv_c37f54b95bc2`、1 条空 → 21 条会生成 `"self@sv_c37f54b95bc2 negative ablation"` 与 `"self@sv_c37f54b95bc2 fails on dnd,sidd"`。
  - 计划只把 `unknown`/空判为不可用，而代码缺省写的是**空串**（`claims.py:118-119`），字面 `"None"` 只存在于旧代码写下的历史行（`claims.py:110-112` 的 docstring 明说 `str(None)` 会被消灭），因此「`unknown`」这个值在库里**一次都没出现过**——判定条件里有 1/3 是凭空假设。
- 修法：不可用谓词改为 `seg0 == "" or seg0 == "None" or seg0.startswith("self@")`，复用仓库既有判定（`research/contradiction.py:98`、`research/methods.py:408` 已有 `startswith("self@")`）；`self@` 情况按三级回退：`method_profiles.name` → `source_versions.title` 的论文名 → `claim.text` 关键词。**注意第一级在验收 run 上是空的**：`run_4b2bd0da29b4` 只有 1 个 `method_profile`（`sv_c37f54b95bc2`）且 `name` 为 `NULL`，所以必须写死这条回退链，不能假设 profile 有名字。

**P0-03 「重要主张」的选样规则会把表格残片送去做反证**
- 位置：计划 §2.3 第 81 行（`status == SUPPORTED` 且 `identity_key` 非空，按 `id` 排序取前 `max_claims`）。
- 证据：在验收点名的 `run_4b2bd0da29b4` 上按该规则实取前 3 条，得到的是：
  - `c_00a5b78822eb`（`factual`，subject=`epll`）：`Method EPLL TNRD MLP BM3D FoE WNNM KSVD MCWNNM FFDNet+ TWSC CBDNet RIDNet VDN MIRNet [128] [20] …`
  - `c_04de28de7c53`（`factual`，subject=`hdrnet`）：`Method HDRNet [36] W-Box [45] DR [75] DPE [19] DeepUPE [100] MIRNet (Ours) PSNR 21.96 18.57 …`
  - `c_0a66c8653690`（`comparative`，subject=`skff`）：`Rows = 1 Rows = 2 Rows = 3 Cols = 1 Cols = 2 Cols = 3 …`
  三条都是 LaTeX 表格行，会生成 `"epll negative ablation"` / `"hdrnet fails on dnd,sidd"` / `"skff …"`。
- 另注：`claim_type` 只有 `factual/comparative/mechanistic` 三值（全库 341 SUPPORTED：factual 248、comparative 93），**没有**能筛掉表格的类型；因此靠 `status` 一个条件无法表达「重要」。
- 修法：选样加一道文本门槛——文本须含 `dB`/`%`/`percent` 等真实数值且不含 `Method … PSNR`、`Rows = 1` 这类表格残片标记。在该 run 上实测该门槛后剩 **5 条**（`c_7408b1a59d15`/`c_82f3037dd0c4`/`c_b1815086eb91`/`c_f65208b81314`/`c_feaf05e78e46`），前 3 条里 2 条是正常比较句（`lp-kpn`、`mirnet`），1 条仍需 P0-02 的 `self@` 回退——两条修法互补，计划里应把这条门槛的真实筛选结果写成验收期望值。

**P0-04 反证词表在本研究领域退化成单一个 `degrad`，verdict 失去解释力**
- 位置：计划 §1 第 43 行（`negative` / `fail` / `worse` / `degrad` / `limitation` / `not improve`）。
- 证据：对真实库 **582 条** `source_versions.title` 做子串命中（大小写不敏感）：

  | 关键词 | 命中标题数 |
  |---|---|
  | `negative` | **0** |
  | `fail` | **0** |
  | `worse` | **0** |
  | `limitation` | **0** |
  | `not improve` | **0** |
  | `degrad` | **332（57.0%）** |

  去重后只有 31 个标题命中，全部来自 `degrad`；样本全是本领域的**主题词**：`Dairnet: Degradation-Aware All-in-One Image Restoration Network…`、`Degradation-aware feature disentanglement for task-conditioned all-in-one image restoration`。
  更关键的旁证：`degrad` 在本仓库里早已是**方向判定**的构成词——`claims.py:68` 的 DOWN 词表就是 `(degrades?|drops?|worse|hurts?|fails? on|lowers|…)`。同一个词既当「主张是下降」的证据，又当「有人反对该主张」的证据，语义自相冲突。
- 后果：在「只搜标题」的前提下，SUSPECT 的判定等价于「标题里有没有 degradation」，即本领域大多数论文都会被标成疑似反证；而真正该命中的 `negative ablation`、`fails to improve` 这类短语在标题里 0 命中。verdict 三态会退化为「ALL_KNOWN 或 SUSPECT 随机」。
- 修法：删 `degrad`（或改为「`degrad` 必须与 `claim` 的 dataset/metric 共现且不接 `-aware`/`-agnostic`」这种可判定的负向规则）；把 `negative`/`limitation` 换成标题里真实存在的短语模式（如 `revisited`、`re-examined`、`does not`、`fails to`、`without`）；并在计划里写明「本词表在 582 条真实标题上的命中率」作为验收数字，否则无法判断词表是否退化。

### 3.2 P1（需改后实施）

**P1-01 「已知源剔除」没有可复用的现成函数，且计划描述的规则与仓库规则不是同一条**
- 位置：计划 §2.3 第 82 行、§5 风险表第 136 行（「与 P4 同规则（标题小写 + DOI/arXiv id 优先），不新增启发式」）。
- 证据：
  - `sources/discovery.py:30-51` 的 `dedupe_candidates` 的键是 `(candidate.provider, "doi:…/arxiv:…/title:<normalize_title>|<year>")`（`:46`）——**按 provider 分桶**，用于同一次 discovery 内跨 query 去重，**不能**用来跟库里已有 `source_versions` 比对。
  - 仓库真正的身份规则是 `sources/resolver.py:141-147` `_version_key`（`doi:` > `arxiv:` > `title:<normalize_title>|<year>`）与 **work 层**模糊匹配 `title_similarity >= 0.92` + `author_overlap >= 0.5` + `year ±1`（`:24-26`、`:108-121`）。
  - 标题不叫「小写」而是 `normalize_title`（NFKC + 去 LaTeX 命令 + 去标点 + 折叠空白，`sources/normalize.py:71-82`）。
- 后果：说「不新增启发式」不成立（对比 DB 的这段逻辑本来就是新的）；若实施者真按「标题小写」写，同名不同年、或 LaTeX/标点有差异的同一篇会被判成新候选。
- 修法：明确写成「剔除规则 = `_version_key` 三元组（doi > arxiv_id > `normalize_title|year`）」；`dedupe_candidates` 只用于新候选之间的去重，且要说明它按 provider 分桶、不能跨 provider 用；补一条与 P2/P4 规则一致的对照用例（同 DOI 不同标题 → 判已知）。

**P1-02 run 作用域与 memo 重渲染没写清，验收 4 无法闭环**
- 位置：计划 §2.3 第 79-84 行（`run_falsification(run_id, ...)`）、§4 第 127 行（真实 run 一次）。
- 证据：验收点名的 `run_4b2bd0da29b4` 在库里是 `status=COMPLETED / current_phase=completed`；`supervisor.py:168-170` 的 `_transition` 与 `:700` 表明 phase 是受状态机管理的。计划既没说写入 COMPLETED run 是否合法、也不说是否要改 `run.current_phase`；也没说 memo 怎么更新——memo 文件在 run 结束时已落盘（见 `human_decision.md:238` 的「memo 文件先于提交落盘」），事后加段**不会**回写磁盘文件，只能靠 `report` 子命令重新渲染（`cli.py:253-255` → `build_memo_from_run`）。
- 后果：验收 4 只能看到 attempt 行数，看不到 `# Falsification` 段；「COMPLETED 的 run 里多出新表数据」也让 phase 语义与 §10.1 状态机不一致。
- 修法：在 §2.3 加一句「`falsify` 是 `run` 的**后置只读分析**：不改 `run.status`/`current_phase`，只在 `falsification_attempts` 落记录」；在 §4 第 127 行把 memo 验证改成「`research-os report <run_id>` 输出中可见 `# Falsification` 段」，不要指望磁盘 memo 被刷新。

**P1-03 三条变异探针里有 2 条是假探针；§6 列出的 12 条分支里有 10 条没有红用例**
- 位置：计划 §4 第 126 行（变异探针三条）、§4 第 125 行（fixture 验收三断言）。
- 证据与推演：
  - **变异 3（verdict 恒 `NO_EVIDENCE`）——假探针。** 验收三断言是「attempt 行数=3、事件 3 条、memo 段出现且带链接」，三者都与 verdict 取值无关；计划的两条 memo 用例只测「有/无 attempt 两种文本」（第 117 行），不断言 verdict 与 suspect 条目。删掉判定逻辑后全绿。更硬的一条：fixture 唯一的可回放候选集 `fixtures/source_candidates/candidates.json`（7 条）**标题逐条核对后不含 6 个反证词中的任何一个**，所以离线路径本来就产不出 SUSPECT，「恒 NO_EVIDENCE」与「正确判定」在 fixture 上不可区分。
  - **变异 2（去掉 `SUPPORTED` 过滤）——假探针。** 计划没有任何一条用例种下非 SUPPORTED 的 claim 并断言其被跳过；而 fixture slice（`tests/integration/test_claim_synthesis.py:21-30` 对 `sample_paper.md`）本身就产出 4 SUPPORTED + 2 UNSUPPORTED（`:67-77`），去掉过滤后 attempt 数变 6，但计划没有任何断言锁住「只有 3 条」之外的组成。
  - **变异 1（删已知源剔除）——只在补了断言后成立。** 现有 fixture slice 的 `source_version` 是本地 markdown，无 doi/arxiv_id，与 7 条 fixture 候选零身份重合；验收三断言在删掉剔除逻辑后照样通过。
- 修法：见 §6 缺口表，至少补 `test_falsification_skips_non_supported`、`test_falsification_verdict_distinction`、`test_counter_query_self_prefix_falls_back` 三条，才能让三条探针各有一条唯一红用例。

**P1-04 `_ADDED_COLUMNS` 被当成了「新建表」的工具，且迁移测试挂错文件**
- 位置：计划 §2.1 第 67 行（「表 + `_ADDED_COLUMNS` + repo」）、§3 第 114 行（`test_repositories`（往返 + `_ADDED_COLUMNS`））、§5 第 137 行（「新表 `falsification_attempts` + 新列走 `_ADDED_COLUMNS`」）。
- 证据：`storage/database.py:54-69` 的注释写得很清楚——「`create_all` only creates missing tables, it never ALTERs an existing one」，`_ADDED_COLUMNS` 是给**既有表补列**的 `ALTER TABLE ADD COLUMN`（使用点 `:112-119`，且 `if not rows: continue  # table does not exist yet; create_all just made it`）。新表由 `create_all` 直接建。
  另：`_ADDED_COLUMNS` 的迁移断言不在 `test_repositories.py`，而在 `tests/unit/test_database.py:53-124`（先 DROP COLUMN、再 `init_db`、再读回校验）；全仓测试里 `_ADDED_COLUMNS` 只在 `tests/integration/test_preview_semantics.py:276` 的一行注释里出现过。
- 后果：按现写法实施会去写一条无意义的「新表迁移」断言；若 P7 只在 `tables.py` 加 Row 而不登记字典，是正确的，但计划把它写得像是必须步骤。
- 修法：§2.1/§5 改为「新表只需 `storage/tables.py` 加 `Row` 子类（`create_all` 生效），**不**登记 `_ADDED_COLUMNS`；仅当给既有表加列时才登记」；如果确实要补老库迁移用例，参照 `test_database.py:53-124`，不要挂在 `test_repositories`。

**P1-05 「只搜标题/摘要」在 OpenAlex 路径上不成立**
- 位置：计划 §0 表格（第 19 行）、§1 第 41 行、§1 第 43 行。
- 证据：`abstract` 字段存在（`models.py:115`），但 OpenAlex provider 的 `_SELECT` 不含该列（`providers.py:314`），构造候选时也不传 `abstract`；Crossref 的 `_SELECT` 含 `abstract`（`:264`）并取 `item.get("abstract")`，但常为空或被 JATS 包裹（`:253`）。只有 arXiv 路径稳定填（`:97`）。
- 后果：若标记逻辑只扫摘要，OpenAlex 候选永远 0 命中；若只扫标题，则退回 P0-04 的单 `degrad` 问题。
- 修法：明写「判定扫 `title`，`abstract` 有则叠加并在 payload 标 `basis: "title"|"title+abstract"`」；同时把「摘要级」这个措辞从 §0/§1 里去掉或加限定（本机链路预算只够搜标题，摘要本身是候选元数据、不是自己抓的）。

**P1-06 fixture 无法产出 SUSPECT/ALL_KNOWN，验收第 2 条的「带链接」不可达**
- 位置：计划 §4 第 125 行（「memo `# Falsification` 段出现且带链接」）、§2.5 第 106 行（`--fixture` 复用 `FixtureProvider`）。
- 证据：`FixtureProvider`（`providers.py:331-361`）的 `search` **完全忽略 query**，按文件名顺序回放目录内全部 `*.json`，末尾 `records[:limit]` 截断（`:355`）；负载取 `candidates` 键（`:350-352`）。fixture 共 6 个目录（`claim_merge/`、`contradiction/`、`method_acquisition/`、`method_descriptions/`、`source_candidates/`、`sources/`），**只有 `source_candidates/candidates.json`（7 条）是它可消费的格式**；`sources/` 下的 `crossref_restormer.json`、`openalex_all_in_one.json` 顶层没有 `candidates` 键，回放为空。
- 后果：3 条 claim × 2 query 会重复回放同一批 7 条候选；这些标题不含反证词 → 全员 `NO_EVIDENCE`；与候选同 doi 的 source_version 也不存在 → `ALL_KNOWN` 分支同样无从触发。「带链接」这条断言在现有 fixture 上恒不成立。
- 修法：验收前补两个 fixture 种子——一条标题含反证短语的新候选（测 SUSPECT 渲染与链接）、一条与候选同 `doi` 的 `source_version`（测 ALL_KNOWN）；并在计划里注明 `FixtureProvider` 忽略 query，因此「≤2 query」在该路径上不可验证，只能在单测里用 Fake provider 断言。

**P1-07 `SUSPECT` 这个名字比证据强，memo 的「attempted to disprove」是过度声称**
- 位置：计划 §2.1 第 59 行（`FalsificationVerdict`）、§2.4 第 91 行（`Attempted to disprove 3 of 12 supported claim(s)`）、§5 第 134 行（「措辞固定为 suspect」）。
- 依据：在「不下载全文 + 只扫标题 + 词表命中」三条限制下，得到的其实是**一条线索**（一篇标题里带否定词的论文），既没读到它的结论，也没拿它和 claim 的 dataset/metric 对齐（`degrad` 那 332 条里绝大多数与被检 claim 无关）。`SUSPECT`（疑似）在中文语境里读作「该主张可疑」，而系统并不具备这个判断力；`attempted to disprove` 又把「发了两条 query」说成「做了反证」。
- 修法：verdict 改为 `NO_EVIDENCE / LEAD / ALL_KNOWN`（或保留 `SUSPECT` 但在 memo 与 CLI 输出里固定加一句「关键词命中不等于反证，需人工读原文」）；memo 首句改成 `Searched for counter-evidence to N of M supported claim(s) (title-level only, K searches)`。这与计划自己的边界声明一致，只是把措辞对齐到边界。

### 3.3 P2（建议）

- **P2-01 「P7 是 P8 的前提」不成立。** §21 的 primary metric 定义是 `unsupported major claims / all major claims`（`ResearchOS-Implementation-Plan.md:1022-1026`），只读 `claim.status`；`contradiction recall`（`:1032-1036`）来自 P5 的 `ContradictionAssessment`。二者都不读 `falsification_attempts`。P7 只对 P8 的**流水线对比**（`:1001-1006` 的 `…→ Falsification →…`）有意义。建议把第 22 行改成「P8 的指标本身不依赖 P7；依赖的是 §20 的流水线对比需要 Falsification 阶段存在」，这样理由是实的，也不会让人误以为 P8 要读新表。
- **P2-02 链路速率引用区段漂移。** 第 24 行写「16–21 KB/s（§9.3）」；`docs/evaluation/2026-11-16-p2-live-run.md` 的 §9.3 只支撑 16/20 KB/s（`:315/:326/:328/:329`），21.7 KB/s 在 §9.6（`:396`）。改成「16–20 KB/s（§9.3；21.7 KB/s 见 §9.6）」。
- **P2-03 「capsys 断言行数」不合仓库惯例。** 既有 CLI 用例全是 `main([...])` 直调 + `capsys`，但断言一律是**子串包含**（`tests/unit/test_cli_sources.py:32-34`），条数则另开 session 走 repo 统计（`tests/unit/test_cli_claims.py:47-57`）；无一处从 stdout 解析行数。建议 CLI 用例只断言输出含 `attempts: 3` 之类的稳定子串，条数断言交给 repo。
- **P2-04 memo 段插入位置没钉死。** §2.4 只说「新增 `# Falsification` 段」并「在 `# Uncertainty` 末尾加一句指向它」；按现有渲染顺序（`memo.py:638` Uncertainty → `:647` Gaps → `:651` Sources），自然位置是 Uncertainty 之后、Gaps 之前。写明一句，免得实施者插到 Sources 之后。
- **P2-05 `extract_keyterms` 直接复用在 claim 文本上会掺垃圾。** 实测（`sources/query.py:12-35`）：`all-in-one`、`mamba-based` 这类连字符词**保留完好**（这点计划是对的），但小数点被切开——`33.92` → `33`,`92`、`0.42` → `42`；通用动词（`achieves`/`outperforming`/`restores`）会进词表；CJK 被 `_SPLIT` 整体丢弃（`方法在 Rain100H 上 PSNR 提升 0.42 dB` → 只剩 `rain100h`/`psnr`/`42`/`db`）。建议在 `counter_query` 层再做一遍：丢纯数字、丢动词、保留连字符词。
- **P2-06 memo 样例的「3 of 12」与真实验收 run 不符。** 第 91 行的示例数字是 12 条 supported，而验收点名的 `run_4b2bd0da29b4` 是 48 条。把示例换成真实数字，验收时就能逐字对照。

---

## 4. 计划中写错的事实

| # | 计划原文 | 实际 | 证据 |
|---|---|---|---|
| 1 | `identity_key` 形态 `<method>\|<dataset>\|<metric>\|<value>\|<direction>\|…`（L71） | 7 段：`subject\|task\|dataset\|metric\|direction\|conditions\|value_bucket`；`value_bucket` 在末尾，第 2 段是 `task` | `claims.py:107-126` |
| 2 | method 缺省写 `unknown`（L73 隐含） | 缺省写**空串**（`self.subject or ""`）；`"unknown"` 在库里从未出现；另有历史行写的是字面 `"None"`（旧代码产物） | `claims.py:118-119`、`:110-112` |
| 3 | 取第一段当 method（L71） | 第一段是**主语槽位**：方法名 / `self@<svid>` 自指 / 空。实测 129/334 为 `self@`、13 空、2 字面 `None` | `claims.py:139`、`:237-243`；真实库普查 |
| 4 | 「新表 + 新列走 `_ADDED_COLUMNS`」（L67/L114/L137） | 新表由 `create_all` 建；`_ADDED_COLUMNS` 只服务既有表的 `ALTER TABLE ADD COLUMN` | `database.py:54-69`、`:112-119` |
| 5 | 「与 P4 同规则（标题小写 + DOI/arXiv id 优先）」（L82/L136） | 规则是 `_version_key`（doi > arxiv > `normalize_title\|year`）+ work 层 `title_similarity≥0.92`/`author_overlap≥0.5`/`year±1`；标题不是「小写」而是 `normalize_title`；且**没有**「对比 DB 已知 sources」的现成函数 | `resolver.py:141-147`、`:24-26`、`:108-121`；`normalize.py:71-82`；`discovery.py:46` |
| 6 | 「只查标题/摘要」（L19/L41/L43） | 字段有 `abstract`，但 OpenAlex 恒不填、Crossref 常为空，只有 arXiv 可靠 | `models.py:115`；`providers.py:97`、`:253`、`:314` |
| 7 | 反证词表含 `negative`/`fail`/`worse`/`limitation`/`not improve`（L43） | 这 5 个词在 582 条真实标题里命中 **0** 次；`degrad` 命中 332 次（57%），且在本仓库已被用作「方向=下降」的判定词 | 真实库普查；`claims.py:68` |
| 8 | `test_repositories`（往返 + `_ADDED_COLUMNS`）（L114） | `_ADDED_COLUMNS` 迁移断言在 `test_database.py:53-124`；`test_repositories.py` 里没有 | `tests/unit/test_database.py:53-124`；`tests/integration/test_preview_semantics.py:276`（唯一提及，仅注释） |
| 9 | 「capsys 断言行数」（L118） | 既有 CLI 用例无一处从 stdout 断行数，全是子串包含 + repo 计数 | `tests/unit/test_cli_sources.py:32-34`；`tests/unit/test_cli_claims.py:47-57` |
| 10 | 「16–21 KB/s（§9.3）」（L24） | §9.3 支撑 16/20 KB/s；21.7 KB/s 在 §9.6 | `docs/evaluation/2026-11-16-p2-live-run.md:315/326/328/329`、`:396` |
| 11 | 「P7 是 P8 评估里 unsupported claim rate 的前提」（L22） | 该指标按定义只读 `claim.status`；contradiction recall 读 P5 产物 | `ResearchOS-Implementation-Plan.md:1022-1026`、`:1032-1036` |

---

## 5. 真实库核对表

只读普查（`sqlite:///D:/ResearchOS/research_os.db`，`mode=ro`）。全库 361 条 claim：SUPPORTED 341 / UNSUPPORTED 20；SUPPORTED 中 `identity_key` 非空 **334** 条、NULL 7 条。

| run_id | claims | SUPPORTED | SUPPORTED+ik | seg0=`self@` | seg0=空 | seg0=`"None"` | 示例 `identity_key` |
|---|---|---|---|---|---|---|---|
| `run_4b2bd0da29b4` ★验收 | 48 | 48 | **48** | 20 | 1 | 0 | `epll\|image restoration\|dnd,sidd\|psnr,ssim\|\|backbone=convolutional;baseline=cbdnet;degradation=dense;training=pre-trained\|psnr=33.51;ssim=39.88` |
| `run_9ae1b5a26b0e` | 48 | 48 | 48 | 20 | 1 | 0 | `mirnet\|image restoration\|dnd,sidd\|\|UP\|backbone=convolutional;baseline=kind;degradation=dense;training=pre-trained\|dB:3.27` |
| `run_19ac39f79b81` | 48 | 48 | 48 | 20 | 1 | 0 | `\|image restoration\|dnd,sidd\|\|\|backbone=convolutional;baseline=cbdnet;…\|`（seg0 空） |
| `run_fef9995a59a9` | 48 | 48 | 48 | 20 | 1 | 0 | （与 `run_4b2bd0da29b4` 同族：同一篇论文的复跑，seg0 分布 20/1/27 一致） |
| `run_e6c4b65ce27d` | 74 | 64 | 64 | 22 | 6 | 0 | `\|image restoration\|lol\|\|\|backbone=mamba;degradation=light;scale=0.459b;training=pre-trained\|`（seg0 空） |
| `run_4f1d8fe5b2c8` | 49 | 45 | 45 | 14 | 2 | 0 | `seconds\|image restoration\|reds\|psnr,ssim\|\|backbone=cnn;degradation=heavy;scale=42b\|`（垃圾词） |
| `run_aeaad45142e9` | 24 | 24 | 24 | 6 | 1 | 0 | `all-in-one\|image restoration\|imagenet\|\|UP\|backbone=transformer;baseline=cnns;…\|` |
| `run_0e35a0e0c190` | 6 | 4 | 4 | 3 | 0 | 1 | `self@sv_26f407a93009\|None\|rain100h\|psnr,ssim\|UP\|\|psnr=0.42;ssim=0.013`（含字面 `None` 的历史行） |
| `run_672672c28444` | 6 | 4 | 4 | 3 | 0 | 1 | `None\|None\|\|\|None\|\|`（整行 `None` 的历史行） |
| `run_f4b4e586caa2` | 1 | 1 | 1 | 1 | 0 | 0 | `self@sv_cdaceabd923a\|\|\|\|UP\|protocol=zero-shot;scale=8xa100\|` |
| `run_50be4940655e` / `run_686bf7d2a17b` / `run_9e525497b61c` / `run_e51070216fb4` | 1/1/1/6 | 1/1/1/4 | **0** | – | – | – | SUPPORTED 有，但 `identity_key` 全空 → 按计划选不出 |
| `run_2886d9d34c53` / `run_a470ed98ea58` / `run_7caf74e6d59b` / `run_c284a0c4f48a` / `run_ed99a43373e0` / `run_4432973a9340` | 0 | 0 | 0 | – | – | – | 无 claim（2 个 FAILED、4 个停在 `sources-ready`） |

**合计 334 条中：`self@` 129、空 13、字面 `"None"` 2 → 144 条（43%）不可当方法名用。**

**验收 4 的可执行性**：`run_4b2bd0da29b4`（question = `Does spatial degradation conditioning help all-in-one image restoration?`，COMPLETED，48 条 claim 全部 SUPPORTED+ik，54 条 source_versions）**样本充足**，这条验收本身可执行——问题只在选样（P0-03）与取词（P0-02）。

---

## 6. 测试缺口清单

计划共 10 条用例（`test_counter_query` 4 + `test_falsification` 3 + memo 2 + CLI 1），"≥10 条"这个数字本身够；问题在**分支覆盖**与**判别力**。

| # | 行为分支 | 计划是否覆盖 | 建议补的用例与断言 |
|---|---|---|---|
| 1 | `ALL_KNOWN` / `SUSPECT` / `NO_EVIDENCE` 三态区分 | **无**（只数 attempt 行数/事件数/段出现，三断言与 verdict 无关） | `test_falsification_verdict_distinction`：三组种子（全已知 / 新候选命中反证短语 / 新候选无命中），分别断言 `verdict` 与 `suspect_sources` 长度 |
| 2 | `ProviderError` → `FAILURE(stage=falsification)` | **部分**（只断言「继续下一条」，不断言 FAILURE 事件与 payload） | `test_falsification_provider_failure_logs_event`：`_Broken` provider（范式见 `test_discovery_loop.py:11-35`），断言 FAILURE 事件 + `stage=="falsification"` + 下一条仍落 attempt |
| 3 | `max_claims` 截断 | **无** | `test_falsification_respects_max_claims`：5 条合格 claim、`max_claims=3`，断言 3 条且是最优序前 3 |
| 4 | `identity_key` 为空的 claim 被跳过 | **无** | 断言 SUPPORTED 但 ik 空 → 无 attempt（真实库有 7 条此类 SUPPORTED） |
| 5 | `status != SUPPORTED` 被跳过 | **无**（正好是变异 2 的红点） | `test_falsification_skips_non_supported`：种 1 条 UNSUPPORTED，断言 attempt 只有 3 条 |
| 6 | 已知源剔除 | **有名义覆盖，无断言强度** | 种一条与候选同 `doi` 的 `source_version`，断言该候选不进 `suspect_sources`、不计入 `candidates_seen`；再断言全已知时 `verdict==ALL_KNOWN` |
| 7 | `candidates_seen` 计数 | **无** | 断言等于「身份去重后、剔除已知后」的新候选数 |
| 8 | 每条 claim 一个提交点（HD-022-B） | **无** | 参照 `tests/unit/test_live_commits.py`：中途断开后重开 session，已写 attempt 可查 |
| 9 | 候选身份去重（同 doi/arxiv/标题） | **无** | 同一身份两条记录只计一次 |
| 10 | `matched` 词表落库 | **无** | 断言 `suspect_sources[i]["matched"]` 含实际命中词 |
| 11 | `self@`/`"None"`/空 seg0 的回退 | **无**（§2.2 只列 `unknown`/空） | `test_counter_query_self_prefix_falls_back`：seg0 为 `self@sv_x` / `None` 时退回 claim 文本，**不得**产出 `"self@sv_x negative ablation"` |
| 12 | 表格残片不被选样 | **无** | 用真实 `c_00a5b78822eb` 文本作种子，断言不被选中 |

---

## 7. 可以开工的前提条件

按顺序满足，前 4 条是硬门槛：

1. **§2.2 重写**：按 `claims.py:107-126` 的 7 段索引取值；不可用谓词改为 `="" or =="None" or startswith("self@")`；`self@` 走 `method_profiles.name → source_versions.title → claim.text` 三级回退（并注明验收 run 的 profile name 为 NULL）；计划里附 3 条真库 claim 的**期望 query 文案**（建议用 `c_7408b1a59d15` / `c_b1815086eb91` / `c_f65208b81314`）。
2. **§2.3 选样重写**：加文本门槛（含 `dB`/`%` 且不含 `Method … PSNR`、`Rows = 1`），并把「在该 run 上应选中哪 3 条」的 id 写进计划——这是验收 4 的可判别依据。
3. **§1 关键词表重写**：删 `degrad` 或加负向规则；补「582 条真实标题命中率」作为词表验收数字；认定「只扫 title」。
4. **§4 验收重写**：三条变异探针各绑定一条唯一红用例；memo 验证改走 `report <run_id>`；fixture 先补 SUSPECT 与 ALL_KNOWN 两个种子，否则第 2 条验收的「带链接」无法成立。
5. **§5 run 作用域补一句**：`falsify` 是后置只读分析，不改 `run.status`/`current_phase`。
6. **§2.1/§3/§5 的 `_ADDED_COLUMNS` 表述改掉**：新表只加 `tables.py` Row 子类。

满足 1-6 后，P7 仍可在原定边界内（不下载全文、不改 `Claim.status`、不做 LLM 判定）落地，不需要扩成「读全文做反证」。

---

## 8. 核对方法与残留

- **代码事实**：`claims.py` / `discovery.py` / `resolver.py` / `normalize.py` / `providers.py` / `database.py` / `tables.py` / `enums.py` / `memo.py` / `cli.py` / `supervisor.py` 逐处读原文取行号；`events` 表约束以 `sqlite_master` 的建表语句实测（`event_type VARCHAR(32) NOT NULL`，无 CHECK）。
- **真实库**：7 个只读查询脚本（`mode=ro`），覆盖 claims 状态/段分布、per-run 汇总、`run_4b2bd0da29b4` 明细、582 条标题的关键词命中、`method_profiles`、`claim_type` 分布。**未写库、未跑任何会写库的 CLI。**
- **变异探针**：**未实际施加**（P0 约束是「不动 `src`」）。第 3.2 节 P1-03 与 §6 的结论是**推演**——基于「哪些断言引用了被变异的那个值」逐条比对得出。若需要实测（把 `src` 复制到临时目录再变异），可由实施前的另一轮审验补做。
- **未验证**：arXiv 实时搜索的候选标题分布（本报告关于关键词退化的结论基于库内 582 条已检索标题，属**同领域内推**，不是反证搜索的真实返回样本）。这一条建议在 P7 实施后第一次真跑时用实测数据回填。
- 本报告未提交；`src/`、计划文件、`tests/` 均未改动；临时脚本与 pytest 输出落在 `.pytest_tmp_review/`（已被 `/.pytest_tmp*/` 忽略）。

# P8 Evaluation 计划审验报告

- **审验对象**：`docs/superpowers/plans/2026-11-17-p8-evaluation.md`。审验开始时读到的是 319 行版本；**审验期间计划被并行修改**（`12:50:28`，319 → 336 行）。本报告的行号一律对**当前 336 行版本**，并单列「审验期间已修正」的项，避免拿旧版的问题去指责新版
- **基线**：`master` @ `95e83ca`。计划第 7 行声明 `532 passed / 2 skipped / 534 collected`
- **审验方式**：四个只读切片独立核对（① 计划引用的代码事实与行号；② 真实库数字与真实文件；③ 指标可判别性与上游 §20/§21 硬要求；④ §6 用例与三条变异探针，外加 ADR 合规），主审另做 §21 原文逐字复核、全量套件实跑、工作区状态取证。**全程只读**：未改 `src/`、未改计划、未改 `tests/`、未 commit、未联网、未写库（`research_os.db` 一律 `mode=ro`）
- **基线自测**：`pytest -o addopts="" -q` → **532 passed, 2 skipped, 1 warning in 21.00s（534 collected）**，零失败。计划第 7 行成立；`architect.md` 维护记录里 P7 行的 `531 passed` 是 P7 收口前的中间数，属文档滞后，不计问题项
- **模型说明（按你的要求置顶）**：**「用 kimi3.1pro 审验」这一指定未能执行。** 本次会话没有暴露可指定模型标识的入口，因此**无法确认实际使用的模型**，也无法确认该指定是否生效。本报告的每一条结论都由可复核的代码行号、真实库计数或真实文件比对支撑，不依赖模型选择；但「kimi3.1pro」这一要求应视为**未满足的约束**，而非已满足。

### 三项专项确认（逐条回答）

| # | 你要求确认的点 | 结论 | 依据（当前 336 行版本） |
|---|---|---|---|
| ① | `run_4b2bd0da29b4` 的 `citation_integrity` 是 **50/50 SUPPORTS**，不是 371 | **已解决** | 计划 L135-137 已改为「有 **50 条 SUPPORTS 关系**；全部 371 条 evidence 逐字命中偏移」；验收 L281-283 已改为 `citation_integrity 50/50`。与实测一致：该 run 48 条 claim 全 SUPPORTED、evidence 行 371、`SUPPORTS` 关系 50 |
| ② | 来源身份 helper 是 `supervisor._source_identity`，不是 `resolver._version_key` | **已解决** | 计划 L142-144 已写明「同 `supervisor._source_identity` 的 SourceVersion 侧规则；`resolver._version_key` 接受的是 SourceCandidate，不能直接套到 SourceVersion」。与代码一致（`supervisor.py:145-153`、`resolver.py:141`） |
| ③a | §21 `method_acquisition` 已补进计划 | **已解决** | 计划新增 §2.3 第 9 项（L177-185）：按域报 L1–L4 的 A/C/gaps，本轮落 `NOT_MEASURED (no labelled L1-L4 corpus for the seed tasks)`，并明写「不把 40 篇 holdout 审计冒充成种子任务分数」；§3 L262-263 与第 18 条用例（L327）配套。这处补法比多数实现更诚实 |
| ③b | §22 `expected_scope_issues` 已补进计划 | **仍需修** | 计划全文对 `scope_issue` / `expected_scope` **零命中**；任务 schema（L62-80）无该字段，校验规则（L82-88）也未提及。上游 §22 的任务模板含此项（切片核对：`ResearchOS-Implementation-Plan.md:1129-1131`）。属 P2，不阻断，但不能写成「已解决」 |

### 审验期间的仓库状态（影响返工范围，必须先说）

本轮第一条命令的 `git status --short` 只有一行 `?? docs/superpowers/plans/2026-11-17-p8-evaluation.md`。此后工作区出现**并行实施**，时间戳 12:45–12:53：

| 时间 | 产物 |
|---|---|
| 12:45:03–12:45:24 | `benchmarks/tasks/aioir_001..005.json` |
| 12:46:14–12:47:48 | `src/research_os/benchmark/{tasks,runner,__init__}.py` |
| 12:49:28 | `M src/research_os/cli.py`（+41 / −1，加 `bench` 与 `--db`） |
| 12:50:28 | **计划本身被改（319 → 336 行）** |
| 12:51:11–12:52:19 | `src/research_os/benchmark/{controls,baselines,metrics}.py` |
| 12:53 后 | `tests/integration/test_benchmark_run.py`、`tests/unit/test_benchmark_{tasks,metrics}.py` |

`12:53:19` 现场快照：HEAD 仍 `95e83ca`（未 commit），上述全部未跟踪，仅 `cli.py` 是已跟踪文件的修改。产物布局与计划 §1 任务表逐项对应，判断为**按本计划正在落地的并行实施**。

**这不改变审验对象的判定，但改变后果**：本报告 P0 若成立，返工范围含已写入的五个模块与 `cli.py`。报告第 1 节因此给出「先停手还是先改计划」的顺序。

---

## 1. 结论

**打回 —— 改完 P0 再验收。P0 5 条，其中 1 条的分数口径已随 12:50 改版修正（P0-04 的分母部分），其余 4 条与 P0-04 的剩余部分仍阻断。**

这份计划最值得保留的是**边界自觉**，而且不是漂亮话：零新表零迁移（§2.7）、`local` 模式下拒绝把 `source_coverage` 报成 100%（§2.3 第 4 项）、无凭据时 Baseline A/B 落 `NOT_MEASURED` 且明写只能 PARTIAL（§4 第 7 条）、抽取式对照明确不叫 Baseline、`method_acquisition` 落 `NOT_MEASURED` 并声明不拿 holdout 冒充种子分数。**六篇语料在本机齐备、计划引用的 13 个文件 `sha256` 全部对上**（§5.2）。

但不能照现状验收，三条原因：

1. **架构归属未决且已落地**。ADR-032 明文要求评估工具放 `scripts/`、不建库内包，判据是「不被 runtime 引用、无第二个消费者」。`research_os/benchmark/` 正好满足这两个判据（只被 CLI 与测试引用），计划全篇未提 ADR-032 一个字，而代码已写进 `src/`。
2. **主指标的判别力等于零**。`unsupported_claim_rate` 是 §21 明文标注的 **primary metric**，但按计划的 major 门槛，真实库里 **20 条 UNSUPPORTED 主张一条都进不了分母**（全是定性散文，无 `dB`/`%`）；验收点名的 `run_4b2bd0da29b4` 是 0 条 UNSUPPORTED，所以 L283 的 `unsupported major 0/5` 是**恒等式**，不是测量。换 `run_e6c4b65ce27d`（0/3）或 `run_4f1d8fe5b2c8`（0/2）一样。
3. **`citation_integrity` 仍以「可定位性」顶替 §21 的 citation correctness**。分母已改对（50/50），但 §21 第 1016 行要的是 `Does the cited evidence actually support the claim?`（语义判定），计划实现的六项检查全是「这句话确实在原文这个位置」。计划自认恒 100%（L136-137），仍放在主表；而真正的 support 判定在 scorecard 里**连一个 `NOT_MEASURED` 格子都没有**（只写在 L134 的 note 里）。

不是「推倒重做」：§2.1 任务格式、§2.2 五个种子任务、§2.3 第 9 项、§2.6 CLI 与产物、§2.7 零迁移、§5 风险表骨架都可用。要改的是 §2.3 的指标口径与状态归属（第 1、2、5 项）、§2.4 的 runner 前置步骤、§1 的包归属声明，以及 §4/§6 的验收与用法。

**处理顺序**：先停并行实施，改完 P0-01（归属）与 P0-02（建 run 前置）再继续写代码；P0-03/04/05 是指标口径，改计划 + 补用例即可，已写的 `metrics.py` 按新口径调整不算白做。

---

## 2. 先说站得住的部分

| 主张 | 核对结果 | 证据 |
|---|---|---|
| 零新表、零新列、零迁移可行 | **成立** | `tables.py:191` `budget: Mapped[dict] = mapped_column(JSON, default=dict)`；写入 `repositories.py:775` `budget=run.budget.model_dump()`；`ResearchBudget(**row.budget)` 对缺键走 pydantic 默认值 |
| `run.budget` 有 `search_calls`/`llm_calls`/`sources_deep_read`/`cost_usd`，无 token 字段 | **成立** | `models.py:312-316`；全表无 `prompt_tokens`/`completion_tokens`/`total_tokens` |
| `Evidence` 的 `chunk_id`/`char_start`/`char_end`/`text` 逐字正确 | **成立** | `models.py:130`、`:136-138`；`SourceVersion.verified` 是 `bool`（`models.py:84`），非枚举 |
| chunk 可按下标取回、带 `text`、有 `source_version_id` | **成立** | `SqlChunkRepository.get`（`repositories.py:404`）、`list_by_source`（`:408`）；`DocumentChunk.text`（`models.py:380`） |
| 身份规则 `doi > arxiv > normalize_title\|year` 表述正确，且已改用正确 helper | **成立** | `supervisor.py:145-153`；`normalize.py:75-82`；计划 L142-144 |
| `run_vertical_slice` 的签名与语义 | **成立**（缺前置，见 P0-02） | `supervisor.py:464-469`；元素 `(path, title, declared_type)`（`:484`） |
| `reports_dir` 是目录、memo 名为 `<run_id>.md` | **成立**（路径层级写错，见 P1-05） | `supervisor.py:784-787` |
| CLI 解析器惯例 `add_parser` + `set_defaults` + dispatch | **成立** | HEAD `cli.py:239`、`:256`、`:299` |
| CLI 用例惯例＝进程内直调 + 子串 + repo 计数 | **成立** | `tests/unit/test_cli_claims.py:47-57`；`test_cli_run_live.py:15` |
| 仓库无 PyYAML，用标准库 `json` 合理 | **成立** | `pyproject.toml:6-14` 无 yaml；`src/` 全文无 `import yaml` |
| 新包能被 setuptools 自动发现（须有 `__init__.py`） | **成立** | `pyproject.toml:28-29` |
| `reports/` 已被 `.gitignore` 覆盖 | **成立** | `.gitignore:22`（`data/pdfs/` `:25`、`data/html/` `:28`） |
| 抽取式对照不叫 Baseline、`variant` 四值区分 | **成立** | 计划 L208-211 |
| 无凭据不伪造基线数字、阶段只写 PARTIAL | **成立** | 计划 L17-21、L279-280、L284-288；`config.py:26` 默认 `none`，无 `.env`（实测） |
| `source_coverage` 在 local 落 `NOT_APPLICABLE` | **成立且诚实** | 计划 L147-151；全篇最重要的一处防自欺 |
| `method_acquisition` 落 `NOT_MEASURED` 并拒拿 holdout 冒充种子分数 | **成立且诚实**（12:50 新增） | 计划 L177-185 |
| 语料钉哈希、缺失不静默算 0 | **成立**（钉错对象，见 P1-06） | 计划 L85-86；缺语料走 `CORPUS_MISSING` |
| 引文分母已改为 SUPPORTS 关系（50），不再写 371/371 | **成立**（12:50 已修正） | 计划 L135-137、L281-283；实测 50 |
| 基线数字 532/2/534 | **成立** | 本轮实跑 21.00 s |

---

## 3. 问题清单

### 3.1 P0（阻断，必须改）

**P0-01 新建 `research_os/benchmark/` 包与 ADR-032 正面冲突，计划未作归属声明**

- 位置：§1 第 1-3 条（L29-35）、第 6 条（L40）、§3 任务表（L251-259）。全篇 `ADR` / `scripts/` 零命中。
- 证据：`architect.md:113`（ADR-032，ACTIVE）原文要求评估工具放 `scripts/`、不建库内包，理由是「离线一次性分析，不被 runtime 引用；建包会把它们变成公开 API，需要版本与稳定性承诺，而当前没有第二个消费者」。`scripts/` 实际 8 个脚本，全部离线分析；`src/` 全仓无一处 `import scripts`。`research_os/` 下既有子包全被 runtime 引用（`reporting/memo.py` 被 `supervisor.py:48`、`main.py:89`、`cli.py:23` 引用），**仓库内不存在「只被 CLI 引用的分析工具」库内包先例**——ADR-032 一致执行。
- 后果：一个只被 CLI 与测试引用的离线工具变成库内公开 API，与仓库架构判据相反；返工时要连同 `cli.py` 的 import 一起挪。
- 修法（二选一，开工前定）：
  - **(a) 放私有脚本目录**：五模块放 `scripts/benchmark/`（不挂 `research_os` 包、不进公开 `__init__`），`bench` 以脚本方式提供。与 ADR-032 和全部先例一致。
  - **(b)** 保留 `research_os/benchmark/`，但补**偏离登记**：① 消费方清单（仅 `cli.py` + 测试，附「supervisor/main 不引用」依据）；② 承诺非公开 API、不给版本稳定性承诺；③ 第二消费者出现前不开放公共接口；④ 为何不走 `scripts/`。
- **不要**用「CLI 是 runtime」支持建包：ADR-032 判据是「不被 runtime 模块 import」，不是「不能被命令行调用」——`scripts/` 本就命令行直跑，CLI 包一层 dispatch 不改变离线分析性质。

**P0-02 runner 缺「建 run + question」这一步，照计划实现第一个任务即抛 `KeyError`**

- 位置：§2.4 L199-200、§2.6 L237。全篇未提建 run。
- 证据：`supervisor.py:464-476` — 参数是**已存在**的 `run_id`；`:472` `SqlRunRepository(...).get(run_id)`，`:473-474` 取不到 `raise KeyError`，`:475-476` 再取 question 并 `assert`。现成入口是 `supervisor.py:294` `create_run(self, question_text: str, domain: str | None = None)`（`:296` 建 question、`:309` 建 run）。
- 后果：把 `task.id` 当 `run_id` 传进去，五个任务全部 `KeyError`；绕过 `create_run` 手写，还要自带 `ResearchBudget(...)`（`repositories.py:767-778`）与 `question` 的 `min_length=3` 校验（`models.py:46`）。
- 修法：§2.3/§2.4 增一步「`run_id = supervisor.create_run(question_text=task.question, domain=task.domain).id`，再 `run_vertical_slice(run_id, [(abs_path, title, "pdf"), …], reports_dir=…)`」，并写进 §3 任务表。

**P0-03 `unsupported_claim_rate` 的分母定义漏两个合取，且在真实语料上判别力为零；L283 的「0/5」是同义反复**

- 位置：§2.3 第 1 项 L122-127、§4 第 6 条 L281-283。
- 证据（均实测）：
  1. **门槛少两道**。P7 谓词是四元合取（`supervisor.py:166-173`）：`status == SUPPORTED`（`:169`）、`identity_key` 非空（`:170`）、`_NUMERIC_VALUE.search`（`:171`）、`not _TABLE_FRAGMENT.search`（`:172`）。计划只写后两道——而这恰好让「unsupported major」的分子**可以非零**，是唯一能救该指标的合取，却被漏掉。
  2. **真实库 20 条 UNSUPPORTED，major 命中 0**。`run_e6c4b65ce27d` 10 条、`run_4f1d8fe5b2c8` 4 条、`run_0e35a0e0c190`/`run_672672c28444`/`run_e51070216fb4` 各 2 条，逐条过数值门槛全部落空——它们都是定性散文（"may improve"/"is effective"），不带数值单位。不是语料缺陷，是「被标 UNSUPPORTED 的句子本来就不是定量句」。
  3. **替代样本救不了**：`run_e6c4b65ce27d` 74/64/10，major=3 → `0/3`；`run_4f1d8fe5b2c8` 49/45/4，major=2 → `0/2`。
  4. **验收样本是恒等式**：`run_4b2bd0da29b4` 48 条全 SUPPORTED、0 条 UNSUPPORTED，`0/5` 在结构上必为 0。
- 后果：§21 的 **primary metric** 在现有语料上永远报 0，`unsupported` 列是装饰；L283 用这个 0「证明评分函数对真实库可用」，证明的是「能跑通」，不是「能抓错」。
- 修法：① major 改成**四元合取**（补 `status == SUPPORTED` 与 `identity_key` 非空），注明与 P7 选样一致；② L283 写明 `0/5` 的恒等性（或换 `run_e6c4b65ce27d` 的 `0/3` 并同样说明），**不得**当判别力证据；③ 补一条合成夹具专测红方向：一条含 `dB`/`%` 的 UNSUPPORTED claim → `1/1`。这第三条用例是该指标唯一的判别力来源，必须进 §6 并绑变异探针。

**P0-04 `citation_integrity` 仍以「可定位性」顶替 §21 的 citation correctness；分数口径已修正，指标替换未修正**

- 位置：§2.3 第 2 项 L129-137、§4 第 6 条 L281-283。
- 证据：
  1. **不是同一个指标**。`ResearchOS-Implementation-Plan.md:1014-1016` 逐字：`### Citation correctness` / `Does the cited evidence actually support the claim?`——要**语义支持判定**。计划的六项检查（chunk 存在 / 同源 / 偏移界内 / 逐字相等 / 来源 verified）只证明「这句话确实在原文这个位置」。
  2. **分母已修正（本项唯一已解决的部分）**：L135-137 与 L281-283 已改成 50 条 SUPPORTS 关系 + 371 条 evidence，与实测一致（SUPPORTS 关系 50，evidence 行 371；全库 3 101 条 evidence 仅 374 条被关系引用）。
  3. **恒 100% 在主表里没有刹车**：`note` 写在 L134，但汇总层只渲染 `N/N` 不进 note；真正的 support 判定在 scorecard 里**没有独立格子**（`metrics.py` 的指标字典只有 7 个键），缺口在产物里不可见。
  4. **偏移须固定为字符偏移**：371 条逐字比对，字符切片 371/371 通过，按 UTF-8 字节切片 **139/371（232 条假红）**。计划未注明类型。
- 后果：恒满分的回归锁占据主表，会被读成「引文质量优秀」；§21 最难那项在产物里不可见，缺口被一个漂亮的 100% 遮住。
- 修法：① 指标**改名加限定**（如 `citation_locatability`），note 固定「只证明可定位，不含支持判定」；② 汇总行并列 status 与 note 摘要，不单显 `N/N`；③ 补独立格子 `citation_support: NOT_MEASURED`，让缺口在 scorecard 里可见；④ 固定「字符偏移」并补一条含非 ASCII 字符的偏移用例。

**P0-05 `contradiction_recall` 把「本轮没备分母」标成「结构上不适用」，且未进「不做」清单**

- 位置：§2.3 第 5 项 L153-158、§2.2 L88、§1「不做」清单 L44-54。
- 证据：§21（`ResearchOS-Implementation-Plan.md:1035`）定义 `detected known contradictions / all known contradictions`——分母概念上**存在**（应有一批人工标定的已知矛盾），只是本轮没备。状态表自己的定义（L192-193）：`NOT_APPLICABLE` =「结构上不该有分母」，`NOT_MEASURED` =「需要凭据/标注/判官，本轮没做」。空 probes 属后者。P5 数字**不能**充数：`architect.md:14`、`:198` 记留出集候选对 1049 → 判定 30（真矛盾 **0**/实验不可比 2/范围不同 18/互补 5/证据不足 5）；真矛盾 0 不可观测，2/18/5/5 是**非矛盾标签**（只能做 precision），26 对夹具已被 L50-51 排除。
- 后果：该格永远没有数，且 `NOT_APPLICABLE` 会让读者以为「这项不该测」；§21 五个必报指标之一实际未报，却无任何地方登记缺口。
- 修法：① 空 probes 落 `NOT_MEASURED`，note 写「无矛盾标注任务集；真实语料真矛盾 0（P5），夹具按政策排除」；② §1「不做」清单显式加一条；③ 真要测，分母只能来自新标注的探针集，**不能**从 1049/30 推导。

### 3.2 P1（需改后实施）

**P1-01 Baseline 的 `variant` 槽位会留下两行全 `NOT_MEASURED` 的空行**。位置 L211（`variant` 含 `baseline_a/b`）、L226（无录制 → `NOT_MEASURED`）、L279（「没有任何基线数值」）。结构上出现基线行但全格无数值，读者容易读成「基线 0 分」。修法：写明无录制时**不渲染** baseline 行，并在 scorecard 顶部独立段落声明「§20 三向对比本轮未成立」。

**P1-02 `--db` 被当成既有能力，实为本轮新增**。位置 L301（「`--db` 可显式覆盖」）、L232（命令行未列 `--db`）。HEAD `cli.py` 全文无 `--db`，其它子命令一律 `init_db()` 无参；库地址只来自 `config.py:14` 的 `RESEARCHOS_DATABASE_URL`，切换入口只有 `database.py:33` `init_db(url=...)`（同时重绑 `_engine` 与 `_SessionLocal`）。旁证：并行 WIP 的 `cli.py` 已加了 `--db`，但那不是 HEAD 先例。修法：§3 注明新增参数与默认值，开 session 前显式 `init_db(url=...)`；补隔离断言（bench 跑完 `research_os.db` 行数不变）。

**P1-03 local 模式的身份键只有 title 分支**。位置 L139-144（已改对 helper，但未说明 local 的退化）。`make_source_version` 只填 `title/local_path/verified/source_type`（`loader.py:125-131`，调用点 `supervisor.py:495`），**不填 doi/arxiv_id/year**；任务 JSON 的 `arxiv_id` 不进 run。故本地来源键恒为 `title:{normalize_title(title)}|`。按完整三元匹配会系统性漏覆盖。修法：写明 local 只走 title 分支（必要时用 `local_path` 或任务 `key` 显式映射），doi/arxiv 只对 live 有意义。

**P1-04 指纹只能从 `identity_key` 拆，`Claim` 无五维列**。位置 L154-156。`Claim` 只有 `text/claim_type/scope/conditions/status/confidence_label/identity_key`（`models.py:248-260`）；五维在 7 段里（`claims.py:116-126`），dataset/metric 是逗号多值段。写 `claim.dataset` 会 `AttributeError`，或按错段序取到 `task`（P7 审验 P0-01 同一个坑）。修法：写明按段序 0/1/2/3/4 解析、dataset/metric 先 `split(",")`，引用 `claims.py:116-126` 为权威。

**P1-05 memo 路径层级写错**。位置 L237（`<task_id>/<run_id>.md`）。`supervisor.py:784-787` 只写扁平 `<reports_dir>/<run_id>.md`（`:947-949` 同构），不建 per-task 子目录。修法：runner 按任务传 `reports_dir=out/"<task_id>"`（推荐），或改计划为扁平。

**P1-06 `sha256` 钉在派生 txt 上，重预览即假红**。位置 L85-86、L96-97、L296。`data/html/*.txt` 是运行时派生：`supervisor.py:802-812` 先 `fetch_html` 再 `html_to_pages`、`"\n\n"` 拼接写出 txt 并记 `preview_path`。字节依赖缓存 HTML + 解析器实现/参数；`prune_html_cache`（`fetch.py:377-402`）会把 `.html` 与 `.txt` **成对删除**。实测 `aioir_001`（anyir）与 `aioir_002`（weatherprompt）钉的正是 txt 哈希。修法：钉一手产物（PDF 钉 PDF 字节，HTML 钉 `.html`），txt 不钉；若坚持，注明「绑定解析器版本、需重钉」。

**P1-07 `must_match` 的逐字约束尚不可机器复核，且两侧归一化未共用**。位置 L38-39、L107-109、L272-273。`corpus_issues`（`tasks.py:175-187`）只查存在性与哈希，不查短语；语料一致性用例尚不存在。抽样实测：36 条短语在提取文本里**原始文本全部命中**，计划举例的 `reducing model parameters by 84%`、`FLOPs by 80%`、`0.30 dB`、`24.1%` 都能找到——**内容成立，缺代码强制**。量化风险：含 `dB`/`%` 的数值 token 107 个、**换行断开 0 个**（好消息）；但跨行连字符断词 **639 处**、Unicode 连字 163、en/em dash 268；抽 10 条数值句有 1 条跨行，`\n→空格` 仍不恢复，须全量空白折叠。另：AnyIR 内 `1.12dB` 与 `5.16 dB` 空格写法并存。修法：补用例，语料侧读取后走**与 claim 侧同一归一化函数**（含空白全量折叠 + 连字符断词还原）；选词避开单位空格两种写法并存处。

**P1-08 `documents_read` 只判 `local_path` 非空，不验可达；local 下它是「喂入数」**。位置 L167。全库 582 行中非空 **14**、NULL 568、空串 0；14 条**全为相对路径**，其中 **4 条磁盘不可达**（`.tmp_slice/*.html` ×3、`data\pdfs\563c7…pdf` 实际名为 `v1-563c…pdf`，库记录缺 `v1-` 前缀）。实现只判 `bool(local_path)`。修法：计数前 `Path(...).exists()`（相对路径按仓库根解析），不可达单列 note；或改读 `budget.sources_deep_read`；local note 注明「供料语料，非发现广度」。

**P1-09 任务级状态写进指标级枚举**。位置 L194-195，status 挂在 `MetricValue`（L118）。语料缺失/run 未完成是**任务**事件。已有实现已分离两层（`metrics.py:75`、`runner.py:33`），失败时指标字典留空——但计划文本仍混在一个枚举。后果：可能 8 格各盖一个 `CORPUS_MISSING`，或部分 MEASURED/部分 CORPUS_MISSING，让读者以为「只缺了一部分」。修法：写明任务级失败只落任务级与卡片级 status，指标格省略。

**P1-10 验收引用不存在的 `UNKNOWN`，「空值」规则会误伤合法 None**。位置 L270-271。状态表（L118、L187-195）只有 5 值，**无 `UNKNOWN`**；合法 NA/NOT_MEASURED 的 `value` 本就是 `None`。后果：「每格有 status」变成空断言，或按字面把合法 None 判失败。修法：改为「status ∈ 五值枚举且非空；`value is None` 仅允许 NA/NOT_MEASURED」，删 `UNKNOWN` 或补进枚举。

**P1-11 tokens 缺项只藏在指标 note 里，没进「不做」清单**。位置 L169-171；§1 清单 L44-54 未列。§21 L1050-1056 逐条要求 **input tokens / output tokens**。`ResearchBudget` 确无 token 字段（`models.py:312-316`），`openai_compat.py:71` 只回填 `last_cost_usd`。修法：§1「不做」清单显式加「input/output tokens 本轮不报（budget 无字段）」，并注明下一轮补法。

**P1-12 写库用例的 DB 隔离没写进测试清单，有重演 P7 污染的风险**。位置 §3 任务 3（L255）、§6 第 16 条（L325）、L235。`tests/conftest.py:10-14` 的 `db` fixture 是 `:memory:` + `StaticPool`；CLI 写库用例的既有做法是 monkeypatch 到 `tmp_path` 文件库（`test_cli_sources.py:21-26`）或挂 `db`（`test_vertical_slice.py:25`）；默认库 `config.py:14` `./research_os.db`。P7 事故是 14 run / 18 attempts 落进真实库（`architect.md` 2026-11-17 行、交接 §8.5）。§6 十八条**无一提**「测试 DB 指向临时目录」。修法：为 runner 集成与 CLI 用例写明挂 `db` 或 monkeypatch 库 URL 到 `tmp_path`、scorecard 目录同用 `tmp_path`，并加进 §4 验收。

**P1-13 `forbidden_claims` 五个任务各有种子，但零用例；0 claim 时分母 0 仍报 `MEASURED`**。位置 L173-175、§6 全表。实现（`metrics.py:462-471`）在 0 claim 时 `value = violations/max(1,n)` 而 `denominator = 0`，仍标 MEASURED。修法：补 `test_forbidden_claim_flagged`；0 claim 落 NA。

**P1-14 Baseline B / 录制读取 / 无凭据不出数三条分支无测试，「严格 JSON 契约」无断言**。位置 L215-227、L279-280、§6 第 15 条（L324）。§6 只有 A prompt 一条。修法：补 B prompt 结构、录制解析与 `task_id` 不符、无录制 → `NOT_MEASURED` 且无数值，以及 JSON 契约（角色结构 + 必填键）四条断言。

### 3.3 P2（建议）

- **P2-01 `expected_scope_issues` 未进任务 schema**（§22 L1129-1131）。计划对 `scope_issue` 零命中。修法：补字段并在校验规则里约束，或明写「本轮不采集 scope issue」。
- **P2-02 `traceability` 少一跳，空分母规则未写**。§21 L1038-1043 的链是 `conclusion → claim → evidence → source`，计划只实现后三跳（L160-162）。修法：note 注明不含「结论→主张」，或补该跳；写明空 supported 落 NA。
- **P2-03 「≥14 条」低于清单本身**。§4 L269 与 §6 标题都写「≥14」，清单实际 **18** 条。门槛比清单低，删 4 条仍过验收。修法：改「§6 十八条全保留」或 ≥18。
- **P2-04 §6 第 1/2 条边界重叠、第 4/9 条名字近义易混**。`tasks.py:103-105`（required key 越界）与 `:106-112`（fact 的 source_key 越界）是两条不同校验；第 4 条（夹具层语料一致性）与第 9 条（指标分母）层次完全不同。修法：前两条拆成两个校验点并各自断言异常原因；后两条改名区分层次。
- **P2-05 `--task` 与 `--tasks` 同前缀**（L232）。argparse 精确匹配不报错，但 `--tas` 会歧义报错。修法：单跑筛选改名 `--task-id`。
- **P2-06 `task:` / `scorecard:` 是新增输出串**（L239-240）。既有 stdout 只保证 `status: `（`cli.py:66`、`:152`）。修法：用例锁确切拼写，写进 CLI 文档。
- **P2-07 `aioir_005` cf1 的 `must_match` 与陈述不一致**。陈述只提 LPIPS `0.004`，`must_match` 却同时要 `0.002` 与 `0.004`；源句 "reducing LPIPS by 0.19 dB, 0.002, and 0.004"，`0.002` 属另一指标，`0.19 dB` 修饰 LPIPS 本身可疑。修法：逐条核对「陈述 / must_match / 源句」三要素。
- **P2-08 PDF 提取后端须声明**。环境只有 `fitz`（PyMuPDF），`pypdf`/`pdfplumber` 未装。修法：文档注明后端并把依赖写进 dev extras。
- **P2-09 `Evidence.text` 经 `.strip()`**（`models.py:141-146`），偏移基于 strip 后句子。修法：比对前两侧同一归一化，避免外层空白造成边界不等。

---

## 4. 计划中写错的事实

**12:50 改版已修正、不再计入的两处**：① 引文分母 371/371（现为 50/50 + 371 evidence，L135-137、L281-283）；② `resolver._version_key` 用于 SourceVersion（现为 `supervisor._source_identity`，L142-144）。以下为仍在的行。

| # | 计划原文 | 实际 | 证据 |
|---|---|---|---|
| 1 | L125：残片门槛「不含 `Rows =`/行首 `Method`」 | 正则为 `(?:Rows\|Cols)\s*=\|^\s*Method\b`：含 **`Cols`**；`\s*` 允许 `Rows=` 与多空格；`^` **无 `MULTILINE`**，只锚字符串开头，不是每行行首 | `supervisor.py:142`、`:172` |
| 2 | L124-126：major = 数值闸 + 残片闸 | P7 谓词是**四元合取**，另含 `status == SUPPORTED` 与 `identity_key` 非空 | `supervisor.py:169-170` |
| 3 | L124：「文本含 `dB`/`%`」 | 数值正则要求**数字在前**：`\d+(?:\.\d+)?\s*(?:dB\|%)`，裸 `dB`/`%` 不命中 | `supervisor.py:141` |
| 4 | L131：`chunk.text[start:end] == evidence.text` | 偏移是**字符**偏移；按 UTF-8 字节切片 232/371 假红 | 真实库实测 |
| 5 | L139-144：local 来源可走 doi/arxiv/title\|year 完整三元 | local 切片不填 doi/arxiv/year，键恒为 `title:…\|`；任务 JSON 的 `arxiv_id` 不进 run | `loader.py:125-131`；`supervisor.py:495` |
| 6 | L154：按指纹「subject/task/dataset/metric/direction」找对 | `Claim` 无这些列，五维只在 `identity_key` 的 7 段里 | `models.py:248-260`；`claims.py:116-126` |
| 7 | L237：`reports/bench-p8/<task_id>/<run_id>.md` | supervisor 只写扁平 `<reports_dir>/<run_id>.md`，不建 task_id 子目录 | `supervisor.py:784-787` |
| 8 | L301：「`--db` 可显式覆盖」 | HEAD CLI 无 `--db`；库地址只来自 settings/env 与 `init_db(url=...)` | HEAD `cli.py`；`config.py:14`；`database.py:33` |
| 9 | L96：「`data/` 被 `.gitignore` 覆盖」 | 被忽略的是 `data/pdfs/`（L25）与 `data/html/`（L28）；`data/` 根不是忽略模式；且 `git ls-files data` 为空（全部未跟踪） | `.gitignore`；`git ls-files data` |
| 10 | L46 / L244：「读现有 **17** 类对象」 | `tables.py` 共 **16** 个 `Row` 类；持久化领域模型同为 16 | `tables.py:27-274`；`models.py:44-381` |
| 11 | L165：`run.budget`（JSON，`tables.py:184-191`） | `:184` 是 `class RunRow(Base):` 类体起点；budget 列独占 `:191` | `tables.py:184`、`:191` |
| 12 | L199-200：local「任务直接给 `sources`，`run_vertical_slice` 跑完整…」 | 该方法不建 run/question，`run_id` 取不到即 `KeyError` | `supervisor.py:472-476`、`:294` |
| 13 | L225：「与 L3 录制回放同一思路」 | 无可复用的通用「读录制报告」函数，也无 `BaselineReport` 模型；录制回放是异步 `LLMProvider`，按 prompt 哈希 + index 重映射 | `llm/recorded.py:46-86`；`llm/base.py:16-27`；`llm/describer.py:99-100` |

---

## 5. 真实库与真实文件核对表

只读普查（`sqlite3.connect("file:D:/ResearchOS/research_os.db?mode=ro", uri=True)`）。库文件 4 116 480 B，26 个 run。

### 5.1 真实库

| 断言（计划行号） | 实测值 | 是否成立 | 计数口径 |
|---|---|---|---|
| 冒烟样本 claim 组成（L281-283） | claims **48**、SUPPORTED **48**、UNSUPPORTED **0** | 数字成立；但 0 条 UNSUPPORTED 使 `unsupported major` 恒 0 | `claims` 按 `run_id` 分组 `status` |
| `citation_integrity 50/50`（L282） | evidence 行 **371**；`SUPPORTS` 关系 **50**（去重 evidence 同 50）；按关系计 **50/50** | **成立（已修正）** | `evidence`（SV ∈ run）vs `claim_evidence_relations` join `claims.run_id` |
| 「371 条 evidence 全部逐字命中」（L135-137） | 字符切片 **371/371**；字节切片 **139/371** | 字符口径成立；须固定「字符偏移」 | `chunks.text[start:end]` 与 `evidence.text` |
| `unsupported major 0/5`（L283） | major=**5**、UNSUPPORTED=**0** → 0/5 | **同义反复** | 全量 claim 过 major 门槛 |
| 该指标在真实库可判别 | 全库 **20 条 UNSUPPORTED，命中 major 0 条** | **不成立** | 全表扫描 |
| `run_e6c4b65ce27d` 可作替代 | 74 / 64 / **10 UNSUPPORTED**，major=3 → **0/3** | 不成立（分子仍 0） | 同上 |
| `run_4f1d8fe5b2c8` 可作替代 | 49 / 45 / **4 UNSUPPORTED**，major=2 → **0/2** | 不成立（分子仍 0） | 同上 |
| `documents_read` = `local_path` 非空数（L167） | 582 行中非空 **14**、NULL 568；14 条全相对路径，**4 条不可达** | 口径成立但偏乐观 | `source_versions.local_path` + `Path.exists` |
| 本机无模型凭据（L17-18） | 无 `.env`；`config.py:26` 默认 `none` | 成立 | 文件系统 + 配置 |

### 5.2 真实文件（`D:\ResearchOS\data`）

6 个 HTML/txt 对 + 7 个 PDF；计划引用的 **13 个 source 条目全部存在，`sha256` 全部匹配**。

| 论文 | 文件 | 字节 | 形态 | 被任务引用 |
|---|---|---|---|---|
| AnyIR（2504.14249） | `html/v1h-127e9934096c691c.txt` | 114 872 | txt 预览产物 | 是（钉 txt 哈希，见 P1-06） |
| WeatherPrompt（2411.07445） | `html/v1h-783e90937e71b9ac.txt` | 93 856 | txt 预览产物 | 是（同上） |
| UniUIR（2501.12981） | `pdfs/sv_0dc6f4b68fe5.pdf` | **30 425 655**（29.02 MiB） | PDF | 是 |
| SASFormer（2611.00523） | `pdfs/sv_f06d5bbb7e4e.pdf` | 13 994 897（13.35 MiB） | PDF | 是 |
| TransWeather | `pdfs/v1-090e76182503c55a.pdf` | 5 520 551（5.27 MiB） | PDF | 是（4 任务复用） |
| LeRF / MIRNet（2020） | `pdfs/v1-438c5c0e00eaed3f.pdf` | 10 069 708（9.60 MiB） | PDF | 是 |
| （未引用） | `pdfs/v1-563c7ae95b1e3aaa.pdf` | **39 162 196**（37.35 MiB） | PDF | 否 |

**结论**：六篇齐备，不会触发 `CORPUS_MISSING`。L298 的「30 MB PDF」与 UniUIR 量级吻合；但全盘另有 37.35 MiB 未引用大文件，预算应按此上限留余量。PDF 提取只有 `fitz`（PyMuPDF）可用。

### 5.3 `must_match` 与 `sha256` 的假红风险（实测量化）

- **内容层面是好的**：36 条 `must_match` 在对应提取文本里**原始文本全部命中**；含 `dB`/`%` 的数值 token 107 个，**换行断开 0 个**。
- **形态层面有坑**：跨行连字符断词 **639 处**、Unicode 连字 163、en/em dash 268；抽 10 条数值句有 1 条跨行，`\n→空格` 仍不恢复，须全量空白折叠；AnyIR 内 `1.12dB` 与 `5.16 dB` 空格写法并存。
- **钉错对象是真风险**：txt 是派生件（HTML + 解析器两层依赖），`prune-html` 成对删除；钉 txt 哈希等于把解析器版本写进语料身份。
- **目前尚不可机器复核**：`corpus_issues` 只查存在性与哈希，不查短语；语料一致性用例还不存在（P1-07）。

---

## 6. 测试缺口清单

§6 现列 18 条，方向大体对，但**判别力集中在「能不能跑」而非「数对不对」**。

| # | 缺口 | 现状 | 建议补的用例与断言 |
|---|---|---|---|
| 1 | `unsupported_claim_rate` 的红方向 | **零覆盖**（第 5 条只锁门槛、第 6 条只锁退分母；真实语料无样本） | 合成一条含 `dB` 数值的 UNSUPPORTED claim，断言 `1/1` |
| 2 | `citation_integrity` 其余 6 条失败原因 | 仅 covered verified 与 offset mismatch | 无 chunk_id / 未入库 / 跨 version / 无偏移 / 越界 / source 不在 run，各一断言 |
| 3 | `forbidden_claims` | **零覆盖**（五个任务各有种子） | 违禁短语命中 → violations ≥ 1；正常 claim 不计 |
| 4 | `RUN_FAILED` 两条落点 + 任务隔离 | 零覆盖（第 17 条只覆盖 `CORPUS_MISSING`） | run 不存在 / 非 COMPLETED → `RUN_FAILED`；slice 抛异常 → rollback 且其他任务不受影响 |
| 5 | Baseline B / 录制读取 / 无凭据不出数 | 仅 A prompt | B prompt 结构、录制解析与 `task_id` 不符、无录制 → `NOT_MEASURED` 且无数值 |
| 6 | `source_coverage` 的 live 分支 | 第 11 条只锁 local 字符串 | 同一种子跑 local 与 fake-live，断言两格 status **不同**、live `value = covered/required` |
| 7 | rag 对照 | 第 14 条只测 concat | `test_control_rag_topk_quotes_with_source_key` |
| 8 | 写库用例的库隔离 | **零覆盖**（P1-12） | 断言用例不触碰默认库 / `reports/bench/bench.db` 不落仓库 |
| 9 | 各归零分支 | 零覆盖 | 全库 0 claim / 无 facts / 无 probes / 无 supported / 无 forbidden 短语，各落对 status |
| 10 | `tasks.py` 其余校验 | 零覆盖 | 重复 source key / 重复 fact id / 跨文件重复 task id / `question` 过短 / probe 引用未知 key |

**三条变异探针**（L274-278）：

| 探针 | 红点用例 | 唯一红点 | 是否假探针 | 更强写法 |
|---|---|---|---|---|
| 删「来源 verified」检查 | 第 7 条 | 是（其余条不依赖 verified；冒烟 371 条全 verified，删了也不变） | **非天然假，但条件成立**：前提是所种证据除 verified 外其余 5 条件全过；计划未写死夹具 | 种同构证据 A(verified)/B(未 verified)，断言 B 落 failures 且 `reason=="source not verified"`，并断言 `passed/total` 数值 |
| local 的 source coverage 报 100% MEASURED | 第 11 条 | 是 | **半假**：锁的是 `NOT_APPLICABLE` 字符串，不是 mode 分支；写死恒 NA 也能绿 | local/live 双跑，断言两格 status 不同、live `value=covered/required` |
| fact 缺失也算覆盖 | 第 9 条 | 边界不唯一 | **有条件假**：只断言「有输出」会存活；与第 10 条分母断言同构 | 断言 `numerator=0/denominator=1`、`details[0].covered is False`、具体 reason；补「claim 含短语但 UNSUPPORTED」边界 |

**结论**：三条探针里 1 条半假、2 条可杀死性依赖未写死的夹具与数值断言；按 P7 审验的判法属「补断言后才成立」，不能算已锁。

---

## 7. 可以开工的前提条件

按顺序满足。前 5 条是硬门槛：

1. **P0-01 定归属**：`scripts/` 方案，或补一份偏离 ADR-032 的登记（消费方清单、非公开 API 承诺、第二消费者门槛、不走 `scripts/` 的理由）。**未决前停止在 `src/` 继续写代码**。
2. **P0-02 补前置**：§2.3/§2.4 写明每任务先 `create_run(question_text, domain)` 再 `run_vertical_slice(run_id, ...)`；§3 任务表加这一项。
3. **P0-03 改主指标**：major 补 `status == SUPPORTED` 与 `identity_key` 非空；`0/5` 的恒等性写明或移除；补合成红用例并绑变异探针。
4. **P0-04 拆开引文指标**：改名加限定；汇总行并列 status + note；补 `citation_support: NOT_MEASURED` 格；固定字符偏移并补非 ASCII 用例。
5. **P0-05 修 recall 状态**：空 probes 落 `NOT_MEASURED`，并进「不做」清单。

其余一并改（P1）：

6. 基线 variant 不出空行 + scorecard 顶部声明「三向对比未成立」（P1-01）。
7. `--db` 标为新参数 + 库隔离断言（P1-02、P1-12）。
8. local 只走 title 分支（P1-03）；指纹从 `identity_key` 按段序解析（P1-04）。
9. memo 路径按任务传 `reports_dir`，或改计划为扁平（P1-05）。
10. `sha256` 改钉一手产物（P1-06）；`must_match` 校验用例 + 共用归一化（P1-07）。
11. `documents_read` 加存在性校验并标注 local 口径（P1-08）；状态分层写清（P1-09）；删 `UNKNOWN`、收紧「空值」规则（P1-10）。
12. tokens 进「不做」清单（P1-11）；`forbidden_claims` 补用例（P1-13）；Baseline 三条分支补用例（P1-14）。
13. `expected_scope_issues` 补进 schema 或明写不采集（P2-01）。

满足 1-5 后，P8 其余设计（任务格式、五个种子、`local` 运行、对照、CLI、零迁移、`method_acquisition` 的 NA 处理）可在原定边界内落地，不需要扩成「跑 live + 接 LLM」。

---

## 8. 核对方法与残留

- **代码事实**：`supervisor.py` / `memo.py` / `tables.py` / `repositories.py` / `resolver.py` / `normalize.py` / `claims.py` / `models.py` / `loader.py` / `cli.py` / `database.py` / `config.py` / `pyproject.toml` / `.gitignore` 逐处读原文取行号，关键行逐字引用；`scripts/` 与 `src/` 的 import 方向用全仓检索确认。
- **真实库**：15 个只读查询脚本（`mode=ro`），覆盖 per-run claim 状态分布、SUPPORTS 关系计数、字符/字节两种偏移切片比对、major 门槛全表扫描、`local_path` 分布与可达性、`verified` 分布。**未写库、未建 `bench.db`、未跑任何会写库的 CLI**。
- **真实文件**：`data/html` 与 `data/pdfs` 全量盘点 + 13 个被引用文件逐条 `sha256` 比对；`must_match` 36 条逐条检索；换行/连字符/连字/dash 四类形态分别计数；抽 10 条数值句量化跨行与空白折叠后的恢复。
- **上游要求**：§20（`:985-1006`）与 §21（`:1010-1064`）逐条读原文，`Citation correctness` 措辞（`:1016`）由主审复核；§36 五项必报指标（`:1541-1545`）与 §22 任务模板（`:1129-1135`）一并核对。
- **基线**：实跑全量套件 21.00 s，`532 passed / 2 skipped`。
- **变异探针**：**未实际施加**（约束是「不动 `src/`」）。§6 探针结论是推演——基于「哪些断言引用了被变异的那个值」逐条比对。若要实测，应把 `src` 复制到临时目录再变异，由实施前一轮补做。
- **未验证**：① 五个任务在 `local` 下能否全部 `COMPLETED`（未跑 CLI）；② `reports/bench/bench.db` 写入隔离未做双库实测，结论基于 `database.py` 代码阅读；③ PDF 表格内短语（跨栏、上下标、↑/↓/×）提取完整性未逐表核对；④ HTML 重抓后 txt 是否逐字节漂移未做前后哈希实验（结论基于产物依赖分析）；⑤ 18 条用例与 3 条探针未实际施加，只做静态判定。
- **时效**：本报告依据 `12:53:19` 工作区快照与 HEAD `95e83ca`；行号对 `12:50:28` 之后的 336 行计划版本。并行实施的代码未纳入评审。若并行实施已按修改前的计划落地，P0-01/P0-02 会直接对应到已写入的代码，需一并返工。
- 本报告未提交；`src/`、计划文件、`tests/` 均未改动；临时脚本与 pytest 输出落在 `.pytest_tmp_p8review/`（已被 `/.pytest_tmp*/` 忽略）。

---

## 附：作者处置记录（2026-11-17 13:20，非审验原文）

审验结论保持“13:02 打回”不变；以下只记录报告落盘后的返工，避免下一轮把已修项重复列为阻断。

| 审验项 | 处置 |
|---|---|
| P0-01 | ADR-039 已补消费方清单 / 非公开 API 承诺 / 第二消费者门槛 / 不走 `scripts/` 的理由；计划 §1 第 0 条引用 |
| P0-02 | 代码已调 `supervisor.create_run(question_text=task.question, domain=task.domain).id`；计划 §1 第 3 条、§2.4 写明 |
| P0-03 | **部分拒绝**：诊断“0/5 是恒等式”接受；修法“major 加 `status==SUPPORTED`/`identity_key`”拒绝，因分子会结构性恒 0。保留 status-agnostic 门槛，合成 `1/2` 红用例入 §6 第 7 条 |
| P0-04 | `citation_integrity` 已改名 `citation_locatability`；新增 `citation_support: NOT_MEASURED` 独立格；补非 ASCII 字符偏移用例 |
| P0-05 | 空 `contradiction_recall` probes 已改 `NOT_MEASURED`，并入“不做”清单 |
| ③b | 计划与任务 JSON 已补 `expected_scope_issues`；`test_every_task_has_three_facts_and_scope_issues` 锁住 |
| P1-06 | AnyIR/WeatherPrompt 的 `sha256` 已从派生 `.txt` 改钉一手 `.html`，五任务重跑仍 15/15 |
| P1-01 / P1-13 / P1-14 | scorecard 顶部加“三向对比未成立”；补 forbidden、Baseline B、task_id 不符用例 |
| 测试 | 532 → **571 passed / 2 skipped / 573 collected**（benchmark 模块 39 条） |

**仍未完成**：三条变异探针未实际施加；Baseline A/B、citation support、L1–L4、contradiction recall、结论→claim 跳均未测。计划 §9 单列。


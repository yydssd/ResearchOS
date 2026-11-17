# P7 反证搜索 · 交接文档（2026-11-17）

> 面向：接手本分支的新会话。读完这一份应当知道「P7 做到哪、为什么这么切、下一步敲什么命令、该读哪些文件」，
> 不需要回读前序对话。
>
> 权威文档（与本文冲突时以它们为准，并回来改本文）：
> - 计划 `docs/superpowers/plans/2026-11-17-p7-falsification.md`（REVISED 版）
> - 审验 `docs/superpowers/plans/2026-11-17-p7-falsification-review.md`（打回结论 + 4 条 P0 + 6 条前提）
> - 决策 `human_decision.md` 的 **HD-023**
> - 进度 `architect.md` 的阶段表与「维护记录」2026-11-17 行

---

## 0. 一句话状态

**P0–P7 全部 DONE，P8 未开始。** HEAD `cdba1bd`，工作区干净，本地未推送。
本轮实测 **`532 passed, 2 skipped`（534 collected）**，零失败。

P7 的一句话设计：**只产出线索（lead），不产出判定**。verdict 只有 `ALL_KNOWN` / `NEW_SOURCES` 两态，
`leads` 是「某条候选的标题或摘要命中了否定短语」，memo 里固定写明它不是反证。

---

## 1. 接手第一步

```powershell
Set-Location -LiteralPath "D:\ResearchOS"
git log --oneline -3                       # 应为 cdba1bd / cf4edba / 997b79c
git status --short                         # 应为空；只允许 .claude/skills/ 的无害警告
$env:PYTHONPATH="D:\ResearchOS\src"
"D:/Anaconda/envs/reOS/python.exe" -m pytest -o addopts="" -q --basetemp=.pytest_tmp_h3   # 每次换新目录名
```

跑真实反证搜索（会联网，约 30 s，18 次 provider 调用）：

```powershell
$env:RESEARCHOS_DATABASE_URL="sqlite:///D:/ResearchOS/research_os.db"
"D:/Anaconda/envs/reOS/python.exe" -m research_os.cli falsify run_4b2bd0da29b4
"D:/Anaconda/envs/reOS/python.exe" -m research_os.cli report  run_4b2bd0da29b4   # 看 # Falsification 段
```

预期输出：`claims: 3 / attempts: 3 / searches: 18 / leads: 0`。

---

## 2. P7 做了什么

| 层 | 落点 | 职责 |
|---|---|---|
| 数据面 | `domain/enums.py` `FalsificationVerdict`、`EventType.FALSIFICATION_SEARCHED` | 两态判定 + 独立事件 |
| 数据面 | `domain/models.py` `FalsificationAttempt`；`storage/tables.py` `FalsificationAttemptRow`；`storage/repositories.py` `SqlFalsificationAttemptRepository` | 一次反证搜索一行，append-only |
| 生成 | `sources/counter_query.py`（纯函数，不碰 DB / 网络） | 7 段身份键取 subject/dataset，回退链，5 词否定短语表 |
| 编排 | `orchestration/supervisor.py` `run_falsification` + `_falsification_targets` / `_subject_override` / `_lead_of` / `_source_identity` | 选样 → 搜索 → 身份去重 → 剔除已知源 → 落 attempt + 事件，每 claim 一个提交点 |
| 呈现 | `reporting/memo.py` `_render_falsification` | `# Falsification` 段，Uncertainty 之后、Gaps 之前 |
| 入口 | `cli.py` `falsify <run_id> [--max-claims N] [--fixture DIR]` | 子串输出 `attempts: N` |

一次 `falsify` 的完整路径：

1. 读 run、claims、source_versions、method_profiles（全是只读）。
2. 选出 `SUPPORTED` + `identity_key` 非空 + 文本含 `dB`/`%` + 不含表格残片的 claim，按 `id` 升序取前 `max_claims`（默认 3）。
3. 每条 claim 生成 ≤2 条 query（`<subject> negative ablation`、`<subject> fails on <dataset>`）。
4. 每个 provider 每条 query 搜一次（`limit=5`）；`ProviderError` 落 `FAILURE(stage="falsification")` 后继续。
5. 候选按 `doi > arxiv_id > normalize_title|year` 归一身份；**已在 run 的 sources 里的剔除**，剩下的才是 `candidates_seen`。
6. 新候选里命中否定短语的记入 `leads`（带 `matched` 与 `basis`）。
7. 写 attempt + `FALSIFICATION_SEARCHED` 事件，`commit`；继续下一条 claim。

---

## 3. 已定边界（用户已接受，不要重新讨论）

| 项 | 结论 | 理由 |
|---|---|---|
| verdict | **两态** `ALL_KNOWN` / `NEW_SOURCES`，**没有 `SUSPECT`** | 582 条真实标题上所有反证词 0 命中；`degrad` 57% 全是主题词。叫 SUSPECT 会读作「该主张可疑」，系统没有这个判断力 |
| 搜索面 | **只 title/abstract**，不下载全文 | 本机到 arXiv 16–20 KB/s（§9.3），10 MB 一篇约 10 分钟；且摘要层否定短语命中率也只有 4–6% |
| 词表 | `fail to, fails to, does not, cannot, limited by` | `degrad` 一词两用（还是 `claims.py:68` 的方向词）；`limitation` 28% 且多为 "limitations of existing methods" |
| 作用域 | **后置只读**：不改 `run.status` / `current_phase`，不记预算 | 它是对已完成 run 的分析，不是流水线阶段 |
| claim | **不改任何 `Claim.status`**；leads 不进 Evidence | 关键词命中不能成为证据 |
| 已知源剔除 | 复用 `resolver._version_key` 规则（doi > arxiv > title\|year），**不用** `dedupe_candidates` | 后者按 provider 分桶，只服务同次 discovery 内部 |
| 新表 | 由 `create_all` 建，**未登记** `_ADDED_COLUMNS` | 后者只服务既有表的 `ALTER TABLE ADD COLUMN`（`database.py:54-69`） |
| memo 验证 | 走 `research-os report <run_id>`，不指望磁盘 memo 自动刷新 | memo 文件在 run 结束时写一次 |

---

## 4. 实测数字（都是量过的，不是估计）

**语料（真实库只读普查）**

| 项 | 数 |
|---|---|
| `source_versions` 行 / title 非空 | 582 / 582 |
| `source_candidates` title / abstract 非空 | 575 / 214 |
| SUPPORTED 且 `identity_key` 非空 | 334（全库 361 条 claim） |
| 其中 subject 段不可用 | **144**（`self@` 129 / 空 13 / 字面 `"None"` 2） |

**词表命中率**

| 词 | 582 标题 | 214 摘要 |
|---|---|---|
| `negative` / `fails` / `worse` / `not improve` | 0 | 0 |
| `degrad` / `degradation` | 332（57%，全是主题词） | 214（100%） |
| `limitation` | 0 | 60（28%，多为 "limitations of existing methods"） |
| `fail to` | 0 | 8 |
| `does not` | 0 | 13 |
| `limited` | 0 | 10 |

**选样（`run_4b2bd0da29b4`）**：48 条 SUPPORTED → 门槛后 **5 条**（全 `comparative`）→ 取前 3：
`c_f65208b81314`、`c_82f3037dd0c4`、`c_7408b1a59d15`。
旧写法 `order by id limit 3` 会选到 `c_00a5b78822eb` / `c_04de28de7c53` / `c_0a66c8653690`——三条 LaTeX 表格行。

**真实一次 `falsify`**：`claims 3 / attempts 3 / searches 18（3 × 2 queries × 3 providers）/ leads 0`。
实际 query：`lp-kpn negative ablation`、`lp-kpn fails on dnd`、`CBDNet negative ablation`、`CBDNet fails on dnd`、
`mirnet negative ablation`、`mirnet fails on lol`。

**`leads 0` 是常态**：不是失败，是本领域语料里就没有标题级反证词。

---

## 5. 需要阅读的文件

### 5.1 必读（四个，按顺序）

| # | 文件 | 读什么 | 为什么 |
|---|---|---|---|
| 1 | `docs/superpowers/plans/2026-11-17-p7-falsification.md` | **全篇**（约 150 行） | 机制的唯一权威描述：7 段索引、回退链、门槛、词表、run 作用域、验收表 |
| 2 | `docs/superpowers/plans/2026-11-17-p7-falsification-review.md` | §3.1 四条 P0、§6 测试缺口、§7 六条前提 | 解释「为什么现在的写法长这样」；旧版计划 `997b79c` 已被它推翻 |
| 3 | `human_decision.md` 的 **HD-023** | 全节 | 用户已拍板的边界（两态、只线索、后置只读） |
| 4 | `architect.md` | 「当前状态」+ 阶段表 + 「维护记录」2026-11-17 行 | 全局进度、限制编号、本轮到哪一步 |

### 5.2 按需（改某一块时再读）

| 要改什么 | 读哪里 |
|---|---|
| 身份键 7 段的真实定义 | `src/research_os/research/claims.py:107-126`（`key()`），`:237-243`（`self@` 改写），`:68`（方向词表，注意 `degrad` 已被占用） |
| 已知源剔除 / 版本身份 | `src/research_os/sources/resolver.py:141-147`（`_version_key`）、`sources/normalize.py:71-82`（`normalize_title`） |
| provider 能力边界（谁能给 abstract） | `src/research_os/sources/providers.py:97`（arXiv 填）、`:311-314`（OpenAlex `_SELECT` 无 abstract）、`:331-361`（`FixtureProvider` 忽略 query、回放整个目录） |
| memo 段序 | `src/research_os/reporting/memo.py` `_render_falsification` 附近，以及 `Uncertainty`/`Gaps` 两段 |
| 新表与迁移的区别 | `src/research_os/storage/database.py:48-69`（`create_all` vs `_ADDED_COLUMNS`）、`tests/unit/test_database.py:53-124`（迁移断言） |
| 上游计划 | `ResearchOS-Implementation-Plan.md` §19（Phase 7，行 955-982）、§21（指标，1010+） |
| preview 层（P7 不做全文，但相关） | `docs/evaluation/2026-11-16-preview-large-scale.md` §6（残留清单） |

### 5.3 不要读 / 已作废

- `997b79c` 那一版计划：**已被 `cf4edba` 整篇覆盖**，里面写错了段序与选样。
- 作废数字：`1063 条 / 111 门槛 / 64.3%`、`15/5/0`、`50% / kappa 0.20`、`19/20+20/20`——不要在验收里引用。
- 审验报告里「只在标题上 `degrad` 有 57% 命中」这句话是对的，但**摘要层也一样没有可用反证词**（本轮补测：`does not` 13/214、`fail to` 8/214）——不要再往摘要层找更强的判定。

---

## 6. 代码地图（改哪儿、别改哪儿）

```
src/research_os/
├── sources/counter_query.py      ← 新：身份键 → query（纯函数，最容易加用例的地方）
├── orchestration/supervisor.py   ← run_falsification 在文末；辅助函数 _falsification_targets / _subject_override / _lead_of / _source_identity 在类前
├── reporting/memo.py             ← _render_falsification；段序插在 Uncertainty 与 Gaps 之间
├── cli.py                        ← _cmd_falsify + argparse 子命令
├── domain/{enums,models}.py      ← FalsificationVerdict / EventType / FalsificationAttempt
└── storage/{tables,repositories}.py ← FalsificationAttemptRow / SqlFalsificationAttemptRepository
tests/
├── unit/test_falsification.py    ← 14 条
└── fixtures/falsification/{all_known,leads}/candidates.json ← 两个种子（ALL_KNOWN / lead）
```

**别顺手改**：`_buckets` 加 `.lower()`（ADR-021）、`claims.py:180` 的整体覆盖、`SqlEventRepository.list_by_run` 排序、
判定门槛、`build_queries`、`_deep_read_order`、P5 的 `ContradictionAssessment`。

**新增测试必须挂 `db` fixture**：不挂会写进真实 `D:\ResearchOS\research_os.db`（本轮踩过，见 §8 第 5 条）。

---

## 7. 环境坑

- 仓库 `D:\ResearchOS`，**不在** workspace 目录里；`master` 本地未推送。
- shell 只有 **PowerShell 7**（Bash 工具禁用）；`cd /d/...` 这类 bash 写法会直接报错。
- 解释器 `D:/Anaconda/envs/reOS/python.exe`；必须 `$env:PYTHONPATH="D:\ResearchOS\src"`。
- pytest 必须 `-o addopts="" -q --basetemp=.pytest_tmp_<每次新名>`：`addopts` 会吞掉汇总行；**复用 basetemp 会出假故障**。
- git 不在 PATH：`& "C:\Users\11453\scoop\shims\git.exe" -C "D:\ResearchOS" ...`；恒有 `.claude/skills/` 的无害警告。
- PowerShell 写多行 Python 用 `@'...'@` here-string + `[IO.File]::WriteAllText(..., (New-Object Text.UTF8Encoding $false))`，再执行；`-c` 内联多行易被引号打断。
- 真实库只读普查：`sqlite3.connect("file:D:/ResearchOS/research_os.db?mode=ro", uri=True)`。

---

## 8. 已知限制与残留（不要美化成「已覆盖」）

1. **`self@` 回退只能取句内第一个方法名样 token**。`c_82f3037dd0c4` 因此取到 baseline **`CBDNet`** 而不是本文方法——句内分不清「我们」与「对比对象」。下一次改进应走 `method_profiles.name`（该 run 为 NULL，所以第一级至今没真正供过货）。
2. **`leads 0`**：本领域 title/abstract 没有反证词，这是语料事实，不是搜索失败。
3. **只有 arXiv 稳定给 abstract**（OpenAlex `_SELECT` 无该列、Crossref 常空），所以 `basis` 可能是 `title` 而非 `title+abstract`。
4. **OpenAlex 会 429**：首轮真跑有一次 `openalex falsification search failed … 429`，`searches` 因此是 17 而不是 18；失败已落 `FAILURE(stage="falsification")`，不影响 attempt。
5. **本轮的事故（已修）**：新用例最初没挂 `db` fixture，14 个测试 run / 18 条 attempts 写进真实库。已先备份（`C:\Users\11453\AppData\Local\Temp\research_os.db.bak-20261117-p7test`）再按 attempts 反查删干净，全部用例补 `db`。**任何写库的用例都要挂 `db`**。
6. **memo 不自己刷新**：`falsify` 之后要看新段必须 `report <run_id>`，磁盘上的 `<run_id>.md` 保持 run 结束那版。
7. **P7 与 P8 指标无关**：`unsupported claim rate` 只读 `Claim.status`，`contradiction recall` 读 P5——P7 的新表没有指标读点。

---

## 9. 未决与下一步

- **HD-021 仍 PROPOSED**（`_deep_read_order` 的 `year` 升序 = 最老优先，等用户给「降序」或「保持升序」）。
- **HD-022-B 三处残留**（已记档未处理）：下载成功→解析成功之间的未捕获异常仍整轮回滚；半完成轮的 `SOURCE_FETCHED` 计入 read；memo 文件先于提交落盘。
- **下一步 P8 Evaluation**（`ResearchOS-Implementation-Plan.md` §20/§21）：Baseline A/B 与五项指标 + 成本。开工前先读 §21 的指标定义，再决定要不要复用 P7 的 run 作为对照样本。
- 若要继续增强反证能力，优先方向是**先把 `method_profiles.name` 填上**（L3 已有能力，见 `docs/handover/2026-11-15-method-acquisition-handover.md` §14），而不是扩大词表。

---

## 10. 交接自检清单

- [ ] `git status --short` 为空
- [ ] 全量套件 `532 passed / 2 skipped`
- [ ] `falsify run_4b2bd0da29b4` 输出 `attempts: 3 / leads: 0`
- [ ] `report run_4b2bd0da29b4` 能看到 `# Falsification` 段
- [ ] 真实库 `falsification_attempts` 只有该 run 的 3 行（`select count(*)`）
- [ ] 读完了 §5.1 的四份文件

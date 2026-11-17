# P7 Falsification：反证搜索（计划，按审验重写）

- **日期**：2026-11-17
- **分支**：`master`
- **前置**：`ResearchOS-Implementation-Plan.md` §19；`docs/superpowers/plans/2026-11-17-p7-falsification-review.md`（结论 **打回，改完再开工**，4 条 P0 / 7 条 P1）
- **状态**：**REVISED**（本文件已按审验 §7 的 6 条前提重写；旧版 `997b79c` 作废）
- **基线**：`518 passed / 2 skipped / 520 collected`

---

## 0. 这份计划要解决什么

P7 的目标是「尝试推翻，而不是再找支持文献」。但**本领域语料里没有可用的标题级反证词**——这是本轮实测，不是猜测：

| 层 | 语料量 | 结果 |
|---|---|---|
| `source_versions.title` | 582 条 | `negative`/`fail`/`worse`/`limitation`/`not improve`/`without`/`revisited` **各 0 命中**；`degrad` 332 条（57%）且全是「degradation-aware」主题词 |
| `source_candidates.abstract` | 214 条有摘要 | `degradation` 214/214；`however` 96；`limitation` 60（多为 "limitations of existing methods"）；`does not` 13；`fail to` 8；`cannot`？未测（保守不纳入） |

结论：**P7 只能产出「线索（lead）」，不能产出判定**。verdict 退到两态 + 一组带命中词的线索，memo 明写「关键词命中不等于反证，需读原文」。

与 P8 的关系也要修正（审验 P2-01）：P8 的 primary metric（`unsupported claim rate`）只读 `Claim.status`，`contradiction recall` 读 P5 产物——**两者都不读本阶段的新表**；P7 对 P8 的意义是 §20 的流水线对比里需要这一阶段存在，不是指标依赖。

链路预算：本机到 `arxiv.org` **16–20 KB/s**（§9.3；21.7 KB/s 见 §9.6），所以**不下载全文**，只做候选元数据（title/abstract）级搜索。

---

## 1. 范围

**做**：

1. 数据面：`FalsificationAttempt`（run_id / claim_id / query / verdict / candidates_seen / leads）+ 新表 + repo + 事件 `FALSIFICATION_SEARCHED`。
   - **新表由 `create_all` 建，不登记 `_ADDED_COLUMNS`**（后者只服务既有表的 `ALTER TABLE ADD COLUMN`，`database.py:54-69`）。
2. `sources/counter_query.py`：从 `identity_key` 的 **7 段索引**取 subject/dataset，生成 ≤2 条 counter-query；subject 为自指/空时走回退链。纯函数、无网络。
3. `supervisor.run_falsification(run_id, ...)`：选样（SUPPORTED + identity_key 非空 + 文本门槛）→ 搜索 → 身份去重 → 剔除已知 sources（`_version_key`）→ 落 attempt + 事件；每条 claim 一个提交点。
4. memo：`# Falsification` 段（Uncertainty 之后、Gaps 之前），措辞降级为「线索」。
5. CLI：`falsify <run_id> [--max-claims 3] [--fixture DIR]`；**后置只读分析**，不改 `run.status`/`current_phase`。
6. 测试：12 条（见 §4），含三条唯一红用例绑三条变异探针。

**不做**：

- 不下载 PDF、不抽 chunks、不产生 claims。
- **不改任何 `Claim.status`**；`LEAD` 只是「有一篇候选命中否定短语」。
- 不做 LLM 判定；不做标题级 `degrad` 判定（实测 57% 误报）。
- 不动 `build_queries`、`_deep_read_order`、P5 的 `ContradictionAssessment`。

---

## 2. 设计

### 2.1 `FalsificationAttempt`

```python
class FalsificationAttempt(BaseModel):
    id: str
    run_id: str
    claim_id: str
    query: str
    verdict: FalsificationVerdict      # ALL_KNOWN | NEW_SOURCES
    candidates_seen: int               # 身份去重、剔除已知后的新候选数
    leads: list[dict]                  # [{"title", "url", "matched": ["fail to"], "basis": "abstract"}]
```

- `ALL_KNOWN`：搜回来的候选全部已在 `source_versions` 里。
- `NEW_SOURCES`：至少一个候选不在已知 sources（`candidates_seen > 0`）；`leads` 只收其中命中否定短语的。
- **为什么没有 `SUSPECT`**：审验 P1-07 + 本轮实测（标题 0 命中、摘要强否定 4–6%）——`SUSPECT` 会读作「该主张可疑」，而系统并不具备这个判断力。

### 2.2 `counter_queries(claim, *, subject_override=None, limit=2)`

**段序以 `ClaimIdentity.key()` 为准**（`research/claims.py:107-126`，7 段）：
`0=subject`｜`1=task`｜`2=dataset`（逗号 join）｜`3=metric`（逗号 join）｜`4=direction`｜`5=conditions`｜`6=value_bucket`。

- subject 不可用谓词：`== "" or == "None" or startswith("self@")`（真实库 334 条 SUPPORTED 里 144 条命中：129 `self@` / 13 空 / 2 `"None"`；`"unknown"` 从未出现）。
- 回退链（由 supervisor 解析后传入 `subject_override`，纯函数不碰 DB）：
  `method_profiles.name` → `claim.text` 的方法名样 token（大写/连字符/数字，跳过动词与停用词）→ `source_versions.title` 的前 5 词。
  **为什么标题排最后**：真跑一次后，`self@sv_c37f54b95bc2` 的标题是
  `Learning Enriched Features for Real Image Restoration…`，清洗后成了
  `"Learning Enriched Features for Real negative ablation"`——搜的是标题碎片，不是方法。
  **注意**：验收 run 的 `method_profile.name` 为 NULL，所以第一级落空，实际由第二级供货。
- dataset 取 `parts[2].split(",")[0]`（搜 `dnd,sidd` 无意义，只取第一个）。
- 输出（≤2 条，去重）：
  1. `"<subject> negative ablation"`
  2. `"<subject> fails on <dataset>"`，无 dataset 时 `"<subject> limitations"`

**该 run 的期望值**（验收 4 逐字对照）：

| claim | identity_key 段 0 / 2 | 期望 query |
|---|---|---|
| `c_f65208b81314` | `vdn` / `dnd,sidd` | `vdn negative ablation`、`vdn fails on dnd` |
| `c_82f3037dd0c4` | `self@sv_c37f54b95bc2` / `dnd` | 回退到 `claim.text` → `CBDNet`（**该 token 是 baseline，不是本文方法**：句内回退只能取第一个方法名样 token，记档为已知局限） |
| `c_7408b1a59d15` | `lp-kpn` / `dnd,sidd` | `lp-kpn negative ablation`、`lp-kpn fails on dnd` |

### 2.3 选样与判定

**选样门槛**（审验 P0-03，实测该 run 48 → 5 条）：

1. `status == SUPPORTED`
2. `identity_key` 非空
3. `claim.text` 命中 `\d+(\.\d+)?\s*(?:dB|%)`（有真实数值）
4. `claim.text` 不命中表格残片 `(?:Rows|Cols)\s*=|^\s*Method\b`

排序：`claim.id` 升序，取前 `max_claims`（默认 3）。在该 run 上应选中：`c_f65208b81314`、`c_82f3037dd0c4`、`c_7408b1a59d15`（**这 3 个 id 写进验收期望**）。

**已知源剔除**：复用 `resolver._version_key`（`doi:` > `arxiv:` > `title:{normalize_title}|{year}`），对每条候选与 run 内所有 `source_versions` 比对。**不**用 `dedupe_candidates`（它按 provider 分桶，只用于同次 discovery 内）。

**否定短语表**（只扫候选的 title + abstract，命中即 `leads`）：

```python
NEGATIVE_PHRASES = ("fail to", "fails to", "does not", "cannot", "limited by")
```

- **删 `degrad`**：582 条标题里 57% 命中，且它是本仓库 `claims.py:68` 的「方向=下降」判定词，一词两用。
- `limitation` 不收：摘要 28% 命中，多为 "limitations of existing methods"。
- `basis` 标注实际命中字段：`"title"` / `"abstract"` / `"title+abstract"`。

**搜索参数**：每 claim 至多 2 条 query，每条 `limit=5`；`ProviderError` → 落 `FAILURE(stage=falsification)` 并继续下一条 claim。

**run 作用域**：`falsify` 是**后置只读分析**——不新建 run、不改 `run.status`/`current_phase`，只写 `falsification_attempts` 与新事件。

### 2.4 memo

插在 `# Uncertainty` 之后、`# Candidate Research Gaps` 之前（`memo.py:638-647`）。无 attempt 时写 `Falsification was not run for this run.`，不留空段。

```markdown
# Falsification

Searched for counter-evidence to 3 of 5 supported claim(s) (title/abstract level, 6 searches).
- <claim text> — 2 search(es), 3 new candidate(s), 1 lead(s)
  - [<title>](<url>) — matched: fail to (abstract)
- <claim text> — 2 search(es), no new source
Leads are keyword matches, not verdicts: read the paper before calling a claim refuted.
```

### 2.5 CLI

```
research-os falsify <run_id> [--max-claims 3] [--fixture DIR]
```

与 `_cmd_discover` 同模式（`build_providers(["fixture"], fixture_dir=...)`）；输出稳定子串 `attempts: N`（仓库 CLI 用例惯例是子串断言，条数走 repo）。

---

## 3. 任务分解

| # | 任务 | 文件 |
|---|---|---|
| 1 | 数据面（模型/枚举/表/仓库） | `domain/models.py`、`domain/enums.py`、`storage/tables.py`、`storage/repositories.py` |
| 2 | counter-query（7 段解析 + 回退 + 词表） | `sources/counter_query.py` |
| 3 | 编排（选样/搜索/去重/剔除/落库） | `orchestration/supervisor.py` |
| 4 | memo 段 | `reporting/memo.py` |
| 5 | CLI 子命令 | `cli.py` |
| 6 | 测试（12 条）+ 两个 fixture 种子 | `tests/unit/*`、`tests/fixtures/falsification/candidates.json` |

---

## 4. 验收

1. 全量套件零失败，新增 **14 条**用例（下表）。
2. fixture 上：3 条 claim → 6 次搜索、attempt 3 条、`# Falsification` 段出现且带链接（**需要先补两个种子**：一条标题含 `fail to` 的新候选 → 触发 `leads`；一条与候选同 `doi` 的 `source_version` → 触发 `ALL_KNOWN`）。
3. **三条变异探针各绑一条唯一红用例**：
   - 删「已知源剔除」→ `test_falsification_all_known`
   - 去掉 `SUPPORTED` 过滤 → `test_falsification_skips_non_supported`
   - `leads` 恒空 → `test_falsification_lead_distinction`
4. 真实 run：`run_4b2bd0da29b4`（48 条 SUPPORTED，门槛后 5 条取前 3），`falsify` 后
   attempt 3 条、**18 次 provider 调用**（3 claims × 2 queries × 3 providers；旧稿写 6 是按单 provider 算的）、
   `leads 0`（本领域实测无标题级反证词）。实测 query：`lp-kpn …` / `CBDNet …`（回退产物）/ `mirnet …`。
   memo 用 `research-os report <run_id>` 验证（**不指望磁盘 memo 刷新**）。
5. `human_decision.md` 新增 **HD-023**；`architect.md` 阶段表 P7 行 + 维护记录。

### 测试清单（审验 §6 的 12 条）

| # | 用例 | 锁住什么 |
|---|---|---|
| 1 | `test_counter_query_uses_seven_segments` | 段序 0/2 取值（不是第 2 段当 dataset） |
| 2 | `test_counter_query_self_prefix_falls_back` | `self@sv_x` / `"None"` 不得产出 `"self@sv_x negative ablation"` |
| 3 | `test_counter_query_takes_first_dataset` | `dnd,sidd` → `dnd` |
| 4 | `test_falsification_skips_non_supported` | 变异 2 的红点 |
| 5 | `test_falsification_skips_table_fragments` | 真实 `c_00a5b78822eb` 文本不被选中 |
| 6 | `test_falsification_respects_max_claims` | 截断 |
| 7 | `test_falsification_all_known` | 变异 1 的红点 |
| 8 | `test_falsification_lead_distinction` | 变异 3 的红点；`leads[0]["matched"]` 含实际词 |
| 9 | `test_falsification_skips_blank_identity` | SUPPORTED 但 `identity_key` 空 → 无 attempt |
| 10 | `test_falsification_provider_failure_logs_event` | `FAILURE(stage="falsification")` + 下一条仍落 attempt |
| 11 | `test_falsification_commits_per_claim` | 独立连接可查（沿用 `test_live_commits.py` 手法） |
| 12 | `test_memo_falsification_section` | 有 attempt 渲染段 + 无 attempt 写 not run |
| 13 | `test_counter_query_prefers_claim_text_over_title` | 标题碎片不得当方法名（真跑发现） |
| 14 | `test_falsify_cli_reports_attempts` | CLI 子串 `attempts: 1` + repo 计数 |

---

## 5. 风险与回退

| 风险 | 处理 |
|---|---|
| `leads` 误报 | 只叫 lead + 落 `matched`/`basis` 原文；memo 固定一句「需读原文」；不改 claim.status |
| 摘要覆盖不全（OpenAlex 无 abstract） | `basis` 标注；只有 title 命中时也收，但 memo 显示 `basis: title` |
| 搜索配额 | 3 claims × 2 queries × limit 5；arXiv 3 s 间隔 ≈ 18–30 s；不新增 provider |
| 身份去重误判 | 复用 `_version_key` 与 `normalize_title`，不新增启发式 |
| 回退 | 删 `falsify` 子命令 + memo 段 + supervisor 方法；新表保留不影响既有流程（无读点） |

## 6. 预算

- 离线验收：0 网络请求。
- 真实验收：6 次 provider 调用（arXiv 侧约 18–30 s），不下载全文。

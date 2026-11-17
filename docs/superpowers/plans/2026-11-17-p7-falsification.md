# P7 Falsification：反证搜索（计划）

- **日期**：2026-11-17
- **分支**：`master`
- **前置**：`ResearchOS-Implementation-Plan.md` §19（Phase 7）；`architect.md` 阶段表（P0–P6 DONE、P7/P8 TO DO）；`docs/evaluation/2026-11-16-p2-live-run.md` §9；`sources/query.py` 的 docstring 已把 query rewriting 显式留给本阶段
- **状态**：**PLANNED**（未开工）
- **基线**：`02f3592`；全量 **518 passed / 2 skipped**

---

## 0. 这份计划要解决什么

计划把 P7 写成一句话：**「目标是尝试推翻，而不是再找支持文献」**。当前系统能产出 claims，但没有任何机制去问「它可能是错的吗」：

| 现状 | 缺口 |
|---|---|
| claims 落库，带 `identity_key` / `scope` / `status` | 没有「针对某条主张的反证尝试」记录 |
| `build_queries` 只从 question 抽关键词，且 docstring 明说改写留给 P7 | 没有从 **claim** 出发的 counter-query |
| memo 有 `# Uncertainty` 段但只列 unsupported | 没有「我们试过推翻哪些主张、找到了什么」 |
| 已有 providers + `_alternate_urls` + 失败分类 | 没有反证专用路径 |

**为什么现在做**：P0–P6 全 DONE，P7/P8 是计划里仅剩的两个阶段；P7 不依赖 P8，且它是 P8 评估里「unsupported claim rate」的前提——没有反证尝试，「未被推翻」与「没试过」无法区分。

**这一版要守住的边界**：本机到 arXiv 只有 16–21 KB/s（§9.3），所以 P7 **不下载全文**，只做标题/摘要级的搜索与线索标记；**不自动把任何 claim 判成 REJECTED**——那需要读全文与人工核对。

---

## 1. 范围

**做**：

1. 数据面：`FalsificationAttempt`（run_id / claim_id / query / 候选数 / suspect 标题与 URL / verdict）+ 表 + repo + 事件 `FALSIFICATION_SEARCHED`。
2. `sources/counter_query.py`：从 claim 的 `identity_key` 的 method 段生成确定性 counter-queries（≤2 条/claim），无 method 时退回 claim 文本的关键词，**不做 LLM 改写**。
3. `supervisor.run_falsification(run_id, ...)`：取「重要主张」（`status == SUPPORTED` 且 `identity_key` 非空），上限 `max_claims=3`；逐条搜索、剔除已在 `source_versions` 里的同一身份、按关键词标 `SUSPECT`，落 attempt + 事件。
4. memo：新增 `# Falsification` 段（有 attempt 时渲染；无则明确写 not run），并在 `# Uncertainty` 段加一句指向它。
5. CLI：新子命令 `falsify <run_id>`（**不**挂到 `run` 上，避免每次 live 多花 6+ 次请求）。
6. 测试：`test_counter_query.py`、`test_falsification.py`、memo 断言、CLI 一条。

**不做**（明确排除）：

- **不下载 PDF、不抽 chunks、不产生 claims**：P7 只查标题/摘要，动机是链路预算（§9.3）与「反证也要可追溯」。
- **不改任何 `Claim.status`**：`SUSPECT` 只是「有一篇候选需要人看」，不是「被推翻」。判定词写作 `suspect`，不写 `refuted`。
- **不做 LLM 判定**：关键词命中只做**线索筛选**（`negative` / `fail` / `worse` / `degrad` / `limitation` / `not improve`），命中的原始标题与 URL 原样落库，供人核对。
- 不扩 provider、不动 arXiv 3 s 间隔、不碰 P8 的 baseline/指标。
- 不改 `build_queries`（discovery 用的那条路径）与 `_deep_read_order`。

---

## 2. 设计

### 2.1 `FalsificationAttempt`

```python
class FalsificationAttempt(BaseModel):
    id: str
    run_id: str
    claim_id: str
    query: str
    verdict: FalsificationVerdict      # NO_EVIDENCE | SUSPECT | ALL_KNOWN
    candidates_seen: int
    suspect_sources: list[dict]        # [{"title": ..., "url": ..., "matched": ["fail", ...]}]
```

- `ALL_KNOWN`：搜回来的候选全部已在 `source_versions` 里（说明这次搜索没有带来新信息）。
- `SUSPECT`：至少一个候选命中反证词且不在已知 sources。
- `NO_EVIDENCE`：搜到了新候选但无一命中。
- 表 + `_ADDED_COLUMNS` + repo `create`/`list_by_run`；事件 payload 只放 `claim_id` / `query` / `verdict` / `candidates_seen`（不复制 suspect 列表，避免事件表膨胀）。

### 2.2 `counter_queries(claim, limit=2)`

`identity_key` 的形态由 P4 定义（`<method>|<dataset>|<metric>|<value>|<direction>|…`）。取第一段 method：

- method 可用（非 `unknown`/空）：
  1. `"<method> negative ablation"`
  2. `"<method> fails on <dataset>"`（dataset 段可用时），否则 `"<method> limitations"`
- method 不可用：从 `claim.text` 抽关键词（复用 `extract_keyterms`）+ `"negative result"`，只出 1 条。
- 去重、按 `limit` 截断；**纯函数**，无网络。

### 2.3 `run_falsification`

- 选择：`status == SUPPORTED` 且 `identity_key` 非空的 claims，按 `id` 排序取前 `max_claims`（默认 3）。**为什么不是全部**：每条约 2 次请求，arXiv 3 s 间隔下 3 条 ≈ 20 s；上限让它可控且可测。
- 每条 claim：`counter_queries` → 逐条 `provider.search(query, limit=5)` → 身份去重（`doi`/`arxiv_id`/标题小写）→ 剔除已知 sources → 关键词标记 → 落 attempt。
- `ProviderError` 记为一条 `FAILURE(stage=falsification)` 事件，继续下一条 claim（与 discovery 的失败语义一致：一次失败不吞整轮）。
- 不 commit 到循环外：每条 claim 一个提交点（沿用 HD-022-B 的「中断仍可查」）。

### 2.4 memo 段

```markdown
# Falsification

Attempted to disprove 3 of 12 supported claim(s), 6 search(es).
- <claim text> — 2 search(es), 1 suspect source(s)
  - [<title>](<url>) — matched: fail, limitation
- <claim text> — 2 search(es), no new source
```

- 无 attempt：`Falsification was not run for this run.`（**不**留空段）
- `# Uncertainty` 末尾加 `See # Falsification for what was attempted.`

### 2.5 CLI

```
research-os falsify <run_id> [--max-claims 3] [--fixture DIR]
```

`--fixture` 复用 `FixtureProvider`，让验收不依赖网络。

---

## 3. 任务分解

| # | 任务 | 文件 | 测试 |
|---|---|---|---|
| 1 | 数据面 | `domain/models.py`、`domain/enums.py`（`FalsificationVerdict`、`EventType.FALSIFICATION_SEARCHED`）、`storage/tables.py`、`storage/database.py`、`storage/repositories.py` | `test_repositories`（往返 + `_ADDED_COLUMNS`） |
| 2 | counter-query | `sources/counter_query.py` | `test_counter_query.py`（4 条：identity_key 解析、无 method 退回、dataset 缺失、limit/去重） |
| 3 | 编排 | `orchestration/supervisor.py`（`run_falsification`） | `test_falsification.py`（3 条：attempt 落库 + 事件、已知源剔除、provider 失败不影响下一条） |
| 4 | memo | `reporting/memo.py`（`_render_falsification`） | `test_memo_falsification.py`（2 条：有/无 attempt 两种文本） |
| 5 | CLI | `cli.py`（`falsify` 子命令） | `test_falsification.py` 末条（capsys 断言行数） |

---

## 4. 验收

1. 全量套件（基线 518 passed / 2 skipped）**零失败**，新增 ≥10 条用例。
2. fixture 上跑 `falsify`：3 条 claim → attempt 行数 = 3、事件 3 条、memo `# Falsification` 段出现且带链接。
3. **变异探针**至少 3 条：删「已知源剔除」→ 用例红；把 `SUPPORTED` 过滤去掉 → 用例红；把 verdict 恒设 `NO_EVIDENCE` → 用例红。
4. 真实 run 一次（复用 `run_4b2bd0da29b4` 的 claims，只搜索不下载）：记录候选数、suspect 数、耗时；若 arXiv 握手失败，按既有 `FAILURE` 语义记录并如实写进报告。
5. `human_decision.md` 新增 **HD-023（P7 反证搜索）**，`architect.md` 阶段表 P7 行改状态、维护记录加一行。

## 5. 风险与回退

| 风险 | 处理 |
|---|---|
| 关键词误报「疑似反证」 | 措辞固定为 suspect + 原始标题/URL；不改 claim.status；memo 明确「needs human check」 |
| 搜索配额/时间 | 每条 claim ≤2 query、≤3 claims；arXiv 3 s 间隔沿用；不新增 provider |
| 候选身份去重误判（同名不同作） | 与 P4 同规则（标题小写 + DOI/arXiv id 优先），不新增启发式 |
| 表迁移 | 新表 `falsification_attempts` + 新列走 `_ADDED_COLUMNS`；不动既有表结构 |
| 回退 | 删 `falsify` 子命令 + memo 段 + supervisor 方法即可；数据面保留不读不影响既有流程 |

## 6. 预算

- fixture 验收：0 网络请求。
- 真实验收：3 claims × 2 queries = 6 次 provider 调用（arXiv 侧受 3 s 间隔约束，约 18–30 s），不下载全文。

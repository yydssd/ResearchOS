# HD-021 / HD-022：选文方向与下载预算（计划）

- **日期**：2026-11-16
- **分支**：`master`
- **前置**：`docs/evaluation/2026-11-16-p2-live-run.md` §9（最小验证集）、`human_decision.md` HD-021 / HD-022
- **审验**：`docs/superpowers/plans/2026-11-16-hd021-hd022-review.md`（结论「有条件通过」，建议只批 HD-022-B）
- **状态**：
  - **HD-022-B：DONE**（2026-11-16，提交前基线 489 passed / 2 skipped / 491 collected；含 2 条新用例，均做过变异探针）
  - **HD-022-A：DONE**（2026-11-16，`fetch.py` 流式 + 速率主闸门 + 时长兜底 + 域名回退；用例 12→18 条，测试 489→**495 passed / 2 skipped / 497 collected**；镜像实测无收益，见 §3 落地结果）
  - **HD-021：PLANNED**（等方向拍板；本计划已按审验修正 P1-02/03/04/05）
- **基线**：`be45d07` + HD-022-B 落地

---

## 0. 这份计划要解决什么

最小验证集把三件事分开了：排序是确定的（同集合两次 `discover` 54 篇全同、第 1 名一致）；跨 run 第 1 名会变，但根因是「召回波动 + `year` 升序」；`--max-sources 3` 在本机链路上做不出来，而量出来的原因是 **16 KB/s**，不是 bug。

| 编号 | 问题 | 一句话 | 状态 |
|---|---|---|---|
| HD-021 | `_deep_read_order` 的 `year` 是升序 | 系统性优先读**最老**的论文；方向从未被讨论（HD-019 只定了键的位置顺序） | PLANNED |
| HD-022-A | 下载没有总时长/最低速率闸门 | 16 KB/s 的滴流能合法跑 10 分钟 | **DONE** |
| HD-022-B | live 是单事务 | 进程被杀则整轮回滚，连「选中哪几篇」都查不到 | **DONE** |

三项**互相独立**，已按审验建议先落地 B（风险最低、是另两项实跑验收的前提）。

---

## 1. 范围

**做**：

- HD-022-B（已做）：`cli.py` 的 live 分支与 `run_deep_read` 增加提交点，使 discovery 与每一篇取全文各自落盘；新增两条「中断仍可查」的用例，并用变异探针证明它们锁住提交行为。
- HD-021（待做）：`_deep_read_order` 的 `year` 改为「新优先 + 缺年份排最后」；同步 memo Scope 段、`run_deep_read` docstring、ADR-038、HD-019 措辞；改写 memo 断言并新增排序用例。
- HD-022-A（已做）：`fetch_pdf` 改流式读取，以**速率下限**为主闸门（`5 KB/s` over `20 s` 滚动窗口）、`900 s` 总时长兜底，并对同内容的第二个 arXiv 域名做「零字节连接失败」回退。

**不做**（明确排除）：

- 不改 `tier` 的排序位置与字典序（实际字符串序是 `OFFICIAL_PUBLICATION` < `PREPRINT` < `REPOSITORY` < `UNKNOWN` < `WEB`）。`SourceTier` 的 docstring 明说它**不是全局排名**；本次只处理 `year`。
- 不改 `year` 的取值来源（直接取 provider 的出版年，不校验、不补年）。
- 不引入引用数/影响力（HD-021 选项 3）——需要新字段与新 API。
- 不改 `MAX_BYTES=40_000_000`、`TIMEOUT=30.0`、`_CACHE_VERSION="v1"`、`pdf_url_for` 优先级、`_cache_name` 算法。
- 不做并发下载（串行是 arXiv 条款与一致性的要求）。
- 不删除三个旧命名缓存文件（`sv_0dc6f4b68fe5.pdf` / `sv_2bdf576982d3.pdf` / `sv_f06d5bbb7e4e.pdf`）。
- 不修 `SourceVersion.local_path` 的相对 CWD 问题（限制 25）。
- 不重跑 `--max-sources 3`（本机 16 KB/s，不具备可测条件）。

---

## 2. HD-021：`year` 的方向（PLANNED）

### 现状

`supervisor.py:109-116`（`_deep_read_order` 内的 `key()`）：

```python
def key(version: SourceVersion):
    return (
        0 if pdf_url_for(version) else 1,
        version.source_tier.value if version.source_tier else "zz",
        version.year or 0,
        version.arxiv_id or version.doi or version.url or "",
        version.id,
    )
```

`year or 0` **升序** = 年份小的在前；缺年份（`None` → `0`）排在**所有有年份的前面**。

实测后果（评估报告 §9.2）：33 篇的集合第 1 名是 TransWeather 2022；54 篇的集合（= 那 33 篇 + 21 篇）第 1 名变成 LeRF **2020**。

### 目标键（proposed）

```python
def key(version: SourceVersion):
    return (
        0 if pdf_url_for(version) else 1,
        version.source_tier.value if version.source_tier else "zz",
        0 if version.year is not None else 1,   # 有年份的先
        -(version.year or 0),                    # 新的优先
        version.arxiv_id or version.doi or version.url or "",
        version.id,
    )
```

要点（写进注释）：

1. **必须显式写 `is not None`**。`0 if version.year else 1` 对 `None` 与 `0` 都给 `1`（两者同为 falsy），**区分不了**；而 `-(year or 0)` 让两者都得 `0`。实测与推演都表明「truthiness 版」与「单写 `-(year or 0)` 版」在 `year=0` 上无可观测差别，唯一差别出现在**负年份**（如 `-1`）。既然要防脏数据，就写 `is not None`，并用一条 `year=0` vs `year=None` 的用例把它锁住。
2. **`tier` 仍在 `year` 之前**：同一 tier 内才比年份，既有的「先读官方版本」不受影响。
3. **内容键与 `id` 不动**：确定性由它们保证。
4. 键仍是**纯函数**，`_deep_read_order(versions)` 签名与返回类型不变，调用点（`run_deep_read:721`）零改动。

### 需要的措辞同步（四处，全部是事实陈述）

- `_deep_read_order`（`supervisor.py:98-107`）的 docstring：补方向与缺年份规则，并写明依据（评估报告 §9.2：33 → 54 的召回扩张把第 1 名从 2022 推到 2020）。
- `run_deep_read`（`supervisor.py:709`）的 docstring：**这句在这里**——`"Sorted by tier then year then id so two runs ..."`，改为 `"tier, then newest year first (undated last), then the paper's own identifier"`。审验 P1-04：原计划把归属写成了 `_deep_read_order`，两处都要改。
- `memo.py:_render_scope`（live 分支）：`then publisher tier, year, and arXiv id / DOI / URL.` → `then publisher tier, newest year first within that tier (undated last), and arXiv id / DOI / URL.`。**必须带「within that tier」**：改后 `PREPRINT 2026` 仍排在 `OFFICIAL 2020` 之后，不加限定会让读者以为「最新的论文一定最先读」。
- `architect.md`：ADR-038 那行「其次 tier / year / 内容键」→「其次 tier、**同 tier 内年份降序（缺年份置后）**、内容键」，并删掉「（`year` 目前是升序…见 HD-021）」的括注。`human_decision.md` 的 HD-021 状态改 ACTIVE 并记落地结果——**但状态只能由用户拍板后改**，实施环节不得代改。

### 必须同步改的既有断言（审验 P1-02）

`tests/unit/test_memo_scope.py:61` 逐字锁着 `"publisher tier, year, and arXiv id / DOI / URL"`，memo 一改必红。**改写它**为 `newest year first within that tier`，并在 docstring 注明这是 HD-021 的语义变更（不是「修个测试」）。同文件 `:53` 的 local 反向断言（`most-readable-first` 不出现）不动。

### 测试（三条）

文件是 `tests/unit/test_deep_read_order.py`（审验 P1-05：不是 `test_supervisor*.py`）：

- `test_the_newest_readable_source_is_read_first`：同 tier、同可读性，2020 / 2023 → 2023 在前。
- `test_an_undated_source_sorts_after_dated_ones`：`year=None` 与 `year=2020` → 2020 在前。
- `test_a_year_of_zero_is_not_treated_as_undated`：`year=0` 与 `year=None` **不同档**（锁住 `is not None`，这条是审验 P1-03 要求的）。

另需检查：`tests/integration/test_deep_read.py:140` 有一条断言在 `limit=5` 下侥幸为绿，它的隐含前提是「老优先」；fixture 的竞争预印本被截断才没翻车。审验 P2-06 要求把这条及其脆弱性记进排查清单，**不要**为了让新键通过而改 `limit`。

### 验收（人工，必做）

1. `pytest` 全绿（预期 494 collected / 492 passed / 2 skipped：489 + 3）。
2. 对已落库的 54 篇集合重算排序（不联网）：`probe_stability.py run_7caf74e6d59b`。
   判据是**属性断言**：第 1 名属于可读集合，且其 `year` ≥ 同 tier 其余可读版本的 `year`；并列由内容键 / `id` 决胜。**不断言具体篇名**（审验 P2-03/P2-04：具体篇名是按语义推演出来的，不是实测）。

---

## 3. HD-022-A：下载的两道闸门（**DONE**，2026-11-16）

### 3.0 落地结果（与原提案的差异，先读这段）

下面 §3.2–§3.6 是**按审验写死的原提案**（`MAX_SECONDS = 120.0`、4 条用例）。实际落地时改了三处，原因都有实测支撑：

1. **`MAX_SECONDS` 取 `900.0`，不是 `120.0`**。审验算过：16 KB/s × 120 s ≈ 1.88 MiB，而第 ⑨ 轮**唯一读成功**的那篇是 5 520 551 B（约 353 s）——120 s 会把「我们唯一读到过的论文」判死。慢（16 KB/s 可用链路）与停滞（速率趋零）必须分开，所以**速率是主闸门**，时长只是「永不结束」的兜底。
2. **加了域名回退**：`ARXIV_PDF_ALT_HOSTS = ("https://export.arxiv.org",)`，仅在**连接阶段失败且一个字节都没收到**时重试。实测（同一 10 MB PDF 各读 20 s）：`export.arxiv.org` **20.0 KB/s** vs `arxiv.org` **18.1 KB/s**，两者响应头都是 `Server: Google Frontend`——**同一后端，镜像不带来速率收益**；arXiv 公开镜像网络已于 **2024-09-15 关闭**（`https://info.arxiv.org/help/mirrors.html`）。所以没有把默认地址换成镜像（换了会让 `v1-` 缓存键全部失效），只把第二个域名当「另一条进门的路」：同一次探测里 `arxiv.org` 冷握手耗了 **16.75 s**，历史上还连续两轮 TLS 握手超时。缓存键仍按规范地址算，经镜像读到的文件对后续从主站发起的调用仍是命中。
3. **用例 6 条**（不是 4 条）：停滞判速率、慢而稳（16 KB/s）不误杀、永不结束判总时长、缓存命中不触时钟、连接失败回退另一域名、已收到字节不再回退。

变异探针的两个结果值得记下来：

- 把 `if rate < min_rate` / `if elapsed > max_seconds` 改成永不成立 → 两条用例**立刻变红**（说明测的是逻辑）；
- 把 `MIN_RATE_BYTES_PER_S` 改 `0`、`MAX_SECONDS` 改 `inf` → **不变红**（用例显式传阈值）。后者不是缺陷但暴露了盲区：「默认常量」原本没被覆盖，于是「停滞」一条改为**不传 `min_rate`**，让默认值也进测试。

测试：**489 → 495 passed / 2 skipped / 497 collected**。`MAX_SECONDS=900` 这个默认值仍未有用例覆盖（覆盖它需要把假时钟推到 900 s），记为已知的小缺口。

### 3.1 现状

`fetch.py:150-157`：

```python
response = session.get(url)      # 一次性读完整个 body
...
body = response.content
```

httpx 的 `timeout` 是**分项超时**（connect / read / write / pool），`read` 是「等待下一个数据块的最长时间」，不是总时长。16 KB/s 的滴流每块间隔远小于 30 秒，**永不触发**——实测 60 秒只读到 983 040 字节，进程 CPU 只走 4.2 秒（§9.3）。

副作用：整份 body 进内存；也无从知道已经下了多少。

### 目标实现

```python
MAX_SECONDS = 120.0                 # 单篇下载的总时长上限
MIN_RATE_BYTES_PER_S = 5_000        # 低于此速率持续一个窗口即放弃
RATE_WINDOW_SECONDS = 20.0
```

### 闸门规则（审验 P1-06：必须写死，否则每次实施各写一版）

1. `started = clock()` 在**进入 `stream()` 之前**取。首字节之前的连接/握手时间**只计入总时长**，不计入速率窗口。
2. 速率窗口以**首字节到达**为起点（`window_start = clock()`、`window_bytes = 0` 在读到第一块时初始化），之后按 `RATE_WINDOW_SECONDS` **滚动**（不是固定分块）。
3. 每块之后：`total > max_bytes` → `SOURCE_UNAVAILABLE`；`clock() - started > max_seconds` → `NETWORK_ERROR`。
4. 窗口判定：`window_elapsed = clock() - window_start`；**`window_elapsed <= 0` 时跳过本次速率判断**（假时钟不推进时防 `ZeroDivisionError`）；`(total - window_bytes) / window_elapsed < min_rate` → `NETWORK_ERROR`；否则滚窗（`window_start = clock()`、`window_bytes = total`）。
5. 任何 abort 分支都在 `finally` 里**删除 `.part`**。
6. 长度按 `iter_bytes()` 累计的**解压后**字节计，不信任 `Content-Length`，不用 `iter_raw()`。
7. `follow_redirects`：自有 client 构造时保留 `follow_redirects=True`；注入 client 沿用其自身配置，**不在请求级覆盖**（避免测试与生产的重定向行为分叉）。

### 错误分类

| 情形 | 类型 | 诊断 |
|---|---|---|
| 无地址 / 非 200 / 超 `max_bytes` / 非 PDF | `SOURCE_UNAVAILABLE` | 现状不变 |
| 传输异常 `httpx.HTTPError` | `NETWORK_ERROR` | 现状不变 |
| **超总时长 / 低于速率** | `NETWORK_ERROR` | `bytes`、`elapsed`、`rate` |

**不新增 `FailureType`**。审验 P1-10 纠正了原计划的理由：memo 不渲染 `failure_type`、`_fetch_stats` 只按 `stage=="fetch"` 计数，所以「会牵动 memo/统计」是**假的**；真实代价是**下游告警无法把「离线/握手失败」与「慢速超时」分流**。结论（不加枚举）保留，理由按此写。

### 已知代价（审验 P1-08：必须落档，不许只写在自检题里）

16 KB/s × 120 s ≈ **1.88 MiB**；20 KB/s × 120 s ≈ 2.34 MiB。第 ⑨ 轮**唯一读成功**的那篇是 5 520 551 B（5.52 MiB），在新预算下会在约 42% 处被判失败。也就是说：

> 这个预算不是「防挂死」，它实质把可读面压到约 2 MiB 以下；本机链路下 >1.9 MiB 的论文会变成 `NETWORK_ERROR`，包括上一轮唯一读成功的那篇。

另外 `MAX_BYTES=40 MB` 与 `MAX_SECONDS=120 s` 是**自相矛盾的对外承诺**：40 MB 在 16 KB/s 下需约 43 分钟，永不可能在 120 s 内达成。保留 `max_bytes` 就必须写明「它只在快链路上生效」。

落地时同步改写限制 26 或新增一条限制，并在评估报告里加一句「旧实跑数字（`fetched 1 / 275 s` / `8→18`）是在无预算条件下测的，不得与新口径直接比较」。

### 测试（四条，全部 `MockTransport` + 自定义 `SyncByteStream` + 假时钟）

已实测：`httpx.MockTransport` 接受 `stream=`，假时钟可推进（11 块 × 0.5 s = 5.5 s）。

- `test_a_slow_transfer_aborts_on_the_time_budget`：块间隔 0.5 s、`max_seconds=2.0` → `NETWORK_ERROR`，message 含 `elapsed`；目录为空（无 `.pdf`、无 `.part`）。
  **断言写法**：`sorted(p.name for p in tmp_path.iterdir()) == []`。
- `test_a_slow_transfer_aborts_on_the_rate_floor`：`max_seconds=600`，每块 1 KB / 间隔 0.25 s = **4 KB/s**（低于 5 KB/s）→ abort。**同样断言目录为空**（审验 P1-07：原计划这条漏了清理断言，且把 1 KB / 5 s 错标成 4 KB/s，实际是 0.2 KB/s）。
- `test_a_transfer_just_above_the_floor_is_not_aborted`：6 KB/s → 正常返回（防止阈值把「慢但可用」误杀）。
- `test_a_cache_hit_does_not_touch_the_clock`：命中路径不推进假时钟（缓存不该被闸门逻辑污染）。

### 验收（人工，两判据互斥）

1. 全量测试绿。
2. **超时路径**：`run --live --max-sources 1`（10 MB 那篇，16 KB/s）→ **必须**观测到 `failure_type=NETWORK_ERROR`，且 message/payload 同时含 `bytes` 与 `elapsed`。
   **成功路径**（若当次链路足够快）：单独记录当次实测速率与耗时，不与超时路径混为一条判据（审验 P1-09：原计划「成功或失败都算通过」没有判别力）。
3. 缓存回归：`v1-090e76182503c55a.pdf` 的 sha256 仍为 `8a0e70f2baaf0521844c0f9ae125f10738ee3d82543d679f6fc4e3572ad37c68`。
   （审验 P2-09：这条目前靠 `%TEMP%` 里的探针，不在 CI；落地时应固化成单测或注明「探针不入库、不构成回归」。）

---

## 4. HD-022-B：事务落盘点（**DONE**，2026-11-16）

### 现状（改动前）

`cli.py` 的 live 分支用单个 `session_scope()` 包住 create_run → discovery → deep read。

- 异常路径：`session_scope()` **会 rollback**（`database.py:156`）。
- SIGKILL：进程内 rollback 不执行，未提交事务从未落盘。
- 两种路径的结果相同——第 ⑪ 轮 `run_92493101ac1d` 被杀后 `versions = 0`。

### 实现（4 个提交点）

1. `cli.py`：discovery 之后 `session.commit()`。
2. `supervisor.py` 循环内、取全文失败分支：`update(run)` 之后 commit。
3. 循环内、已下载但解析失败分支（`_log(... FAILURE ..., stage="fetch")` 之后）：commit——文件确实在磁盘上，说它在哪的那一行必须活下来；**计数不加**（`sources_deep_read` 语义是「读完」）。
4. 循环内、一篇完整读完（`run.budget.sources_deep_read += 1` → `update(run)` 之后）：commit。

**顺序**：第 4 个提交点必须在计数之后，否则会出现「`local_path` 已落盘、计数未加」。第 2/3 个分支的现状不对称（分支① 追加 `run.warnings` 并 `update(run)`，分支③ 两者都不做）**保持不变**：本次只改落盘，不改失败语义。

### 前提修正（审验 P1-12）

- 本仓库 `session_factory()` 是 `sessionmaker(bind=..., expire_on_commit=False)`（`database.py:145`，`init_db(url=...)` 路径同样如此），**不是默认 True**。
- `ResearchRun` / `ResearchBudget` / `SourceVersion` 是 **Pydantic v2 模型**，不是 ORM 实例。`Session.refresh(run)` 会因缺少 `_sa_instance_state` **抛错**；`DetachedInstanceError` 的担忧不适用。
- 因此 commit 后对象不失效、**不需要 refresh**。确需重读用 `SqlRunRepository(self._session).get(run.id)`。

### 用例（已落地：`tests/unit/test_live_commits.py`，2 条）

两条都用**文件库 + 独立 engine 读**（`:memory:` 走 `StaticPool` 单连接，未提交的写入也可见，用例会假绿——审验 P1-14）：

- `test_discovery_survives_a_crash_in_deep_read`：驱动 **CLI 入口**（`main(["run", ..., "--live"])`），discovery 走 fixture，`run_deep_read` 打桩抛 `RuntimeError`；异常后**独立连接**断言 5 条 verified 版本仍在。
  关键实现细节：`init_db(url=db_url)` 必须**显式传 url**（无参时 `init_db()` 不替换全局 engine，套件跑会写进上一个测试的内存库）；同时 patch `settings.database_url`，防止 CLI 自己的 `init_db()` 去创建 `./research_os.db`。patch 类方法后要保留真方法句柄，否则桩会递归调用自己。
- `test_each_source_is_committed_before_the_next_is_fetched`：两篇、桩 `fetch_pdf`；在**第二篇**被取时用独立 engine 查第一篇的 `local_path`——必须已可见。测试自己**不调用 commit**。

**变异探针（两条都做过）**：

- 删掉 CLI 的 commit → 第一条 `assert len(rows) == 5` 变 `0 == 5`，红。
- 删掉循环里第 4 个 commit → 第二条 `first_local_path` 为 `None`，红。

### 人工验收（已做）

`run_4432973a9340`：54 候选 / 50 works / 54 verified，discovery 完成后 `Stop-Process -Force`（等价 SIGKILL），随后查库：

```text
status=RESEARCHING phase=sources-ready
versions=54 with_local_path=0
sources_deep_read=0
events=57  (RUN_CREATED, RUN_STATE_CHANGED, SOURCE_DISCOVERED, SOURCE_VERIFIED)
warnings=0
```

对照第 ⑪ 轮 `run_92493101ac1d`：`versions = 0`。「中断即零记录」修掉了。

### 仍然存在的残留（如实记档）

- **下载成功到解析成功之间的未捕获异常仍整轮回滚**：`repo.update(version)` 之后、提交点 4 之前，`load_pdf` / `chunk_pages` 抛出**非** `DocumentLoadError` 异常（fitz 运行时错误、`OSError`），已下载文件的 `local_path` 与 `SOURCE_FETCHED` 事件会回滚，磁盘留 PDF 而库里零痕迹。该窗口不在本次改造范围内。
- **半完成轮的数字不等于「读完」**：持久化的 `SOURCE_FETCHED` 与 `local_path` 会写入事后生成的 memo（`_fetch_stats` 计为 fetched and read，Sources 段列出路径）。读者可能误读。
- **memo 文件先于提交落盘**：`_synthesize` 尾部是「写 memo 文件（`supervisor.py:690`）→ 置 COMPLETED（692）→ 由上下文提交」。写盘后、提交前被杀，磁盘上会有一份措辞为「已完成」的报告，而库里 run 仍是 `RESEARCHING`。因此「中断轮不产出 memo」这句话**过满**。
- **`database is locked` 是否消失未复现**：本仓库未配 journal mode / busy timeout，机制待验；验收时只做观察记录。

---

## 5. 验收表（整体）

| # | 检查 | 通过标准 | 状态 |
|---|---|---|---|
| 1 | 全量测试 | 当前 **489 passed / 2 skipped / 491 collected**（HD-022-B 的 2 条）；HD-021 落地后 494 / 492 中 2 skipped；HD-022-A 落地后再 +4 | ✅ B 通过 |
| 2 | 排序方向 | 54 篇集合第 1 名属于可读集合，且 `year` ≥ 同 tier 其余可读版本（不断言篇名） | 待 HD-021 |
| 3 | 排序确定性 | 同一集合重复调用结果逐项相同 | 已有用例 |
| 4 | 缺年份 / `year=0` | `None` 排在 `2020` 之后；`0` 与 `None` 不同档 | 待 HD-021 |
| 5 | 下载上界 | 慢流在预算内以 `NETWORK_ERROR` 结束，目录为空 | 待 HD-022-A |
| 6 | 下载不误伤 | 6 KB/s 不 abort；正常速度成功且 sha256 一致 | 待 HD-022-A |
| 7 | 中断可查 | kill 后 `versions` 不为 0 | ✅ `run_4432973a9340`：54 |
| 8 | 提交点真的被测到 | 删掉任一提交点，对应用例变红 | ✅ 两条变异探针 |
| 9 | memo 措辞 | live 的 Scope 段含 `newest year first within that tier`；local 不出现 | 待 HD-021 |
| 10 | 文档一致 | ADR-038 / 限制 26 / HD-021 / HD-022 / 评估报告 §9 与代码一致 | 进行中 |

---

## 6. 已知坑

1. **`init_db()` 无参时不会替换全局 engine**（`database.py:45`）。测试里要显式 `init_db(url=...)`，否则套件跑会写进上一个测试的库；同时 patch `settings.database_url`，避免 CLI 的 `init_db()` 创建 `./research_os.db`。
2. **`:memory:` 是 `StaticPool` 单连接**：两个 session 共用同一底层连接，未提交写入也可见。任何「新 session 能看到」的提交断言都必须用文件库。
3. **`expire_on_commit=False` + Pydantic 模型**：commit 后不需要（也不能）`refresh`。
4. **`httpx` 的 `timeout` 不是总时长**。闸门必须是基于 clock 的累计判断。
5. **`MockTransport` 支持 `stream=`**（已实测），不需要假 client；若 httpx 升级破坏此路，才退到假 client。
6. **`.part` 泄漏**：所有 abort 分支必须删除半截文件，否则缓存目录里会多出无法解释的残片。
7. **`_deep_read_order` 是纯函数**：写用例构造 `SourceVersion` 时记得 `verified=True`（`run_deep_read:720` 会过滤）。
8. **不要顺手改 tier 顺序**，也不要在 memo 里加「为什么不是最老」的解释（规则在 memo，论证在评估报告）。
9. **测试命令**：`pytest -o addopts="" -q --basetemp=.pytest_tmp_<每次新名>`。
10. **实跑前**设 `$env:PYTHONPATH="D:\ResearchOS\src"` 与 `$env:RESEARCHOS_DATABASE_URL="sqlite:///D:/ResearchOS/research_os.db"`；shell 只能用 PowerShell。
11. **网络结论要带当次速率**（限制 26 的既有要求）。

---

## 7. 提交序列

1. ✅ `fix(cli): commit after discovery and after each source`（HD-022-B：`cli.py` + `supervisor.py` 4 个提交点 + 2 条用例）
2. `feat(order): read the newest readable source first`（HD-021：`key()` + docstring 两处 + memo 措辞 + 3 条新用例 + 改写 `test_memo_scope.py:61`）
3. `feat(fetch): give a download a time budget and a rate floor`（HD-022-A：流式 + 两道闸门 + 4 条用例 + 限制文档）
4. `docs(arch): record HD-021 and HD-022-A as implemented`（ADR-038、限制 26、HD-021/022 状态、评估报告、本计划）

每项独立可提交、可单独回退。

---

## 8. 回退面

| 改动 | 回退 | 残留 |
|---|---|---|
| 提交点（已落地） | 删 4 处 `commit()` | 无 schema 变更 |
| `year` 方向 | 还原 `key()` 一行 | 三处文档文本需一并还原 |
| 下载闸门 | 还原读写段、校验顺序、`.part` 逻辑；三个常量可留 | 无 schema 变更 |

三项都**不涉数据库结构**（无 `_ADDED_COLUMNS`、无迁移），回退不需要动库。

---

## 9. 仍未解决、需用户或后续决定

1. **HD-021 的方向本身是语义决策**：两种方向都是偏见。降序会让「2026 年那批被 `assign_tier` 归为 OFFICIAL、可能尚未同行评审」的 arXiv DOI 工作排到奠基性论文之前；升序则系统性地先读最老。**代码改动不能代替拍板。**
2. **HD-022-A 的预算会收窄可读面**（§3 已知代价）。若不能接受「5.52 MiB 那篇也失败」，替代方案是按篇给预算（如 `max_seconds = max(120, size/rate)`），但那需要先知道 size，而 `Content-Length` 不可信——只能边读边放宽，规则更复杂。
3. **验收依赖的探针都在 `%TEMP%`**（`probe_stability.py` / `probe_hd020.py` / `probe_kill_state.py` / `verify_cache_hit.py`）。建议这次一并收进 `scripts/` 或固化成单测，否则验收不可复现。
4. **缓存目录里已有重复实体**：三个 `sv_*.pdf` 与 `v1-6a2744f248adefb2.pdf` 的摘要同为 `949875e6…`（30 425 655 B）。与「不删旧文件」的决定不冲突，但值得在限制里记一句。

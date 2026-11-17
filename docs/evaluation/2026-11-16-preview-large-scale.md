# HD-022-E arXiv HTML 预览层 · 大规模测试收口（2026-11-16）

> 环境：本机 Windows，conda `reOS`（Python 3.12.15），`D:/Anaconda/envs/reOS/python.exe`
> 范围：HD-022-E 预览层（`fetch_html` / `_preview` / `preview_path` / `SOURCE_PREVIEWED` / memo `(preview only: …)`）的测试矩阵、真实抽样、失败分支与变异探针。
> 数据出处：`docs/evaluation/2026-11-16-preview-sampling.json`、`docs/evaluation/2026-11-16-preview-mutation.json`、本轮 pytest 输出。**本报告不重跑主控已跑过的全量套件**；变异只在仓库外副本上做，真仓库 `src/` 未改（sha256 + `git diff` 双重校验，见 §5.4）。

## 1. 结论先行

| 项 | 结果 | 出处 |
|---|---|---|
| 副本基线用例 | **514 passed / 2 skipped / 516 collected**（502 预览层前基线 + 本轮 12 条） | 副本 `.pytest_tmp_base2` 输出 |
| 本轮新用例 | **12 条**：`test_html_fetch_limits.py` 7 条 + `test_preview_semantics.py` 5 条 | `tests/unit/test_html_fetch_limits.py`、`tests/integration/test_preview_semantics.py` |
| 既有未改动用例 | `test_preview.py` 2 条、`test_fetch.py` 23 条 | 磁盘文件清点 |
| 真实抽样 | **4 篇样本**，6 次成功 pass（2 冷启成功 / 2 热命中 / 2 生产缓存命中），2 次失败（`HTTP_404` 1、`NO_ARXIV_IDENTITY` 1）；另 1 次临时库 memo 探针 | `2026-11-16-preview-sampling.json` |
| 变异探针 | **10 条：killed 10 / survived 0** | `2026-11-16-preview-mutation.json` |
| 发现实现缺陷 | **0**（本轮未发现新的实现缺陷；既有边界与未测项见 §6） | — |
| 依赖 | **无新依赖**，`pyproject.toml` 本轮未改 | `pyproject.toml` |

一句话：预览层的四条承重边界——「预览不是读」「空抽取静默跳过」「开关落地到磁盘」「HTML 不进 chunks/claims」——都有用例锁、被真实抽样与变异探针双向验证；未关闭的是完整度方差、HTML 域名回退、多篇吞吐与缓存淘汰，均属设计边界或待办，不是本轮回归。

## 2. 测试矩阵：8 个已知缺口逐条闭环

| # | 缺口 | 本轮结论 | 覆盖用例 / 证据 |
|---|---|---|---|
| ① | memo 的 `(preview only: …)` 此前只在单测断言 | **已闭环（单测 + 一次真实 memo 探针）**。单测断言 memo 文本含 `preview only`；临时库深读探针在真实渲染的 Sources 段产出了原文那一行。边界：真实探针只有单篇，没有多篇汇总口径（见 §6-4）。 | `test_preview.py::test_a_preview_is_recorded_but_never_counted_as_a_read`（`assert "preview only" in result["memo"]`）；抽样 JSON `memo_preview_run.sources_section_memo` |
| ② | `MAX_SECONDS=900` 默认总时长无专用用例 | **已闭环**。新用例不传 `max_seconds`，用假时钟推过 900 s 边界，断言抛 `NETWORK_ERROR` 且不留目标文件 / `.part`；速率地板不能抢先触发（每窗口 ~120 KB ≈ 6 KB/s，高于 5 000 B/s 地板，且无 `Content-Length` 可供 ETA 外推）。 | `test_html_fetch_limits.py::test_default_total_budget_stops_a_trickling_html_download` |
| ③ | 域名回退（`export.arxiv.org`）无真实触发记录 | **未闭环，保持登记**。回退只在 PDF 路径实现（`_alternate_urls`），本轮真实抽样 `arxiv.org` 一次成功，未触发回退；HTML 路径根本不接 alternate hosts（见 §6-2）。 | 单测：`test_fetch.py::test_an_unreachable_host_falls_back_to_the_other_arxiv_hostname`；无真实证据 |
| ④ | 多篇 preview 的耗时 / 失败分布未测 | **部分闭环**。4 篇抽样覆盖了「直给 id / 从 `pdf_url` 认 id / 404 / 无身份」四种形态，记录了冷启耗时、字节、速率、chars/blocks 与失败类型；但**没有 ≥2 篇的真实 live run**，多篇并发下的总时长与失败分布仍是未知。 | 抽样 JSON `samples[]`、`summary` |
| ⑤ | HTML 边界：200 非 HTML、超大、速率趋零、抽不出文本 | **已闭环（单测层）**。7 条 limits 用例 + 1 条空抽取语义用例分别钉住：落地页体、二进制体、超字节上限、速率地板、900 s 兜底、跨行长缓存、HTTP 500；抽不出文本由语义用例在编排层处理。真实证据仅两篇冷启成功，其余边界未在真实链路触发。 | `test_html_fetch_limits.py` 7 条；`test_preview_semantics.py::test_preview_with_no_extracted_text_is_skipped_without_file_or_event` |
| ⑥ | 旧库迁移（建表早于 `preview_path` 列） | **已闭环**。用例手造一张缺 `preview_path`（及 `pdf_url`/`source_tier`）的旧表，启动后断言列已补、旧行原值逐字保留、新列 `NULL`，二次 `init_db` 幂等。真实库副本只读复核：`source_versions` **528 行**，`preview_path` 非空 **1 行**。 | `test_preview_semantics.py::test_legacy_database_gets_preview_path_without_losing_its_row`；真库只读查询（§4 末行） |
| ⑦ | `preview=True/False` 产物差异，以及预览失败不影响计数 | **已闭环**。三条语义用例：on 开关落盘 + 恰好 1 条 `SOURCE_PREVIEWED`；off 开关缓存目录为空、零事件、零调用；预览成功但 PDF 失败时 chunks/claims 为空、`sources_deep_read == 0`。真实探针：临时库 FAILED 轮 `fetched 0 / failed 1`，1 条 `SOURCE_PREVIEWED`（`chars 37 587 / blocks 513`），memo 标 `preview only`。 | `test_preview_on_writes_into_the_html_cache_and_records_one_event`、`test_preview_off_leaves_the_html_cache_empty_and_emits_no_event`、`test_preview_text_never_enters_chunks_or_claims`；抽样 JSON `memo_preview_run` |
| ⑧ | 变异探针 | **已闭环**。10 条变异（删开关、删持久化、删 memo 标注、删 `pdf_url` 认 id、删空抽取早返、退回 PDF 缓存命名空间、改事件类型、关掉时长/字节/速率三道闸门）全部被杀，0 存活，详见 §5。 | `2026-11-16-preview-mutation.json` |

## 3. 真实抽样

脚本：`scripts/preview_sampling.py`；输出：`2026-11-16-preview-sampling.json`。**只取 HTML，从不下载 PDF**；每篇成功样本先冷启进空缓存目录，再热命中同一目录，第三次对生产缓存 `data/html` 记录是否已热。

| 标签 | 形态 / 标识 | 轮次 | 耗时 s | 字节 | 速率 B/s | 结果 / 失败类型 | chars | blocks |
|---|---|---|---|---|---|---|---|---|
| `a_has_arxiv_id` | 直给 `arxiv_id=2504.14249`，`url=…/abs/2504.14249` | 冷启 | 21.531 | 591 904 | 27 490.8 | success | 71 769 | 1 090 |
| 同上 | 同上 | 热命中 / 生产缓存 | 0.0 / 0.0 | 591 904 / 591 904 | — | success，**0 请求** | 71 769 | 1 090 |
| `b_resolved_from_doi_or_url` | 无 `arxiv_id`；`doi=10.1109/tmm.2025.3535316`，`pdf_url=https://arxiv.org/pdf/2411.07445`，从 `pdf_url` 认出 id | 冷启 | 8.797 | 481 276 | 54 709.1 | success | 47 989 | 1 010 |
| 同上 | 同上 | 热命中 / 生产缓存 | 0.0 / 0.0 | 481 276 / 481 276 | — | success，**0 请求** | 47 989 | 1 010 |
| `c_arxiv_id_without_html` | 合成探测 id `1801.04012`，`resolved_html_url=…/html/1801.04012` | 冷启 | 0.750 | 0 | — | failure · `SOURCE_UNAVAILABLE / HTTP_404`，1 次尝试、不重试 | — | — |
| `d_no_arxiv_identity` | `doi=10.2139/ssrn.5365629`，无任何 arXiv 身份 | guarded | 0.0 | 0 | — | failure · `SOURCE_UNAVAILABLE / NO_ARXIV_IDENTITY`，**0 请求**（GuardClient 一被调用即抛） | — | — |

### 3.1 代价是否线性

- 两篇成功冷启合计 **1 073 180 B / 30.328 s**；抽样总耗时 **32.781 s**（含 404 的 0.750 s 与无身份分支），平均速率 **35 385.8 B/s**。
- **耗时随字节走，速率不固定**：`2504.14249` 591 904 B / 21.531 s ≈ 27.5 KB/s，`2411.07445` 481 276 B / 8.797 s ≈ 54.7 KB/s——字节少 19%，耗时却少 59%，两篇单流速率相差约 2 倍。因此不能按「固定 KB/s」估算多篇 preview 时长，只能按字节 + 当次链路速率估。
- 热命中与生产缓存命中都是**缓存读、无网络段**：`request_count=0`、`elapsed_s=0.0`，字节 / chars / blocks 与冷启逐字一致。

### 3.2 预览成功但 PDF 失败的那一轮（临时 sqlite，未写项目库）

`memo_preview_run`：`status=FAILED`、`fetched 0 / failed 1`；1 条 `SOURCE_PREVIEWED`，payload `chars=37 587 / blocks=513`，`preview_path=data\html\v1h-b9e7d2259a5e2430.txt`，`local_path=null`。memo `# Sources` 段原文：

```markdown
- Learning Enriched Features for Real Image Restoration and Enhancement (conference) — https://arxiv.org/abs/2003.06792 (preview only: data\html\v1h-b9e7d2259a5e2430.txt)
```

这一轮同时是「预览不计入已读」的端到端证据：PDF 腿报 `NETWORK_ERROR / stalled`，但预览事件与 `preview_path` 独立落盘，memo 把它标成 `preview only` 而不是已读。

## 4. 失败分支表

| 分支 | 预期行为与失败类型 | 覆盖用例 | 真实证据 |
|---|---|---|---|
| 无 arXiv 身份（无 `arxiv_id`、非 arXiv DOI、`pdf_url`/`url` 均不含 arXiv） | 不发请求，抛 `SOURCE_UNAVAILABLE / NO_ARXIV_IDENTITY` | `test_fetch.py::test_a_version_without_an_arxiv_id_has_no_html_preview` | **有**：样本 d，0 请求 / 0.0 s |
| 404（arXiv 无该篇 HTML 转换） | `SOURCE_UNAVAILABLE / HTTP_404`，不重试 | `test_fetch.py::test_a_missing_html_version_is_source_unavailable` | **有**：样本 c，0.750 s，1 次尝试，`HTTP_404` |
| HTTP 500 | `SOURCE_UNAVAILABLE`（服务器应答但不给正文，不当链路错误重试）；不留目标文件 / `.part` | `test_html_fetch_limits.py::test_http_500_html_is_source_unavailable_and_leaves_nothing` | 无 |
| 200 非 HTML（二进制体） | `magic=None`，不做 `%PDF` 签名校验，原样落盘；不可解析体由下游空预览处理 | `test_html_fetch_limits.py::test_html_fetch_accepts_a_non_html_body_without_magic_check` | 无 |
| 200 落地页体（abstract page） | 同样落盘；「页面抽不出论文」归 `_preview` 下游判断，不在取回层重复判格式 | `test_html_fetch_limits.py::test_html_fetch_accepts_an_arxiv_landing_page_body` | 无 |
| 超体积上限（`MAX_BYTES=40 MB`） | `SOURCE_UNAVAILABLE`，记录已读字节，失败删 `.part` | `test_html_fetch_limits.py::test_html_over_the_byte_cap_is_source_unavailable_and_leaves_nothing`（用例显式传 `max_bytes=1000`） | 无 |
| 速率趋零（滚动 20 s 窗口 `< MIN_RATE_BYTES_PER_S=5 000`） | `NETWORK_ERROR`，消息带 `B/s`、窗口时长、已读字节 | `test_html_fetch_limits.py::test_html_trickling_below_the_rate_floor_is_a_network_error` | 无 |
| 超总时长（`MAX_SECONDS=900 s` 兜底） | `NETWORK_ERROR`，`gave up after …s with … bytes`；不留文件 / `.part` | `test_html_fetch_limits.py::test_default_total_budget_stops_a_trickling_html_download` | 无 |
| 抽不出页（空抽取） | 静默跳过：不写 `.txt`、不设 `preview_path`、不发 `SOURCE_PREVIEWED`；PDF 腿照常尝试，计数与失败口径与未预览时一致 | `test_preview_semantics.py::test_preview_with_no_extracted_text_is_skipped_without_file_or_event` | 无（合成 `_EMPTY_HTML` 夹具） |
| 旧库缺 `preview_path` 列 | 启动幂等加列；旧行原值保留、新列 `NULL`；二次 `init_db` 不重复 ALTER | `test_preview_semantics.py::test_legacy_database_gets_preview_path_without_losing_its_row` | **有（只读复核）**：真库 `source_versions` 528 行，`preview_path` 非空 1 行（`sv_8b87a0f4780d` → `data\html\v1h-b9e7d2259a5e2430.txt`） |

## 5. 变异探针

### 5.1 做法

变异只在仓库外副本 `C:\Users\11453\AppData\Local\Temp\researchos_mut_20261116` 上做（排除 `.git`、`data`、`reports`、`.holdout_cache`、`.pytest_tmp*`、`__pycache__`；为对齐基线，`.holdout_cache` 已补回副本，否则 `test_fixture_provenance.py` 会在缺缓存时 opt-in 跳过）。每条变异前备份目标文件并记 sha256，改完跑定向用例，记录变红 node id，随后还原并**复核 sha256 与备份一致**。

### 5.2 结果总表

| 编号 | 文件 · 位置 | 变异 | 变红用例 | 判定 |
|---|---|---|---|---|
| M1 | `orchestration/supervisor.py` · `run_deep_read` 开关 | `if preview:` → `if False and preview:` | `test_preview.py::test_a_preview_is_recorded_but_never_counted_as_a_read`；`test_preview_semantics.py::test_preview_on_writes_into_the_html_cache_and_records_one_event` | **killed** |
| M2 | `orchestration/supervisor.py` · `_preview` 持久化 | 删掉 `repo.update(version)`（`version.preview_path` 赋值保留） | 同 M1 两条 | **killed** |
| M3 | `reporting/memo.py` · Sources 段标注 | `if getattr(sv, "preview_path", None) and not sv.local_path:` → `if False:` | `test_preview.py::test_a_preview_is_recorded_but_never_counted_as_a_read` | **killed** |
| M4 | `sources/fetch.py` · `arxiv_html_url` 认 id | 删掉 `or _arxiv_id_from_url(version.pdf_url)` 分支（保留 `version.url` 分支） | `test_fetch.py::test_the_html_address_is_found_through_a_pdf_url_too` | **killed** |
| M5 | `orchestration/supervisor.py` · `_preview` 早返 | `if not pages:` → `if False:` | `test_preview_semantics.py::test_preview_with_no_extracted_text_is_skipped_without_file_or_event` | **killed** |
| M6 | `sources/fetch.py` · `_preview_name` 命名空间 | `_cache_name(url, tag=f"{_CACHE_VERSION}h")` → `_cache_name(url)` | `test_fetch.py::test_html_preview_has_its_own_cache_and_skips_the_pdf_magic_check` | **killed** |
| M7 | `orchestration/supervisor.py` · 事件类型 | `EventType.SOURCE_PREVIEWED` → `EventType.SOURCE_FETCHED` | `test_preview.py::test_a_preview_is_recorded_but_never_counted_as_a_read`；`test_preview_semantics.py::test_preview_on_writes_into_the_html_cache_and_records_one_event` | **killed** |
| M8 | `sources/fetch.py` · 总时长闸门 | `if elapsed > max_seconds:` → `if False:` | `test_html_fetch_limits.py::test_default_total_budget_stops_a_trickling_html_download`；附带 `test_fetch.py::test_a_transfer_that_never_ends_is_stopped_by_the_total_budget` | **killed** |
| M9 | `sources/fetch.py` · 字节上限 | `if total > max_bytes:` → `if False:` | `test_html_fetch_limits.py::test_html_over_the_byte_cap_is_source_unavailable_and_leaves_nothing`；附带 `test_fetch.py::test_an_oversized_body_is_rejected_and_leaves_nothing_behind` | **killed** |
| M10 | `sources/fetch.py` · 速率地板 | `if rate < min_rate:` → `if False:` | `test_html_fetch_limits.py::test_html_trickling_below_the_rate_floor_is_a_network_error`；附带 `test_fetch.py::test_a_stalled_transfer_gives_up_on_the_rate_floor`、`test_fetch.py::test_a_stalled_transfer_is_not_retried_on_the_other_host` | **killed** |

**汇总：killed 10 / survived 0。** M8/M9/M10 各带 1–2 条 PDF 路径附带变红，因为 HTML 与 PDF 共用同一道 `_download_to` 闸门；定向目标用例全部在列。

### 5.3 原话证据（删除实现 → 用例红）

- **M1 / M2**：两条都红在 `assert stored.preview_path is not None`：
  ```text
  E   AssertionError: assert None is not None
  tests\unit\test_preview.py:62: AssertionError
  tests\integration\test_preview_semantics.py:170: AssertionError
  ```
  M2 下对象属性在内存里设了但没持久化，重载行 `preview_path=None`。
- **M3**：memo 不再产出 `preview only` 后缀：
  ```text
  >   assert "preview only" in result["memo"]
  E   AssertionError: assert 'preview only' in '# Research Question\n\nDoes spatial conditioning help restoration?…'
  tests\unit\test_preview.py:79: AssertionError
  ```
- **M4**：`pdf_url` 指向 arXiv 但无 `arxiv_id` 时认不出地址：
  ```text
  >   assert arxiv_html_url(version) == "https://arxiv.org/html/2003.06792"
  E   AssertionError: assert None == 'https://arxiv.org/html/2003.06792'
  tests\unit\test_fetch.py:373: AssertionError
  ```
- **M5**：空抽取不再早返，写出了空预览文本：
  ```text
  >   assert stored.preview_path is None
  E   AssertionError: assert '…\html\v1h-preview.txt' is None
  tests\integration\test_preview_semantics.py:119: AssertionError
  ```
- **M6**：文件名退回 PDF 的 `v1-` 命名空间：
  ```text
  >   assert out.path.name.startswith("v1h-") and out.path.suffix == ".html"
  E   AssertionError: assert (False)
  E    +  where 'v1-fa1fbecf168aee52.html'.startswith('v1h-')
  tests\unit\test_fetch.py:349: AssertionError
  ```
- **M7**：预览事件被记成 `SOURCE_FETCHED`，按 `SOURCE_PREVIEWED` 过滤后为 0 条：
  ```text
  >   assert len(events) == 1
  E   assert 0 == 1
  tests\unit\test_preview.py:75: AssertionError
  ```
- **M8 / M9 / M10**：三道闸门关掉后，预期的 `PdfFetchError` 都没抛出：
  ```text
  E   Failed: DID NOT RAISE PdfFetchError
  ```
  落点分别为 limits:88 / fetch:245（M8）、limits:114 / fetch:164（M9）、limits:143 / fetch:185 / fetch:291（M10）。

### 5.4 真仓库未改的证明

- 副本三文件还原后 sha256 与备份一致；真仓库三文件 sha256 与副本备份逐一相同：
  - `supervisor.py` `3F1E9A1E…44DE3DE`
  - `memo.py` `27B25F34…05EBF1`
  - `fetch.py` `71C2EF3A…D44C863`
- `git -C D:\ResearchOS diff -- src` 为空；`src/` 无任何工作区改动。

## 6. 遗留缺口

1. **HTML 与 PDF 的完整度方差是设计边界，不是缺陷**。同批对照（§9.8 的旧测）：一篇 HTML 覆盖 PDF 不同数字的 **87%**（`Table` 18/18），另一篇只有 **12%**（`Table` 18→1，表格被 LaTeXML 丢）。因此预览文本**永不进 chunks/claims**，`quantitative_evidence` 抽的正是表格数字；预览只承担「先看全篇」。
2. **HTML 域名回退既未实现、也无真实触发**。`_alternate_urls` 只对 `arxiv.org/` 的 PDF 地址生成 `export.arxiv.org` 重试；`fetch_html` 不走 alternate hosts。本轮两篇冷启 `arxiv.org` 一次成功，回退路径没有真实证据（PDF 侧有单测）。**已修（2026-11-17）**：`fetch_html` 现在走同一条 `_alternate_urls`，回退条件与 PDF 完全一致（仅 `NETWORK_ERROR` 且 `bytes_read == 0`，已收到字节的停滞不重试），缓存键仍按 canonical 地址。可用性依据：`export.arxiv.org/html/<id>` 实测与主站**同字节**（`2504.14249`：591 904 B / 1 090 blocks / 71 769 chars，1.1 s vs 3.0 s）。用例 `test_html_falls_back_to_the_alternate_host_only_when_no_byte_arrived`（含「回退下载的文件对主站调用仍命中」）。**真实主站失败仍未触发**——要制造它得让 `arxiv.org` 不可达，属人为，只留单测证据。
3. **2023 年前论文普遍无 HTML 转换**。arXiv HTML 覆盖有限，老论文落到 404 / 无身份分支是数据源事实，不是取回缺陷。
4. **memo 没有「N 篇已预览」的汇总口径**。目前只有逐篇 `(preview only: …)` 行；一轮预览了几篇、其中几篇没读到全文，Scope/Gaps 段没有对应计数。**已修（2026-11-17）**：Scope 段增加 `N source(s) were previewed as text but not read.`，仅 N>0 时出现。**口径按最终状态统计**（`preview_path and not local_path`），不按 `SOURCE_PREVIEWED` 事件数——否则「预览后又成功读回 PDF」的那篇会被误报为没读（真实库 `run_fef9995a59a9` 验证：该篇 preview+read 双有，memo 不出现该句）。
5. **`data/html` 无淘汰策略**。预览缓存按地址哈希长期堆积，没有容量上限、TTL 或清理任务。**已修（2026-11-17）**：新增 `prune_html_cache(cache_dir, keep=50)` 与 CLI `prune-html --keep N --cache-dir …`，按 mtime 保留最新 N 个，`.html` 与其 `.txt` **同删**（留一个孤立的 txt 等于留一个无法从缓存再生的预览）。**显式执行、不在抓取时自动删**：预览可重下，删除不可逆。当前 `data/html` 只有 2 个文件，实跑 `prune-html --keep 50` 得 `removed 0 file(s)`。
6. **预览事件不进 budget / memo 计数**。`sources_deep_read` 只在 PDF 文本解析后加一；`SOURCE_PREVIEWED` 不计入 `sources_discovered/deep_read`，memo 的 fetched/failed 也只统计 PDF 腿。这是刻意设计（预览不是读）。原状态是「本轮预览过几篇只能从事件表事后查」；**2026-11-17 起由 Scope 段的 `N source(s) were previewed as text but not read` 承担**（见第 4 条），而 budget 计数仍只算读。
7. **多篇 preview 的真实吞吐未测**。抽样 4 篇是脚本逐篇探测，不是 `--max-sources ≥2` 的 live run；并发 / 串行下的总时长、失败混合分布仍未知（受 §9.3 记录的本机 arXiv 链路速率制约）。
8. **本轮无存活变异**：10 条全部被杀，没有需要补强断言的存活缺口。

## 7. 复现命令

### 7.1 测试（副本或真仓库均可；`addopts` 必须清空，`basetemp` 每次新名）

```powershell
$env:PYTHONPATH="<repo>\src"
D:/Anaconda/envs/reOS/python.exe -m pytest -o addopts= -q --basetemp="<repo>\.pytest_tmp_<name>"
```

定向到预览层：

```powershell
D:/Anaconda/envs/reOS/python.exe -m pytest -o addopts= -q --basetemp="<repo>\.pytest_tmp_prev" `
  tests/unit/test_preview.py tests/unit/test_fetch.py `
  tests/unit/test_html_fetch_limits.py tests/integration/test_preview_semantics.py
```

### 7.2 真实抽样（只读打开项目库；只取 HTML，不下 PDF）

```powershell
D:/Anaconda/envs/reOS/python.exe scripts/preview_sampling.py `
  --out docs/evaluation/2026-11-16-preview-sampling.json
```

可选参数：`--db`、`--limit`、`--ids`、`--cache-dir`、`--max-seconds`、`--c-id`、`--memo-id`、`--skip-memo-run`。

### 7.3 变异探针步骤

1. 把仓库复制到仓库外临时目录，排除 `.git`、`data`、`reports`、`.holdout_cache`（除 `test_fixture_provenance.py` 需要外）、`.pytest_tmp*`、`__pycache__`。
2. 备份目标文件并记 sha256；按下表改一行 / 删一行。
3. 跑定向用例（`-o addopts=`，新 `--basetemp`），记录变红 node id 与 `passed/failed`。
4. 还原备份，复核 sha256 与备份一致；真仓库 `src/` 用 `git diff -- src` 与 sha256 双重确认未改。
5. 结构化结果落 `docs/evaluation/2026-11-16-preview-mutation.json`。

### 7.4 依赖

本轮**无新依赖**，`pyproject.toml` 未改。

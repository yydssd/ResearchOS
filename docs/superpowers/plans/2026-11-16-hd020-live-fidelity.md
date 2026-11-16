# HD-020 落地计划：让 live 的可读面、可复现性与合规性都经得起对照

批准来源：`human_decision.md` 的 **HD-020**（用户「都可以加上」= 四项全批）。
调研依据：`docs/research/2026-11-16-p2-prior-art.md`。
前置状态：P2 已 DONE，测试基线 **475 passed / 2 skipped / 477 collected**（`1e7b8c0`）。

## 目标（一句话）

把「能核验的面」与「能读的面」之间的差距从**实现选择**降为**真实世界限制**：provider 不再丢弃全文地址；请求 arXiv 遵守其速率条款；缓存键有格式版本、失效显式；memo 说明读的是哪几篇、按什么规则选的。

## 四项改动与依据

| # | 改动 | 业界依据 | 会改变什么 |
|---|---|---|---|
| 1 | discovery 保留 `pdf_url`（OpenAlex 每个 location、Crossref `link`、arXiv 官方 PDF 路由），`pdf_url_for` 优先用它 | OpenAlex 官方：`pdf_url` 在只有落地页时为 null；`best_oa_location` 的 tie-breaker 第 3 条「有 pdf_url 的胜」 | 可读面数字（18/33 会变）、memo 的 Sources 链接 |
| 2 | `ArxivProvider` 加「距上次请求不足 3 秒则等待」 | arXiv API ToU：每 3 秒最多 1 次、单连接 | live 每次多等 ≤3 秒 |
| 3 | 缓存文件名加 `v1-` 格式前缀 | OxyMake（arXiv 2606.20989）：键格式升版应显式失效旧缓存 | 现存 5 个 `data/pdfs/*` 不再被命中（其中 2 个可无损改名） |
| 4 | memo 的 Scope 段写明选源规则 | arXiv 2609.26977：tie 规则属报告的一部分 | 只改文案 |

## 不做什么（边界）

- **不取 `oa_url`**：OpenAlex 文档明说它「可能是 PDF 也可能是落地页」，用它判可读会重踩同一个坑。只用 location 级的 `pdf_url`。
- **不扩到出版社/开放获取、不用 OpenAlex content API**：涉 key 与费用，独立立项（ADR-038 范围声明不变）。
- **不改 `verify_version` / `assign_tier` / `identity_key`**：`pdf_url` 只是地址，不是身份。`url` 仍是落地页，`doi`/`arxiv_id` 仍是身份。
- **不改 `SqlSourceVersionRepository.update` 的写入面**：仍只写 `local_path`，不顺手写 `pdf_url`。
- **不动 `pyproject.toml`**：无新依赖（httpx、PyMuPDF 已在）。
- **不改 `SqlEventRepository.list_by_run` 排序、不碰 `_buckets`**：既有禁令。

---

## Task 1：全文字段进入数据面（`pdf_url`）

### 涉及文件（按依赖顺序）

1. `src/research_os/domain/models.py`
   - `SourceVersion` 加 `pdf_url: str | None = None`（放在 `url` 之后、`authors` 之前？——放在 `arxiv_id` 之后更贴近地址语义）
   - `SourceCandidate` 加 `pdf_url: str | None = None`
2. `src/research_os/storage/tables.py`
   - `SourceVersionRow.pdf_url: Mapped[str | None] = mapped_column(Text, nullable=True)`
   - `SourceCandidateRow.pdf_url` 同上
3. `src/research_os/storage/database.py`
   - `_ADDED_COLUMNS`：`"source_versions"` 加 `"pdf_url": "TEXT"`；`"source_candidates"` 加 `"pdf_url": "TEXT"`
   - 注释保持「create_all 不会 ALTER 既有表」的原话，不新写理由
4. `src/research_os/storage/repositories.py`
   - `SqlSourceVersionRepository.create` / `_to_domain` 映射 `pdf_url`
   - `SqlSourceCandidateRepository.create_many` / `_to_domain` 映射 `pdf_url`
   - `update()` **不加**（见边界）
5. `src/research_os/sources/providers.py`
   - `parse_arxiv_atom`：`pdf_url=f"https://arxiv.org/pdf/{arxiv_id}"`（与 `pdf_url_for` 同一路由，官方文档确认 `/abs` ≠ PDF）
   - `parse_openalex_payload`：
     ```python
     pdf_url = (work.get("best_oa_location") or {}).get("pdf_url")
     if not pdf_url:
         for loc in work.get("locations") or []:
             pdf_url = (loc or {}).get("pdf_url")
             if pdf_url:
                 break
     ```
     `_SELECT` 加 `best_oa_location,locations`
   - `parse_crossref_payload`：从 `item["link"]` 取 `content-type == "application/pdf"` 的第一个 `URL`；`_SELECT` 加 `link`
6. `src/research_os/sources/resolver.py`
   - `_build_version`：`pdf_url=_first_non_empty(group, "pdf_url")`
7. `src/research_os/sources/fetch.py`
   - `pdf_url_for` 顺序：`version.pdf_url` → `arxiv_id` → arXiv DOI → `.pdf` 结尾的 `url` → `None`
   - 注释写明「`pdf_url` 优先是因为 provider 给的直链比我们猜的 DOI 形态更可靠」

### 测试（先红后绿）

| 文件 | 用例 | 断言 |
|---|---|---|
| `tests/unit/test_providers.py` | `test_openalex_pdf_url_is_kept_when_a_location_has_one` | `best_oa_location.pdf_url` 被取到；`oa_url` 为落地页时**不**被当成 pdf_url |
| 同上 | `test_openalex_works_without_a_pdf_route_have_no_pdf_url` | 全 null → `pdf_url is None`，`url` 仍是 doi.org |
| 同上 | `test_crossref_link_pdf_is_kept` | `link` 里 `application/pdf` 被取到；其他 content-type 被忽略 |
| `tests/unit/test_resolver.py`（若不存在则并入 `test_sources.py`） | `test_a_candidate_pdf_url_reaches_the_version` | candidate → version 后 `version.pdf_url` 等于候选值；多个候选取第一个非空 |
| `tests/unit/test_fetch.py` | `test_the_provider_pdf_url_wins_over_doi_guessing` | 一个 DOI 不可读、但带 `pdf_url` 的版本可读 |
| `tests/unit/test_repositories.py` | `test_pdf_url_round_trips` | create → get 后 `pdf_url` 一致 |

### 验证

```
"D:/Anaconda/envs/reOS/python.exe" -m pytest -o addopts="" -q --basetemp=.pytest_tmp_hd020_t1 tests/unit/test_providers.py tests/unit/test_fetch.py tests/unit/test_repositories.py
```

### 坑

- `_ADDED_COLUMNS` 的 DDL 只能是 `TEXT`（SQLite 无长度约束），与既有条目同风格。
- `SourceCandidateRow` 的 `raw` 是 JSON 列；不要把 `pdf_url` 塞进 `raw` 图省事——那会让「候选表没有该字段」的回归无法发现。
- OpenAlex 的 `locations` 可能不存在（旧快照），`work.get("locations") or []` 必须兜底。

---

## Task 2：arXiv 节流

### 改法

`src/research_os/sources/providers.py`：

```python
ARXIV_MIN_INTERVAL = 3.0  # arXiv API terms: one request every three seconds

class ArxivProvider:
    def __init__(self, client=None, timeout=DEFAULT_TIMEOUT, min_interval=ARXIV_MIN_INTERVAL,
                 clock=time.monotonic, sleep=time.sleep):
        ...
        self._last_call: float | None = None

    def search(self, query, limit):
        self._wait_for_terms()
        ...

    def _wait_for_terms(self) -> None:
        if self._last_call is not None:
            elapsed = self._clock() - self._last_call
            if elapsed < self._min_interval:
                self._sleep(self._min_interval - elapsed)
        self._last_call = self._clock()
```

**边界要说清**：实例级，只覆盖同一次 run 内的连续请求（一个 run 一个 provider 实例、2 个 query）。跨进程（两次 CLI run）不在其内——那由进程启动时间天然隔开，且没有状态可共享。这条写进注释与限制 27。

### 测试

`tests/unit/test_providers.py`：

- `test_the_second_arxiv_request_waits_for_the_terms`：fake clock 停在 10.0，第一次调用后不动，第二次搜索前应 sleep `3.0`；断言 sleep 参数为 3.0。
- `test_arxiv_does_not_wait_when_three_seconds_already_passed`：clock 推进到 14.0，第二次不 sleep。

测试用 `httpx.MockTransport` 提供固定 Atom，避免联网。

---

## Task 3：缓存键带格式版本

### 改法

`src/research_os/sources/fetch.py`：

```python
_CACHE_VERSION = "v1"  # bump when the key format changes; OxyMake does the same

def _cache_name(url: str) -> str:
    return f"{_CACHE_VERSION}-{_digest(url)[:16]}.pdf"
```

哈希不变，只加前缀——**因此现存文件可以无损改名，不需要重下**。

### 测试

- 现有 `test_two_rows_for_one_pdf_share_one_cache_file` 等断言「同名」的用例应继续通过（名字变了但相等关系不变）。
- 新增 `test_the_cache_name_carries_a_format_version`：断言 `_cache_name(url).startswith("v1-")`，并断言「改版本号会换名」——用 `monkeypatch.setattr(fetch, "_CACHE_VERSION", "v2")` 后名字不同。

### 运维（本机，不入库）

`data/pdfs/` 现存 5 个文件。能确定 URL 的两个可无损改名：

| 旧名 | 新名 | 依据 |
|---|---|---|
| `6a2744f248adefb2.pdf` | `v1-6a2744f248adefb2.pdf` | arXiv 2501.12981（缓存的 URL 摘要） |
| `563c7ae95b1e3aaa.pdf` | `v1-563c7ae95b1e3aaa.pdf` | arXiv 2205.08839 |

其余三个（`sv_0dc6f4b68fe5.pdf`、`sv_2bdf576982d3.pdf`、`sv_f06d5bbb7e4e.pdf`）是旧 `source_version_id` 命名，**无法反推 URL**，改名后不再被命中。它们是否删除由用户决定（本计划只报告、不代删——文件可能仍被手工核对用）。

### 坑

- 改名必须用 `-LiteralPath`，不要走通配符。
- 若改名时文件被占用（`WinError 5`），按「同名复制 + 保留旧文件」处理，不强制删除。

---

## Task 4：memo 写明选源规则

### 改法

`src/research_os/reporting/memo.py` 的 `_render_scope` live 分支，在 fetched/failed 那句之后追加一句（英文，与全文风格一致）：

> `Sources are read most-readable-first: a version with a resolvable PDF address is taken before one without, then publisher tier, year, and arXiv id / DOI / URL.`

必须与 `_deep_read_order` 的键**逐项对应**，不得写成「按相关性」这类编造。

### 测试

`tests/unit/test_memo_scope.py`：

- `test_the_scope_says_how_sources_were_chosen`：live 图含 `most-readable-first`；
- 既有 `test_a_local_run_keeps_the_no_live_search_line` 反向断言 local 不含该句（在既有用例里加一行即可）。

---

## 验收（逐条可查）

> 状态（2026-11-16 实施完毕）：Task 1–4 全部落地，测试 **475 → 487 passed / 477 → 489 collected**（新增 12 条：providers 7、resolver 1、fetch 2、repositories 1、memo 1）。缓存文件已无损改名并验证零请求命中。**联网复测也做了**（第 ⑨ 轮 `run_aeaad45142e9`）：33 / 30 / 33、`fetched 1 / failed 0` / COMPLETED / exit 0 / 275 s；同批可读面 **8 → 18（+10，零损失）**。多篇吞吐仍未测。

| # | 判据 | 查法 |
|---|---|---|
| 1 | `pdf_url` 从 provider 进到 `SourceVersion` 并往返 | `test_providers.py` + `test_repositories.py` |
| 2 | 有 `pdf_url` 的源排在无 `pdf_url` 的源之前 | 既有 `test_deep_read_order.py` + 新增 fetch 用例 |
| 3 | `oa_url` 不被当作可读地址 | `test_openalex_pdf_url_is_kept_when_a_location_has_one` |
| 4 | 同 run 内第二次 arXiv 请求等待 3 秒 | `test_the_second_arxiv_request_waits_for_the_terms` |
| 5 | 缓存名带 `v1-`，升级即换名 | `test_the_cache_name_carries_a_format_version` |
| 6 | memo 说明选源规则、本地运行不说明 | `test_the_scope_says_how_sources_were_chosen` |
| 7 | 测试基线上升且不退化 | 全量 `pytest`，记录 passed/skipped/collected |
| 8 | 三文件同步 | `architect.md`（ADR-038 补 pdf_url、限制 27 改口径）、`human_decision.md`（HD-020 → ACTIVE + 落地注）、`pyproject.toml` 不改 |

## 已知坑（本批次新增）

8. `pdf_url` 只是地址，不是身份：`identity_key`、`verified`、`source_tier` 都不变。若有人想「用 pdf_url 判重」，先读 `_version_key`——版本身份是 doi/arxiv/title，换地址不该产生第二个版本。
9. 节流是实例级：两次独立 CLI run 之间不共享 `_last_call`。别据此声称「跨 run 合规」。
10. 缓存改名是**不可逆的前缀添加**：`v1-` 只是前缀，哈希未重算，所以能无损改名；如果哪天改成重算哈希，就必须重新下载。

## 提交序列

> 实际按 **2 个提交**落地（不是 5 个）：四个任务的代码与测试同批改完，按任务拆开会让中间提交跑不过测试（`test_memo_scope` 与 `test_providers` 互相独立，但 `fetch` 一个文件同时承载 Task 1 与 Task 3）。可审计性由测试名承担，不由提交粒度承担。

1. `feat(live): keep the full-text address, respect arXiv's rate terms, version the cache key`（Task 1–4 的代码 + 12 条用例）
2. `docs(arch): record HD-020 and what its changes did not get to verify`（三文件 + 评估报告 §8 + 本计划）

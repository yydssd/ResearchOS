# P2 收口：取回全文 + 一条命令端到端 实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把计划 §14 / §31-Week-2 交付物 `Question → live search → verified works → **deep read selected sources**` 的最后一环补上：让已核验的 work 能取回全文、被读入现有流水线，并由**一条命令**产出 memo；同时让 memo 的「检索范围」段落如实描述这次检索，而不是继续印 Week-1 的硬编码句子。

**Architecture:** 三层各加一段，不改既有语义：
① `sources/fetch.py`——按标识符定位 PDF、下载、落盘缓存、算摘要，失败分类；
② `orchestration/supervisor.py`——新增 `run_deep_read`，**只消费本 run 已发现的 `SourceVersion`**，把切片的后半段（抽取→主张→矛盾→memo）抽成 `_synthesize` 供两个入口共用；
③ `reporting/memo.py`——`RunGraph` 增加检索/取回两组事实，Scope 与 Gaps 两段按事实渲染。

**Tech Stack:** Python 3.12 / Pydantic v2 / SQLAlchemy 2 / SQLite / pytest / httpx（`MockTransport`）/ PyMuPDF。解释器 `D:/Anaconda/envs/reOS/python.exe`。

**计划依据：** `ResearchOS-Implementation-Plan.md` §14（P2 验收）、§31 Week 2 交付物、§36 Definition of Done（单命令）。
**回归基线：** `452 collected / 450 passed / 2 skipped`（2026-11-16 实测）。本计划只允许新增用例，不允许既有用例消失。
**前置**：`human_decision.md` HD-018、`architect.md` 已知限制 24。

---

## 关键决策（写死，实现中不得变通）

| # | 决策 | 理由 |
|---|---|---|
| D1 | **live 流程复用 discovery 已经落库的 `SourceVersion`，不新建 work** | `run_vertical_slice` 对每条本地路径 `ResearchWork(...)+make_source_version(verified=True)`（`supervisor.py:367-370`）。若把取回的 PDF 当普通本地路径喂进去，同一篇论文会变成**第二个 work、第二个 version**，「已核验的身份」当场作废，memo 的 Sources 段也会重复列同一篇 |
| D2 | **`run_vertical_slice` 保持原样，另开 `run_deep_read`** | `tests/integration/test_vertical_slice.py` 的 3 条用例与 `--source` 入口都依赖当前签名；改签名会让「一条命令」和「本地文件」两条路纠缠不清 |
| D3 | **只取 arXiv 能定位的 PDF**；其余来源记 `unsupported`，不假装读过 | Crossref/OpenAlex 的开放获取链接形态不一（出版社落地页、PDF 直链、需要登录），这一版把它们当 P7 的输入。**宁可少读，不可假读**（ADR-017 同一原则） |
| D4 | **缓存键是 `source_version_id`，命中即不发请求** | sv id 在一次 discovery 内稳定；用它做键可以避免「同一篇换版本号重新下载」。测试要能把「第二次没有网络调用」写成断言，否则缓存只是口头承诺 |
| D5 | **不新增 `FailureType` 取值，只新增一个普通事件 `SOURCE_FETCHED`** | 取不到全文是失败，用既有 `NETWORK_ERROR` / `SOURCE_UNAVAILABLE` / `PDF_PARSE_ERROR` 分类；取到了不是失败，按 `METHOD_*` 那批普通事件的先例处理（`enums.py:125-128` 的注释） |
| D6 | **不加 `ResearchBudget` 字段**，改用**既有的** `sources_deep_read` 计数器（当前全仓库零写入点，`exceeded()` 却在读它） | `models.py:285` 早就有这个计数器，`exceeded():293` 也在读它，但从来没有一处写。取回路径正好是它等的那个写入点；新加一个 `sources_fetched` 会造出两个同义计数器 |
| D7 | **memo 的 Scope 段按「有没有 discovery 事件」分支** | 本地文件运行说「no live search」是**真话**，不能为了统一措辞把它删掉；只有真检索过才换成事实描述 |
| D8 | **`--live` 与 `--source` 互斥，冲突直接非零退出** | 两者混用会各自建 work，正是 D1 要防的重复。静默取其一等于让调用方猜 |

---

## 文件结构

| 文件 | 责任 | 本计划改动 |
|---|---|---|
| `src/research_os/sources/fetch.py` | 新增：PDF 定位 / 下载 / 缓存 / 摘要 | 全新模块 |
| `src/research_os/storage/repositories.py` | 双向映射 | `SqlSourceVersionRepository.update`（只写 `local_path`）+ 协议声明 |
| `src/research_os/orchestration/supervisor.py` | 编排 | 抽出 `_synthesize`；新增 `run_deep_read`；`SOURCE_DISCOVERED` payload 补 `providers` |
| `src/research_os/domain/enums.py` | 事件类型 | 新增 `SOURCE_FETCHED`（普通事件） |
| `src/research_os/reporting/memo.py` | 渲染 | `RunGraph` 加 `discovery_stats` / `fetch_stats`；Scope 与 Gaps 两段 |
| `src/research_os/cli.py` | 命令入口 | `run --live` / `--max-sources`；互斥与退出码 |
| `.gitignore` | 运行产物 | 加 `data/pdfs/` |
| `architect.md` | ADR 与限制 | ADR-038；关闭已知限制 24；维护记录 |

---

### Task 1: `sources/fetch.py`（离线可测的取回层）

**Files:**
- Create: `src/research_os/sources/fetch.py`
- Create: `tests/unit/test_fetch.py`
- Modify: `.gitignore`

- [ ] **Step 1: 写会失败的测试**

新建 `tests/unit/test_fetch.py`：

```python
"""The fetch layer exists so a verified work can be read, and so that "we could
not read it" stays a typed outcome instead of an empty memo section."""

import hashlib

import httpx
import pytest

from research_os.domain.enums import FailureType
from research_os.domain.models import SourceType, SourceVersion
from research_os.sources.fetch import PdfFetchError, fetch_pdf, pdf_url_for


def _version(arxiv_id: str = "2409.19479", url: str | None = None) -> SourceVersion:
    return SourceVersion(
        work_id="w1", source_type=SourceType.PDF, title="A paper", arxiv_id=arxiv_id, url=url
    )


def _pdf_bytes(text: str = "Our method achieves 39.18 dB PSNR on SIDD.") -> bytes:
    import fitz

    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    data = doc.tobytes()
    doc.close()
    return data


def _client(handler) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_arxiv_id_maps_to_its_pdf_url():
    assert pdf_url_for(_version()) == "https://arxiv.org/pdf/2409.19479"


def test_a_version_with_no_pdf_route_reports_none():
    """A DOI landing page is not a PDF. Returning a URL here would make the
    caller believe it can read the work."""
    assert pdf_url_for(SourceVersion(work_id="w", source_type=SourceType.WEB, title="t")) is None


def test_fetch_writes_the_file_and_returns_the_digest(tmp_path):
    payload = _pdf_bytes()
    out = fetch_pdf(
        _version(), tmp_path, client=_client(lambda r: httpx.Response(200, content=payload))
    )
    assert out.path.read_bytes() == payload
    assert out.sha256 == hashlib.sha256(payload).hexdigest()
    assert out.size_bytes == len(payload)


def test_second_fetch_reuses_the_cache_without_touching_the_network(tmp_path):
    """If the cache is not observable from outside, it is decoration."""
    payload = _pdf_bytes()
    # Bind one version: a second `_version()` mints a new id, which is a different
    # cache key — a miss, and a test that would pass only by accident.
    version = _version()
    first = fetch_pdf(version, tmp_path, client=_client(lambda r: httpx.Response(200, content=payload)))

    def no_network(request):
        raise AssertionError(f"network hit for a cached file: {request.url}")

    second = fetch_pdf(version, tmp_path, client=_client(no_network))
    assert second.sha256 == first.sha256


def test_a_404_is_source_unavailable_not_network_error(tmp_path):
    with pytest.raises(PdfFetchError) as info:
        fetch_pdf(_version("0000.00000"), tmp_path, client=_client(lambda r: httpx.Response(404)))
    assert info.value.failure_type == FailureType.SOURCE_UNAVAILABLE


def test_html_instead_of_pdf_is_rejected(tmp_path):
    """arXiv answers some ids with an HTML landing page. Saving it as a `.pdf`
    makes the loader fail later with a parse error, blaming the wrong stage."""
    body = b"<!doctype html><html><body>not a paper</body></html>"
    with pytest.raises(PdfFetchError) as info:
        fetch_pdf(_version(), tmp_path, client=_client(lambda r: httpx.Response(200, content=body)))
    assert info.value.failure_type == FailureType.SOURCE_UNAVAILABLE


def test_an_oversized_body_is_rejected_before_it_is_written(tmp_path):
    payload = b"%PDF" + b"0" * 4_000
    version = _version()  # bind it: every `_version()` call mints a fresh id
    with pytest.raises(PdfFetchError) as info:
        fetch_pdf(
            version,
            tmp_path,
            client=_client(lambda r: httpx.Response(200, content=payload)),
            max_bytes=1_000,
        )
    assert info.value.failure_type == FailureType.SOURCE_UNAVAILABLE
    assert not (tmp_path / f"{version.id}.pdf").exists()


def test_a_transport_error_is_a_network_error(tmp_path):
    def boom(request):
        raise httpx.ConnectError("offline", request=request)

    with pytest.raises(PdfFetchError) as info:
        fetch_pdf(_version(), tmp_path, client=_client(boom))
    assert info.value.failure_type == FailureType.NETWORK_ERROR
```

- [ ] **Step 2: 跑它，确认全红**

```bash
"D:/Anaconda/envs/reOS/python.exe" -m pytest -o addopts="" -q --basetemp=.pytest_tmp_p2_t1 tests/unit/test_fetch.py
```

预期：`ModuleNotFoundError: research_os.sources.fetch`（收集阶段就红），而不是断言失败。

- [ ] **Step 3: 实现 `sources/fetch.py`**

```python
"""Fetch the full text of a discovered work (plan §14, §31 Week 2).

Only a source we can address by identifier is fetched: an arXiv id maps to one
PDF URL, and anything else returns None. That `None` is the point — a DOI
landing page is not a document, and pretending otherwise would put a web page
into the evidence chain.

Failures are typed, never swallowed: "we could not read this paper" and "we
read it and found nothing" must not look the same to the caller.
"""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass
from pathlib import Path

import httpx

from research_os.domain.enums import FailureType
from research_os.domain.models import SourceVersion

CACHE_DIRNAME = "pdfs"
DEFAULT_CACHE = Path("data") / CACHE_DIRNAME
MAX_BYTES = 40_000_000
TIMEOUT = 30.0
_PDF_MAGIC = b"%PDF"


@dataclass(frozen=True)
class PdfFetched:
    source_version_id: str
    url: str
    path: Path
    sha256: str
    size_bytes: int


class PdfFetchError(Exception):
    def __init__(self, failure_type: FailureType, message: str) -> None:
        super().__init__(message)
        self.failure_type = failure_type


def pdf_url_for(version: SourceVersion) -> str | None:
    """The one address we know how to read. `arxiv_id` wins over `url` because
    the record's `url` may point at an abstract page while the id never does."""
    if version.arxiv_id:
        return f"https://arxiv.org/pdf/{version.arxiv_id}"
    if version.url and version.url.lower().endswith(".pdf"):
        return version.url
    return None


def _digest(path: Path) -> str:
    sha = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            sha.update(block)
    return sha.hexdigest()


def fetch_pdf(
    version: SourceVersion,
    cache_dir: Path | str = DEFAULT_CACHE,
    client: httpx.Client | None = None,
    max_bytes: int = MAX_BYTES,
    timeout: float = TIMEOUT,
) -> PdfFetched:
    url = pdf_url_for(version)
    if url is None:
        raise PdfFetchError(
            FailureType.SOURCE_UNAVAILABLE,
            f"{version.id}: no addressable PDF (doi={version.doi}, url={version.url})",
        )

    destination = Path(cache_dir) / f"{version.id}.pdf"
    if destination.exists() and destination.stat().st_size > 0:
        return PdfFetched(
            source_version_id=version.id,
            url=url,
            path=destination,
            sha256=_digest(destination),
            size_bytes=destination.stat().st_size,
        )

    destination.parent.mkdir(parents=True, exist_ok=True)
    owned = client is None
    session = client or httpx.Client(timeout=timeout, follow_redirects=True)
    try:
        try:
            response = session.get(url)
        except httpx.HTTPError as exc:
            raise PdfFetchError(FailureType.NETWORK_ERROR, f"{version.id}: {exc}") from exc
        if response.status_code != 200:
            raise PdfFetchError(
                FailureType.SOURCE_UNAVAILABLE, f"{version.id}: HTTP {response.status_code}"
            )
        body = response.content
        if len(body) > max_bytes:
            raise PdfFetchError(
                FailureType.SOURCE_UNAVAILABLE, f"{version.id}: {len(body)} bytes over the {max_bytes} cap"
            )
        if not body.startswith(_PDF_MAGIC):
            raise PdfFetchError(
                FailureType.SOURCE_UNAVAILABLE, f"{version.id}: body is not a PDF"
            )
        # Write beside the target and rename, so an interrupted download never
        # leaves a truncated `.pdf` that the cache would happily reuse.
        partial = destination.with_suffix(".part")
        partial.write_bytes(body)
        os.replace(partial, destination)
        return PdfFetched(
            source_version_id=version.id,
            url=url,
            path=destination,
            sha256=hashlib.sha256(body).hexdigest(),
            size_bytes=len(body),
        )
    finally:
        if owned:
            session.close()
```

- [ ] **Step 4: 跑绿**

```bash
"D:/Anaconda/envs/reOS/python.exe" -m pytest -o addopts="" -q --basetemp=.pytest_tmp_p2_t1b tests/unit/test_fetch.py
```

预期：`8 passed`。

- [ ] **Step 5: `.gitignore` 加运行产物**

在 `# Project runtime artifacts` 段（`research_os.db` / `reports/` 之后）加一行：

```text
data/pdfs/
```

理由：取回的 PDF 是可再下载的派生物，和 `.holdout_cache/` 同类；不进版本控制，否则 `git status` 永远脏。

- [ ] **Step 6: 提交**

```bash
git add src/research_os/sources/fetch.py tests/unit/test_fetch.py .gitignore
git commit -m "feat(sources): fetch the full text of an addressable work

Only arXiv ids and .pdf URLs are fetchable; everything else reports a typed
SOURCE_UNAVAILABLE instead of being silently skipped. Cache hit is asserted by
making the second call fail the test if it touches the network."
```

---

### Task 2: `SqlSourceVersionRepository.update`（把 `local_path` 落库）

**Files:**
- Modify: `src/research_os/storage/repositories.py:69-77`（协议）与 `:209-267`（实现）
- Test: `tests/unit/test_repositories.py`（追加）

- [ ] **Step 1: 写会失败的测试**

在 `tests/unit/test_repositories.py` 末尾追加：

```python
def test_source_version_local_path_survives_a_round_trip(db):
    """After a deep read, the memo prints `local_path or url`. If the path only
    lives in memory, a second `report` call shows the URL of a page nobody read."""
    with session_scope() as s:
        work = ResearchWork(canonical_title="W")
        SqlWorkRepository(s).create(work)
        sv = SourceVersion(work_id=work.id, source_type=SourceType.PDF, title="W.pdf")
        SqlSourceVersionRepository(s).create(sv, run_id="run-1")
        sv.local_path = "data/pdfs/sv_1.pdf"
        SqlSourceVersionRepository(s).update(sv)

    with session_scope() as s:
        rows = SqlSourceVersionRepository(s).list_by_run("run-1")
        assert [r.local_path for r in rows] == ["data/pdfs/sv_1.pdf"]


def test_update_leaves_the_verification_fields_alone(db):
    """`update` exists for one caller today. Writing `verified` from a domain
    object that was built before verification would silently un-verify a source."""
    with session_scope() as s:
        work = ResearchWork(canonical_title="W")
        SqlWorkRepository(s).create(work)
        sv = SourceVersion(work_id=work.id, source_type=SourceType.PDF, title="W.pdf", verified=True)
        SqlSourceVersionRepository(s).create(sv, run_id="run-2")
        sv.local_path = "x.pdf"
        SqlSourceVersionRepository(s).update(sv)

    with session_scope() as s:
        rows = SqlSourceVersionRepository(s).list_by_run("run-2")
        assert rows[0].verified is True
```

- [ ] **Step 2: 跑它并看到红**

预期：`AttributeError: 'SqlSourceVersionRepository' object has no attribute 'update'`。

- [ ] **Step 3: 实现**

协议块（`repositories.py:69-77`）追加一行：

```python
    def update(self, sv: SourceVersion) -> SourceVersion: ...
```

实现（`SqlSourceVersionRepository` 内，`create` 之后）：

```python
    def update(self, sv: SourceVersion) -> SourceVersion:
        """Persist `local_path` only. This method exists for the deep-read path,
        which attaches a downloaded file to an already-verified version; writing
        every field back would let a stale domain object overwrite the
        verification state that discovery just established."""
        row = self._s.get(t.SourceVersionRow, sv.id)
        if row is None:
            raise KeyError(f"source version {sv.id} not found")
        row.local_path = sv.local_path
        return sv
```

- [ ] **Step 4: 跑绿 + 全量**

```bash
"D:/Anaconda/envs/reOS/python.exe" -m pytest -o addopts="" -q --basetemp=.pytest_tmp_p2_t2 tests/unit/test_repositories.py
"D:/Anaconda/envs/reOS/python.exe" -m pytest -o addopts="" -q --basetemp=.pytest_tmp_p2_t2b
```

预期：先 `passed`，全量为 `452 + 10 passed`（Task 1 的 8 条 + 本条 2 条）。

- [ ] **Step 5: 提交**

```bash
git add src/research_os/storage/repositories.py tests/unit/test_repositories.py
git commit -m "feat(storage): let a fetched path be written back to a source version

Only local_path is written, so a domain object built before verification cannot
overwrite the verified flag discovery established."
```

---

### Task 3: `run_deep_read`（复用已发现的版本，不新建 work）

**Files:**
- Modify: `src/research_os/orchestration/supervisor.py`（`run_source_discovery` payload、`run_vertical_slice` 抽 `_synthesize`、新增 `run_deep_read`）
- Modify: `src/research_os/domain/enums.py:114-131`（新增 `SOURCE_FETCHED`）
- Test: `tests/integration/test_deep_read.py`（新建）

- [ ] **Step 1: 写会失败的测试**

新建 `tests/integration/test_deep_read.py`：

```python
"""A discovered work must keep its identity when its full text is read. The
slice path creates a work per local file; the live path must not."""

from pathlib import Path

import httpx
import pytest

from research_os.domain.enums import EventType, RunStatus
from research_os.orchestration.supervisor import Supervisor
from research_os.sources.providers import build_providers
from research_os.storage import tables as t
from research_os.storage.database import session_scope
from research_os.storage.repositories import (
    SqlEvidenceRepository,
    SqlEventRepository,
    SqlRunRepository,
    SqlSourceVersionRepository,
)


def _pdf_bytes(text: str) -> bytes:
    import fitz

    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    data = doc.tobytes()
    doc.close()
    return data


def _handler(text: str, calls: list[str] | None = None):
    def handle(request):
        if calls is not None:
            calls.append(str(request.url))
        return httpx.Response(200, content=_pdf_bytes(text))

    return httpx.MockTransport(handle)


FIXTURES = Path(__file__).parents[1] / "fixtures" / "source_candidates"
QUESTION = "Does spatial conditioning help restoration?"
# 79 chars and a full stop: the extractor drops sentences under 60 chars as
# fragments (`_MIN_EVIDENCE_CHARS`), so a shorter line would yield no evidence
# and hide a real break.
_TEXT = "Our method achieves 39.18 dB PSNR on SIDD and improves Rain100H by 0.42 dB."


def _always_404() -> httpx.MockTransport:
    return httpx.MockTransport(lambda request: httpx.Response(404))


def test_deep_read_keeps_the_discovered_version_and_creates_no_second_work(db, tmp_path):
    """One paper, one work. The slice path would have made a second one here."""
    with session_scope() as s:
        sup = Supervisor(s, providers=build_providers(["fixture"], fixture_dir=FIXTURES))
        run = sup.create_run(QUESTION)
        sup.run_source_discovery(run.id, limit=5, max_queries=1)
        candidates = SqlSourceVersionRepository(s).list_by_run(run.id)
        works_before = s.query(t.WorkRow).count()
        # Measured on this fixture: 5 verified versions over 4 works, and exactly
        # one of them carries an arXiv id. The other four are DOI landing pages
        # on purpose — they must not be read, and must not be dropped either.
        target = next(v for v in candidates if v.verified and v.arxiv_id)
        result = sup.run_deep_read(
            run.id,
            [target.id],
            cache_dir=tmp_path,
            reports_dir=tmp_path,
            client=httpx.Client(transport=_handler(_TEXT)),
        )

        versions = SqlSourceVersionRepository(s).list_by_run(run.id)
        assert len(versions) == len(candidates)             # 没有新增 version
        assert s.query(t.WorkRow).count() == works_before    # 没有新增 work
        assert [v.local_path for v in versions if v.id == target.id] == [
            str(tmp_path / f"{target.id}.pdf")
        ]
        assert all(v.local_path is None for v in versions if v.id != target.id)
        assert result["status"] == RunStatus.COMPLETED.value
        stored = SqlRunRepository(s).get(run.id)
        assert stored.budget.sources_deep_read == 1, "the deep-read counter must count what it read"
        assert SqlEvidenceRepository(s).list_by_source(target.id)
```

```python
def test_unreadable_sources_are_named_failures_not_a_silent_skip(db, tmp_path):
    """Four fixture versions are DOI landing pages and one arXiv id 404s. None of
    them may become "no evidence found" — each is a failure carrying its reason."""
    with session_scope() as s:
        sup = Supervisor(s, providers=build_providers(["fixture"], fixture_dir=FIXTURES))
        run = sup.create_run(QUESTION)
        sup.run_source_discovery(run.id, limit=5, max_queries=1)
        versions = [v for v in SqlSourceVersionRepository(s).list_by_run(run.id) if v.verified]
        assert len(versions) == 5, "fixture shape changed; re-measure before editing asserts"
        result = sup.run_deep_read(
            run.id,
            [v.id for v in versions],
            cache_dir=tmp_path,
            client=httpx.Client(transport=_always_404()),
        )
        events = SqlEventRepository(s).list_by_run(run.id)
        fetch_failures = [
            e
            for e in events
            if e.event_type == EventType.FAILURE and (e.payload or {}).get("stage") == "fetch"
        ]
        assert len(fetch_failures) == len(versions)         # each source, one reason
        assert result["status"] == RunStatus.FAILED.value   # 一篇都没读到
        assert result["fetched"] == 0
        assert SqlRunRepository(s).get(run.id).budget.sources_deep_read == 0
        # 失败也要交出报告：CLI 会打印这个路径，缺键就是 KeyError（Task 6 实测）
        assert Path(result["report_path"]).exists()
        assert "could not be read" in result["memo"]


def test_readable_versions_win_against_the_tier_order(db, tmp_path):
    """官方版本按 tier 排在前，但多带 DOI、没有 PDF 路由。上限只给 1 时，
    纯 tier 排序会一篇都读不到（Task 6 实测 3/3 全失败）。可读性必须排在 tier 之前。"""
    with session_scope() as s:
        sup = Supervisor(s, providers=build_providers(["fixture"], fixture_dir=FIXTURES))
        run = sup.create_run(QUESTION)
        sup.run_source_discovery(run.id, limit=5, max_queries=1)
        versions = [v for v in SqlSourceVersionRepository(s).list_by_run(run.id) if v.verified]
        result = sup.run_deep_read(
            run.id,
            [v.id for v in versions],
            max_sources=1,
            cache_dir=tmp_path,
            reports_dir=tmp_path,
            client=httpx.Client(transport=_handler(_TEXT)),
        )
        assert (result["fetched"], result["failed"]) == (1, 0)
        read = [v for v in SqlSourceVersionRepository(s).list_by_run(run.id) if v.local_path]
        assert len(read) == 1 and read[0].arxiv_id == "2310.10123"
```

```python
def test_a_cached_second_read_makes_no_request(db, tmp_path):
    calls: list[str] = []
    with session_scope() as s:
        sup = Supervisor(s, providers=build_providers(["fixture"], fixture_dir=FIXTURES))
        run = sup.create_run(QUESTION)
        sup.run_source_discovery(run.id, limit=5, max_queries=1)
        target = next(v for v in SqlSourceVersionRepository(s).list_by_run(run.id) if v.arxiv_id)
        sup.run_deep_read(run.id, [target.id], cache_dir=tmp_path, reports_dir=tmp_path,
                          client=httpx.Client(transport=_handler(_TEXT, calls)))
        sup.run_deep_read(run.id, [target.id], cache_dir=tmp_path, reports_dir=tmp_path,
                          client=httpx.Client(transport=_handler(_TEXT, calls)))
        assert len(calls) == 1
```

夹具实测（2026-11-16 用 `build_providers(["fixture"], fixture_dir=tests/fixtures/source_candidates)` 跑 `run_source_discovery(limit=5, max_queries=1)`）：**candidates 5、works 4、verified 5、unverified 0**，其中只有 `sv_a57cbaf0a5b8`（arXiv `2310.10123`）有 PDF 路由，其余 4 条是 DOI 落地页（`10.1007/978-3-031-73661-2_19`、`10.52202/075280-3121`、`10.1109/cvpr52688.2022.00564`、`10.1109/cvpr52688.2022.01693`）。**因此：取回成功路径只能用那一条 arXiv 版本；「读不到」路径用那 4 条 DOI 版本 + 一条 404。** 不要把 DOI 版本当可读源写进用例——那会测出一个假的成功。一份新夹具文件都不需要。

- [ ] **Step 2: 跑它并看到红**

预期：`AttributeError: 'Supervisor' object has no attribute 'run_deep_read'`。

- [ ] **Step 3: 实现**

3a. `enums.py` 的 `EventType` 里，紧接 `SOURCE_VERIFIED` 之后加：

```python
    # Ordinary event: a source was read, not a thing that broke.
    SOURCE_FETCHED = "SOURCE_FETCHED"
```

3b. `run_source_discovery` 的 `SOURCE_DISCOVERED` payload（`supervisor.py:299-306`）补一项，供 memo 如实描述检索——`providers` 是该方法里的局部变量，**直接内联**，不要为它往实例上挂状态：

```python
                "providers": [p.name for p in providers],
```

（`ArxivProvider.name = "arxiv"`、`CrossrefProvider.name = "crossref"`、`OpenAlexProvider.name = "openalex"`、`FixtureProvider.name = "fixture"`，见 `providers.py:131/197/246/272`。测试里断言「非空列表」即可，不要断言具体名字。）

同一件事也适用于 3d 返回的 dict：`run_source_discovery` 的返回值不包含 `providers`，只有事件 payload 有——memo 从事件读，CLI 从返回值读，两者各自取自己那份。

3c. 把 `run_vertical_slice` 里从 `# Chunks are persisted before extraction` 起到函数末尾整段抽出为 `_synthesize(self, run, question, chunks, reports_dir: Path | None = None)`，`run_vertical_slice` 末尾改为 `return self._synthesize(run, question, all_chunks, reports_dir=reports_dir)`。**抽出的代码逐字搬，不改任何逻辑**——这一步的唯一目的是让两个入口共用后半段。

起点比「`# 2) evidence extraction`」**再往前两行**：`SqlChunkRepository.create_many(all_chunks)` 必须在抽取前落库（ADR-015：`Evidence.chunk_id` 指向未持久化的块，追溯链在进程结束即断）。把这一步留在 `run_vertical_slice` 里，`run_deep_read` 就得自己重复一遍同样的持久化——重复的那份迟早与这份不同。搬进 `_synthesize` 后两个入口都自动满足 ADR-015。方法体里 `all_chunks` 统一改名 `chunks`（对应新形参）。

`reports_dir` **必须跟着搬**：`supervisor.py:643` 的 `out_dir = reports_dir or DEFAULT_REPORTS_DIR` 决定 memo 落在哪，漏掉它会把既有垂直切片用例（传 `reports_dir=tmp_path`）的报告写进仓库 `reports/`，用例的 `report_path` 断言随即失败。

3d. 新增：

```python
    def run_deep_read(
        self,
        run_id: str,
        source_version_ids: list[str],
        cache_dir: Path | str | None = None,
        client: httpx.Client | None = None,
        max_sources: int | None = None,
        reports_dir: Path | None = None,
    ) -> dict[str, Any]:
        """Read the full text of already-discovered sources (plan §14).

        Consumes the versions discovery persisted — it never registers a new
        work, because a second work for the same paper destroys the identity
        the run just verified. Readable first (arXiv), then tier, year, id, so
        two runs over the same input read the same sources in the same order.
        """
        run = SqlRunRepository(self._session).get(run_id)
        if run is None:
            raise KeyError(f"run {run_id} not found")
        question = SqlQuestionRepository(self._session).get(run.question_id)
        assert question is not None

        repo = SqlSourceVersionRepository(self._session)
        versions = [repo.get(vid) for vid in source_version_ids]
        versions = [v for v in versions if v is not None and v.verified]
        # Readable first: an official-publication version usually carries a DOI and
        # no PDF route, so tier order alone spent the whole cap on sources that
        # cannot be read (measured in Task 6: 3 of 3 failed that way).
        versions.sort(key=lambda v: (
            0 if v.arxiv_id else 1,
            v.source_tier.value if v.source_tier else "zz",
            v.year or 0,
            v.id,
        ))
        # The cap is the *remaining* allowance, not the raw setting: a run that
        # already read 20 sources must not read 20 more because a caller asked
        # for 20. Zero remaining selects nothing and falls into the existing
        # "no readable sources" failure path at the bottom of this method.
        remaining = max(run.budget.max_sources_deep_read - run.budget.sources_deep_read, 0)
        limit = min(max_sources or settings.max_sources_deep_read, remaining)
        selected = versions[:limit]
        if not selected:
            self._log(
                run.id, EventType.BUDGET_EXCEEDED, "no deep-read allowance left",
                {"sources_deep_read": run.budget.sources_deep_read},
                failure_type=FailureType.BUDGET_EXCEEDED,
            )

        self._transition(run, RunStatus.RESEARCHING, "deep-read")
        self._check_budget(run)
        chunks: list[Any] = []
        fetched = failed = 0
        for version in selected:
            try:
                outcome = fetch_pdf(version, cache_dir or DEFAULT_CACHE, client=client)
            except PdfFetchError as exc:
                failed += 1
                self._log(
                    run.id, EventType.FAILURE, f"fetch failed: {version.title}: {exc}",
                    {"source_version_id": version.id, "stage": "fetch"},
                    failure_type=exc.failure_type,
                )
                run.warnings.append(f"FETCH_FAILED {version.id}: {exc}")
                SqlRunRepository(self._session).update(run)
                continue
            version.local_path = str(outcome.path)
            repo.update(version)
            self._log(
                run.id, EventType.SOURCE_FETCHED, f"fetched: {version.title}",
                {"source_version_id": version.id, "url": outcome.url,
                 "sha256": outcome.sha256, "size_bytes": outcome.size_bytes},
            )
            try:
                pages = load_pdf(outcome.path)
            except DocumentLoadError as exc:
                failed += 1
                self._log(run.id, EventType.FAILURE, str(exc), {"source_version_id": version.id, "stage": "fetch"},
                          failure_type=exc.failure_type)
                continue
            chunks.extend(chunk_pages(pages, version.id))
            fetched += 1
            # The counter `ResearchBudget.exceeded()` reads has never had a writer.
            # This is it — and it is incremented only after the text actually
            # parsed, so "counted" means "read", not "requested".
            run.budget.sources_deep_read += 1
            SqlRunRepository(self._session).update(run)

        self._log(
            run.id, EventType.SOURCE_FETCHED, f"fetched {fetched} of {len(selected)}",
            {"fetched": fetched, "failed": failed, "selected": len(selected), "summary": True},
        )
        if not chunks:
            self._transition(run, RunStatus.FAILED, "no readable sources")
            self._log(run.id, EventType.TASK_FAILED, "no fetched source could be read",
                      failure_type=FailureType.SOURCE_UNAVAILABLE)
            # A failed run still owes the caller a report: "nothing was read, and
            # here is why" is a result, not an exception. Returning no
            # `report_path` made the CLI die on a KeyError (measured, Task 6).
            memo = build_memo_from_run(self._session, run.id) or ""
            out_dir = reports_dir or DEFAULT_REPORTS_DIR
            out_dir.mkdir(parents=True, exist_ok=True)
            report_path = out_dir / f"{run.id}.md"
            report_path.write_text(memo, encoding="utf-8")
            return {
                "run_id": run.id, "status": run.status.value, "memo": memo,
                "report_path": str(report_path), "fetched": 0, "failed": failed,
            }
        # `_synthesize` returns run_id/status/memo/report_path only; the caller
        # needs the fetch tallies too, so merge instead of re-deriving them.
        result = self._synthesize(run, question, chunks, reports_dir=reports_dir)
        result.update({"fetched": fetched, "failed": failed})
        return result
```

3e. 顶部 import 补 `from research_os.sources.fetch import DEFAULT_CACHE, PdfFetchError, fetch_pdf` 与 `load_pdf`；`settings` 已在模块内可用（`create_run` 用了 `settings.max_cost_usd`）。

- [ ] **Step 4: 跑绿 + 全量**

```bash
"D:/Anaconda/envs/reOS/python.exe" -m pytest -o addopts="" -q --basetemp=.pytest_tmp_p2_t3 tests/integration/test_deep_read.py
"D:/Anaconda/envs/reOS/python.exe" -m pytest -o addopts="" -q --basetemp=.pytest_tmp_p2_t3b tests/integration/test_vertical_slice.py
"D:/Anaconda/envs/reOS/python.exe" -m pytest -o addopts="" -q --basetemp=.pytest_tmp_p2_t3c
```

**关键判据**：`test_vertical_slice.py` 必须一条不少并且全绿——这是 `_synthesize` 抽取「逐字搬」的证据。若它变红，说明搬的时候改了逻辑，回退重抽。

- [ ] **Step 5: 提交**

```bash
git add src/research_os/orchestration/supervisor.py src/research_os/domain/enums.py tests/integration/test_deep_read.py
git commit -m "feat(orch): read discovered sources without duplicating their works

The slice path creates a work per local file; the live path consumes the
version discovery already registered. Both share _synthesize, moved verbatim."
```

---

### Task 4: CLI `run --live`（一条命令）

**Files:**
- Modify: `src/research_os/cli.py:26-40`、`:166-170`
- Test: `tests/unit/test_cli_run_live.py`（新建）

- [ ] **Step 1: 写会失败的测试**

```python
import pytest

from research_os.cli import main
from research_os.config import settings


def test_live_and_source_together_is_refused(capsys):
    """Mixing them builds a work twice for one paper. Refusing is cheaper than
    reconciling duplicates later."""
    code = main(["run", "--question", "q", "--live", "--source", "x.md"])
    assert code == 2
    assert "--live" in capsys.readouterr().err


def test_live_without_a_provider_fails_loudly(capsys, monkeypatch):
    # `settings` is a module-level singleton built at import time, so an env var
    # set inside a test would never reach it. Patch the object, and read the
    # check before `init_db()` so a refusal never touches a database file.
    monkeypatch.setattr(settings, "search_providers", "")
    code = main(["run", "--question", "q", "--live"])
    assert code == 2
    assert "provider" in capsys.readouterr().err.lower()
```

- [ ] **Step 2: 跑它并看到红**

预期：`--live` 还没注册，argparse 报 `unrecognized arguments: --live` 并 `SystemExit(2)`；两条用例都**报错而不是断言失败**，这就是红（`pytest` 会标成 error，不是 pass）。

- [ ] **Step 3: 实现**

`run` 子命令加两个参数：

```python
    p_run.add_argument("--live", action="store_true",
                       help="discover, verify, fetch and read; needs network and search providers")
    p_run.add_argument("--max-sources", type=int, default=None,
                       help="cap on sources read (default: settings.max_sources_deep_read)")
```

`_cmd_run` 改为：

```python
def _cmd_run(args: argparse.Namespace) -> int:
    """Run the vertical slice on local sources, or the live chain (plan §14)."""
    # Both refusals happen before `init_db()`: a bad invocation must not create
    # or replace a database, and the unit tests must not need one.
    if args.live and args.source:
        print("--live and --source are mutually exclusive: the live path reads works "
              "discovery already registered, which a local file would duplicate.", file=sys.stderr)
        return 2
    if args.live and not settings.provider_names:
        print("no search provider configured; set RESEARCHOS_SEARCH_PROVIDERS", file=sys.stderr)
        return 2
    init_db()
    with session_scope() as session:
        supervisor = Supervisor(session, method_describer=build_describer(settings))
        run = supervisor.create_run(question_text=args.question, domain=args.domain)
        if args.live:
            discovered = supervisor.run_source_discovery(run.id, max_queries=2)
            print(f"run_id:     {run.id}")
            print(f"queries:    {' | '.join(discovered['queries'])}")
            print(f"candidates: {discovered['candidates']}  works: {discovered['works']}  verified: {discovered['verified']}")
            if not discovered["verified"]:
                print("nothing verified to read; stopping", file=sys.stderr)
                return 1
            versions = [v for v in SqlSourceVersionRepository(session).list_by_run(run.id) if v.verified]
            result = supervisor.run_deep_read(run.id, [v.id for v in versions], max_sources=args.max_sources)
            print(f"fetched:    {result['fetched']}  failed: {result['failed']}")
            print(f"status:     {result['status']}")
            print(f"report:     {result['report_path']}")
            return 0 if result["status"] == RunStatus.COMPLETED.value else 1
        sources = [(p, None, "auto") for p in args.source]
        if sources:
            ...
```

`cli.py` 的 import 补 `RunStatus`（`from research_os.domain.enums import RunStatus`）；`SqlSourceVersionRepository`、`sys`、`settings` 都已在 import 里。

`--live` 分支在 `run_deep_read` 之后**无条件**打印 `report_path`：`run_deep_read` 的失败分支也写 memo 并返回该键（Task 3 已修），所以这里不需要 `if 'report_path' in result` 之类的兜底。
本地分支的 `report` 行用 `result.get('report_path', '(none)')`——`run_vertical_slice` 在「一个文件都载不进」时确实没有报告，那时打印 `(none)` 比抛 `KeyError` 把刚打印的 status 盖掉要好。

**不得**在 `--live` 分支里 `try/except Exception` 包一层假装成功；失败就用非零退出码。

- [ ] **Step 4: 跑绿 + 全量**

```bash
"D:/Anaconda/envs/reOS/python.exe" -m pytest -o addopts="" -q --basetemp=.pytest_tmp_p2_t4 tests/unit/test_cli_run_live.py
"D:/Anaconda/envs/reOS/python.exe" -m pytest -o addopts="" -q --basetemp=.pytest_tmp_p2_t4b
```

- [ ] **Step 5: 提交**

```bash
git add src/research_os/cli.py tests/unit/test_cli_run_live.py
git commit -m "feat(cli): add run --live, mutually exclusive with --source

The live path only reads what discovery verified; mixing it with --source would
register the same paper twice."
```

---

### Task 5: memo 的 Scope 与 Gaps 两段据实

**Files:**
- Modify: `src/research_os/reporting/memo.py`（`RunGraph`、`collect_run_graph`、`render_memo:488-493`、`:538-541`）
- Test: `tests/unit/test_memo_scope.py`（新建）

- [ ] **Step 1: 写会失败的测试**

```python
"""Rendering the scope paragraph is a pure function of two fact dicts, so the
test does not need a database: build the graph, read the memo."""

from research_os.reporting.memo import RunGraph, render_memo


def _graph(discovery: dict, fetch: dict) -> RunGraph:
    return RunGraph(
        run_id="r1",
        question_text="Does spatial conditioning help?",
        sources=[],
        evidence=[],
        claims=[],
        discovery_stats=discovery,
        fetch_stats=fetch,
    )


LIVE = {
    "providers": ["arxiv"],
    "queries": ["spatial conditioning", "degradation guidance"],
    "candidates": 12,
    "works": 9,
    "verified": 7,
    "unverified": 2,
}


def test_a_live_run_states_what_it_actually_did():
    """The memo used to print 'No live search was performed' unconditionally.
    After P2 that sentence is false for live runs and must be derived."""
    memo = render_memo(_graph(LIVE, {"fetched": 3, "failed": 1}))
    assert "No live search was performed" not in memo
    assert "arxiv" in memo
    assert "12 candidates" in memo
    assert "3 full text(s) were fetched and read" in memo
    assert "1 could not be read" in memo


def test_a_local_run_still_says_no_live_search():
    """The same sentence is the truth for a local run. Branching on the event,
    not deleting the line, is what keeps both honest."""
    assert "No live search was performed" in render_memo(_graph({}, {"fetched": 0, "failed": 0}))


def test_the_gaps_section_no_longer_promises_future_weeks():
    assert "planned for Weeks 2–4" not in render_memo(_graph({}, {"fetched": 0, "failed": 0}))
```

- [ ] **Step 2: 跑它并看到红**

预期：第一条断言 `"No live search was performed" not in memo` 失败（现有渲染恒定输出该句）。

- [ ] **Step 3: 实现**

3a. `RunGraph` 加两个字段：

```python
    discovery_stats: dict = field(default_factory=dict)
    fetch_stats: dict = field(default_factory=dict)
```

3b. `collect_run_graph` 里，仿 `_assessment_stats` 的既有写法，从事件读两组事实：

```python
def _discovery_stats(session: Session, run_id: str) -> dict:
    events = [e for e in SqlEventRepository(session).list_by_run(run_id)
              if e.event_type == EventType.SOURCE_DISCOVERED]
    return dict(events[-1].payload) if events else {}


def _fetch_stats(session: Session, run_id: str) -> dict:
    fetched = failed = 0
    for event in SqlEventRepository(session).list_by_run(run_id):
        payload = event.payload or {}
        if event.event_type == EventType.SOURCE_FETCHED and not payload.get("summary"):
            fetched += 1
        if event.event_type == EventType.FAILURE and payload.get("stage") == "fetch":
            failed += 1
    return {"fetched": fetched, "failed": failed}
```

> `SqlEventRepository.list_by_run` 目前**没有 `ORDER BY`**（技术债，见 `docs/handover/...` §12 第 7 条）。上面两处只取「最后一整批」与「计数」，不依赖行序；**不要在本任务里顺手加排序**，那是独立立项。

3c. `render_memo` 的 Scope 段改为函数：

```python
def _render_scope(graph: RunGraph) -> list[str]:
    if not graph.discovery_stats:
        return [
            "Week-1 vertical slice: fixed local sources only. No live search was performed; "
            "search snippets were never used as evidence. Sources are treated as verified local files."
        ]
    stats = graph.discovery_stats
    providers = ", ".join(stats.get("providers") or []) or "unspecified"
    queries = stats.get("queries") or []
    return [
        f"Live discovery ran through {providers} with {len(queries)} query(ies): "
        f"{stats.get('candidates', 0)} candidates -> {stats.get('works', 0)} works "
        f"({stats.get('verified', 0)} verified, {stats.get('unverified', 0)} unverified). "
        f"{graph.fetch_stats.get('fetched', 0)} full text(s) were fetched and read; "
        f"{graph.fetch_stats.get('failed', 0)} could not be read. "
        "Search snippets were never used as evidence."
    ]
```

3d. Gaps 段改为从本轮可观测事实推导，不再承诺未来周：

```python
def _render_gaps(graph: RunGraph) -> list[str]:
    """Three facts this run can count. Not research advice — the old text promised
    'Weeks 2–4' work, which was true when written and is noise now."""
    unsupported_scope = sum(1 for c in graph.claims if not c.scope)
    return [
        f"- Sources that could not be read: {graph.fetch_stats.get('failed', 0)}",
        f"- Claims with no scope recorded: {unsupported_scope}",
        f"- TRUE_CONTRADICTION pairs: "
        f"{sum(1 for a in graph.assessments if a.relationship == ContradictionType.TRUE_CONTRADICTION)}",
        "",
        "These three are counted from this run's records; they are not research recommendations.",
    ]
```

> `Claim.scope` 是 `str | None`（`models.py:244`），`dataset` 藏在 `identity_key` 第 6/7 段里。**不要**为了「无 dataset 的主张数」去解析 `identity_key`——那是已知限制 11 的度量口径，属独立立项；本段只报「没有 scope 的主张数」，这是可以直接从字段读的事实。
>
> `memo.py` 顶部 import 补 `ContradictionType`（`ContradictionAssessment.relationship` 的类型，字段名是 `relationship` 不是 `relation`）；`EventType` 已在 import 里，无需重复。

- [ ] **Step 4: 跑绿 + 全量**

```bash
"D:/Anaconda/envs/reOS/python.exe" -m pytest -o addopts="" -q --basetemp=.pytest_tmp_p2_t5 tests/unit/test_memo_scope.py tests/unit/test_memo_contradictions.py tests/integration/test_evidence_quality.py
"D:/Anaconda/envs/reOS/python.exe" -m pytest -o addopts="" -q --basetemp=.pytest_tmp_p2_t5b
```

**关键判据**：`test_evidence_quality.py` 与 `test_memo_contradictions.py` 必须仍绿——本地运行的 memo 文案没被改坏。

- [ ] **Step 5: 提交**

```bash
git add src/research_os/reporting/memo.py tests/unit/test_memo_scope.py
git commit -m "feat(memo): derive the scope paragraph from the run, not from Week 1

A local run still says no live search happened; a live run now says which
providers ran, how many queries, and how many full texts were read."
```

---

### Task 6: 实跑一次 + ADR + 限制关闭 + 收尾对账

**Files:**
- Modify: `architect.md`（ADR 表、已知限制、维护记录）
- Create: `docs/evaluation/2026-11-16-p2-live-run.md`
- Modify: `README.md`（若描述了 `run` 的用法）

- [ ] **Step 1: 联网实跑，把输出原样记下来**

```powershell
"$env:RESEARCHOS_DATABASE_URL" = "sqlite:///D:/ResearchOS/research_os.db"
"D:/Anaconda/envs/reOS/python.exe" -m research_os.cli run `
  --question "Does spatial degradation conditioning help all-in-one image restoration?" --live --max-sources 1
```

**实际跑了三轮**（原始输出与库内事件都在 `docs/evaluation/2026-11-16-p2-live-run.md`，不在本计划里重复）：

| 次 | 结果 | 暴露的问题 |
|---|---|---|
| ① `--max-sources 3` | `fetched 0 / failed 3` + `KeyError: 'report_path'` | 失败分支不返回 report_path；排序把无 PDF 路由的官方版本排在前 |
| ② `--max-sources 3` | 中断（下载未完成） | 同一篇 30 MB PDF 被重复下载（缓存键按行而不是按地址） |
| ③ `--max-sources 1` | `fetched 1 / failed 0 / COMPLETED`，退出码 0 | 验收通过；memo 见 `reports/run_e6c4b65ce27d.md` |
| ④ `--max-sources 3` | 中断（16 分钟无进展） | 排序第 4 键是行 id → 两次 run 读出两篇不同论文；缓存按行重复下载 |
| ⑤ `--max-sources 1` | `fetched 1 / failed 0`（另一篇，39 MB） | 同上：跨 run 选择不稳定 |
| ⑥⑦ `--max-sources 1` | `fetched 0 / failed 1`，退出码 1，有 memo | arXiv + Crossref TLS 握手超时 → 36 verified 中 0 个可读；**失败路径本身正确** |
| ⑧ `--max-sources 1` | 中断（54 候选后下载 20 分钟无进展） | arxiv.org 链路不稳，与代码无关 |

四次修正（全部有用例）：失败分支写 memo + 返回 `report_path`；`_deep_read_order` 可读性优先 + 内容键；缓存文件名用 URL 摘要；`pdf_url_for` 认 `10.48550/arxiv.<id>`。
**跨行缓存命中**在真实目录上单独验证：两个不同行 id、`MockTransport` 抛异常但零请求、`sha256=949875e6…` 与实跑一致。
**多篇吞吐仍未测得**：④⑧ 都卡在下载；这一点必须留在报告里，不能写成「多篇已验证」。

- [ ] **Step 2: 加 ADR-038**

`architect.md` 的 ADR 表末尾（ADR-037 之后）：

```markdown
| ADR-038 | live 流程**复用 discovery 已落库的 `SourceVersion`**，新增 `run_deep_read` 而不改 `run_vertical_slice`；取全文只支持可标识定位的 PDF（arXiv id / `.pdf` URL），**缓存文件名取 PDF URL 的 sha256 前 16 位**（初版用 `source_version_id`，实跑发现同篇 30 MB 被重复下载两次），失败落 `NETWORK_ERROR` / `SOURCE_UNAVAILABLE` / `PDF_PARSE_ERROR` 并记 `stage=fetch` 的 FAILURE 事件；版本排序**可读性优先**（有 `arxiv_id` 的先于无 PDF 路由的），其次 tier / year / id；读到 0 篇时仍写 memo 并以非零退出码返回 | `run_vertical_slice` 对每条本地路径新建 work（`supervisor.py:367-370`）；若把取回的 PDF 当普通路径喂进去，同一篇论文会得到第二个 work，把 `run_source_discovery` 刚建立的「已核验身份」当场作废，memo 的 Sources 段也会重复列同一篇。把切片后半段抽成 `_synthesize` 让两个入口共用，是唯一不需要改既有 3 条垂直切片用例的做法。只支持 arXiv 是**诚实的范围**：Crossref/OpenAlex 的开放获取链接形态不一，宁可少读不可假读（ADR-017 同一原则）。排序以可读性为首键是实测倒逼的：首次实跑按 tier 排序，3/3 全落在 DOI 落地页 | ACTIVE |
```

- [ ] **Step 3: 关闭已知限制 24（并补记实跑发现的两条）**

删除 `architect.md` 已知限制第 24 条（memo 两段硬编码文案），**不要**改成「部分修复」——Scope/Gaps/Executive 三段都已据实。
同时把实跑暴露、且已确认成立的两个事实登记为 24/25（编号复用空出的 24）：

- 24：可读面 18/33（只支持 arXiv / 显式 `.pdf` URL；其余是 DOI 落地页）。
- 25：`SourceVersion.local_path` 落的是相对 CWD 的路径（`data\pdfs\…`）。

- [ ] **Step 4: 维护记录加一行**

```markdown
| 2026-11-16 | P2 收口（6 任务）：…；测试 450→471（收集 452→473），既有 test_vertical_slice.py 3 条零改动；实跑三轮（1 成功 / 2 失败，失败原因与修复见报告）。新增 ADR-038；关闭旧已知限制 24，改记 24/25 |
```

（新增用例数为 8 + 2 + 4 + 2 + 4 = 20，实际落地 **25**：+1 排序跨 run 稳定性、+1 排序认 arXiv DOI、+1 `pdf_url_for` 认 arXiv DOI、+1 缓存跨行命中、+1 memo live 措辞。所以 450+25=475 passed / 452+25=477 collected。**以实测为准，对不上就停下查。**）

- [ ] **Step 5: 全量 + 收集数对账**

```bash
"D:/Anaconda/envs/reOS/python.exe" -m pytest -o addopts="" -q --basetemp=.pytest_tmp_p2_t6
"D:/Anaconda/envs/reOS/python.exe" -m pytest -o addopts="" --collect-only -q --basetemp=.pytest_tmp_p2_t6c
```

实测：`475 passed / 2 skipped`、`477 collected`。

- [ ] **Step 6: 提交**

```bash
git add architect.md docs/evaluation/2026-11-16-p2-live-run.md README.md docs/superpowers/plans/2026-11-16-p2-fulltext-closeout.md
git commit -m "docs(arch): close P2 with ADR-038 and retire known limitation 24"
```

- [ ] **Step 7: 收尾核对（不提交，只报告）**

```bash
git log --oneline -8
git diff --stat HEAD~6..HEAD -- src/ tests/
```

确认：6 个提交、`src/` 改动只涉及上表六个文件 + `.gitignore`、`run_vertical_slice` 的行为零变化。

---

## 验收（P2 收口完成判据）

| # | 判据 | 怎么验 |
|---|---|---|
| 1 | **一条命令**从问题走到 memo | Task 6 Step 1 的实跑记录；CLI `run --live` 退出码 0 |
| 2 | 取全文**不产生第二个 work** | Task 3 的 `test_deep_read_keeps_the_discovered_version_and_creates_no_second_work`：`WorkRow` 计数与取回前相等（夹具实测 4 个 work / 5 个 version） |
| 3 | 缓存命中**不发请求** | Task 1 `test_second_fetch_reuses_the_cache_without_touching_the_network` + Task 3 `test_a_cached_second_read_makes_no_request` + `test_two_rows_for_one_pdf_share_one_cache_file`（**仅单测；跨 run 的联网命中未验证**） |
| 4 | 读不到**不静默** | Task 3 `test_unreadable_sources_are_named_failures_not_a_silent_skip`：5 条源各一条 `stage=fetch` 的 FAILURE，run 标 FAILED，`fetched == 0` |
| 5 | Scope 段据实、且**不误伤本地运行** | Task 5 的两条对照断言（live 无硬编码句；local 仍有） |
| 6 | 既有用例一条不少 | Task 6 Step 5 的收集数 `452 + 新增`；`test_vertical_slice.py` 零改动 |
| 7 | `--live` 与 `--source` 不混用 | Task 4 `test_live_and_source_together_is_refused`（退出码 2） |
| 8 | 无 provider 时不假装成功 | Task 4 `test_live_without_a_provider_fails_loudly`（非零退出） |

## 明确不做（P2 收口边界）

- **不做非 arXiv 全文**（Crossref/OpenAlex 的 OA 链接、出版社落地页、需要登录的源）。
- **不做 HTML 全文抓取**：现有 `load_html` 能吃本地 HTML，但把网页正文当论文全文需要另一套判据，属 P7。
- **不改 `ResearchBudget` 模型**（不加 `sources_fetched` 字段、不加迁移）；取回计数写进**既有**的 `sources_deep_read`。
- **不改 `run_vertical_slice` 的签名与语义**（本地路径仍新建 work、仍标 `verified=True`——这是它的既有含义）。
- **不改 `SqlEventRepository.list_by_run` 的排序**（技术债独立立项）。
- **不做反证搜索（P7）、不做基准与 Baseline（P8）、不做 Reviewer（§23）**。
- **不引入新依赖**（不装 `pyyaml`、不装 `requests`；只用 `httpx` 与 PyMuPDF）。

## 已知坑（本仓库踩过的，别重踩）

1. 跑测试必须 `-o addopts=""`，`--basetemp` **每次换新目录**；复用旧目录会出现假故障。
2. `init_db(url=...)` 会永久替换全局 engine/session；文件库用例必须用 `tests/unit/test_database.py` 的 `file_database` fixture。
3. 取回测试**一律走 `httpx.MockTransport`**，任何用例都不许依赖真实网络；联网只在 Task 6 的实跑里出现一次。
4. PDF 夹具在测试里用 `fitz` 现造（`test_vertical_slice.py:96-105` 已是这个做法），**不要提交二进制 PDF**。
5. `_synthesize` 抽取时**先读函数再搬**：本仓库出现过「插到不执行的函数里」——不报错、只是不生效。
6. 集成用例的 PDF 文本必须 **≥60 字符且是完整句**（`evidence_extractor.py:28` 的 `_MIN_EVIDENCE_CHARS`）。短一行会被当碎片丢掉，`list_by_source` 返回空——而 `_synthesize` 仍会 COMPLETED，症状看起来像「取回没生效」。另：`create_run` 的 question 至少 3 字符（pydantic `min_length`），`create_run("q")` 直接 ValidationError。
7. **live 长跑有三个坑**（Task 6 全部踩过）：
   - `cli.py` 的 `with session_scope()` 把 discovery / 取回 / 合成包在**一个事务**里：中途崩溃即整轮回滚（所以失败 run 在库里查不到，别去「找库」），运行期还持有 SQLite 写锁（并发查询报 `database is locked`）。未修，已记为待办。
   - 每篇 arXiv PDF 14–30 MB；`--max-sources 3` 在慢链路上会跑十几分钟。验收用 `--max-sources 1` 就够，别把「吞吐」当成「功能」。
   - `pdf_url_for` 对 DOI 版本返回 `None`，所以排序键必须把可读性放在 tier 之前，否则上限一开就全落在读不到的源上（首次实跑 3/3 失败就是这个）。
   - 排序的第 4 键**不要用行 id**：id 每轮新铸，两次 run 会读出两篇不同论文（实测 2501.12981 → 2205.08839）。用 `arxiv_id`/`doi`/`url`。
   - arXiv 搜索 provider 超时会让 `verified` 全变成 DOI 落地页（实测两轮 `with_arxiv=0`），此时**没有可读候选**，排序救不了；`pdf_url_for` 认 `10.48550/arxiv.<id>` 至少能把 OpenAlex 给的 arXiv 元数据变成可读地址。
   - 本机到 arxiv.org 的链路间歇性不可用（同一天内既 73.9 s 下载 30 MB，也连续握手超时、也 20 分钟挂起）：**测 live 吞吐必须同时记录当次网络状况**。

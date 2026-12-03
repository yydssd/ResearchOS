"""A discovered work must keep its identity when its full text is read. The
slice path creates a work per local file; the live path must not.

Plan: docs/superpowers/plans/2026-11-16-p2-fulltext-closeout.md (Task 3).
"""

from pathlib import Path

import httpx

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
# fragments, so a shorter line would yield no evidence and hide a real break.
_TEXT = "Our method achieves 39.18 dB PSNR on SIDD and improves Rain100H by 0.42 dB."


def _always_404() -> httpx.MockTransport:
    return httpx.MockTransport(lambda request: httpx.Response(404))


def test_deep_read_keeps_the_discovered_version_and_creates_no_second_work(db, tmp_path):
    """One paper, one work. The slice path would have made a second one here."""
    with session_scope() as s:
        sup = Supervisor(s, providers=build_providers(["fixture"], fixture_dir=FIXTURES))
        run = sup.create_run("Does spatial conditioning help restoration?")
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
            preview=False,
        )

        versions = SqlSourceVersionRepository(s).list_by_run(run.id)
        assert len(versions) == len(candidates)             # no version was added
        assert s.query(t.WorkRow).count() == works_before    # no work was added
        # The cache file is named by the PDF address (not the row), so assert it
        # landed under the given directory rather than pinning a file name.
        landed = [v.local_path for v in versions if v.id == target.id]
        assert len(landed) == 1
        assert Path(landed[0]).parent == tmp_path
        assert Path(landed[0]).exists()
        assert all(v.local_path is None for v in versions if v.id != target.id)
        assert result["status"] == RunStatus.COMPLETED.value
        stored = SqlRunRepository(s).get(run.id)
        assert stored.budget.sources_deep_read == 1, "the deep-read counter must count what it read"
        assert SqlEvidenceRepository(s).list_by_source(target.id)


def test_unreadable_sources_are_named_failures_not_a_silent_skip(db, tmp_path):
    """Four fixture versions are DOI landing pages and one arXiv id 404s. None of
    them may become "no evidence found" — each *selected* source is a failure
    carrying its reason.

    Five verified versions cover four works: AutoDIR's ECCV record is a second
    version of the same work, and only the readable/newest one is selected.
    """
    with session_scope() as s:
        sup = Supervisor(s, providers=build_providers(["fixture"], fixture_dir=FIXTURES))
        run = sup.create_run(QUESTION)
        sup.run_source_discovery(run.id, limit=5, max_queries=1)
        versions = [v for v in SqlSourceVersionRepository(s).list_by_run(run.id) if v.verified]
        assert len(versions) == 5, "fixture shape changed; re-measure before editing asserts"
        assert len({v.work_id for v in versions}) == 4
        result = sup.run_deep_read(
            run.id,
            [v.id for v in versions],
            cache_dir=tmp_path,
            client=httpx.Client(transport=_always_404()),
            preview=False,
        )
        events = SqlEventRepository(s).list_by_run(run.id)
        fetch_failures = [
            e
            for e in events
            if e.event_type == EventType.FAILURE and (e.payload or {}).get("stage") == "fetch"
        ]
        selected = next(
            e.payload["selected"]
            for e in events
            if e.event_type == EventType.SOURCE_FETCHED and (e.payload or {}).get("summary")
        )
        assert selected == 4
        assert len(fetch_failures) == selected              # each selected source, one reason
        assert result["status"] == RunStatus.FAILED.value   # nothing was read
        assert result["fetched"] == 0
        assert SqlRunRepository(s).get(run.id).budget.sources_deep_read == 0
        # A failed run must still hand back a report: the CLI prints its path, and
        # a KeyError there would turn "we read nothing" into a crash.
        assert Path(result["report_path"]).exists()
        assert "could not be read" in result["memo"]


def test_readable_versions_win_against_the_tier_order(db, tmp_path):
    """Official-publication versions come first by tier and mostly carry a DOI
    with no PDF route. With a cap of one, tier order alone would read nothing."""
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
            preview=False,
        )
        assert (result["fetched"], result["failed"]) == (1, 0)
        read = [v for v in SqlSourceVersionRepository(s).list_by_run(run.id) if v.local_path]
        assert len(read) == 1 and read[0].arxiv_id == "2310.10123"


def test_a_cached_second_read_makes_no_request(db, tmp_path):
    calls: list[str] = []
    with session_scope() as s:
        sup = Supervisor(s, providers=build_providers(["fixture"], fixture_dir=FIXTURES))
        run = sup.create_run(QUESTION)
        sup.run_source_discovery(run.id, limit=5, max_queries=1)
        target = next(v for v in SqlSourceVersionRepository(s).list_by_run(run.id) if v.arxiv_id)
        sup.run_deep_read(run.id, [target.id], cache_dir=tmp_path, reports_dir=tmp_path,
                          client=httpx.Client(transport=_handler(_TEXT, calls)), preview=False)
        sup.run_deep_read(run.id, [target.id], cache_dir=tmp_path, reports_dir=tmp_path,
                          client=httpx.Client(transport=_handler(_TEXT, calls)), preview=False)
        assert len(calls) == 1


def test_max_sources_zero_reads_nothing(db, tmp_path):
    """An explicit cap of 0 must mean none.

    `max_sources or default` read 0 as "unset", so a caller asking to read
    nothing got a full read — and paid for it.
    """
    with session_scope() as s:
        sup = Supervisor(s, providers=build_providers(["fixture"], fixture_dir=FIXTURES))
        run = sup.create_run(QUESTION)
        sup.run_source_discovery(run.id, limit=5, max_queries=1)
        versions = [v for v in SqlSourceVersionRepository(s).list_by_run(run.id) if v.verified]
        result = sup.run_deep_read(
            run.id,
            [v.id for v in versions],
            max_sources=0,
            cache_dir=tmp_path,
            reports_dir=tmp_path,
            client=httpx.Client(transport=_handler(_TEXT)),
            preview=False,
        )
        assert result["fetched"] == 0
        assert result["failed"] == 0
        assert result["status"] == RunStatus.FAILED.value
        assert SqlRunRepository(s).get(run.id).budget.sources_deep_read == 0
        assert all(v.local_path is None for v in SqlSourceVersionRepository(s).list_by_run(run.id))


def test_two_arxiv_versions_of_one_work_are_read_once_the_newest(db, tmp_path):
    """v1 and v3 are two records, one paper. Reading both charges the cap twice
    and lets the same paper's older text vote: only the newest is read."""
    from research_os.domain.enums import SourceType
    from research_os.domain.models import ResearchWork
    from research_os.sources.discovery import dedupe_candidates
    from research_os.sources.resolver import resolve_candidates
    from research_os.storage.repositories import SqlSourceVersionRepository

    candidates = [
        _candidate(SourceType.ARXIV, version="1"),
        _candidate(SourceType.ARXIV, version="3"),
    ]
    assert len(dedupe_candidates(candidates)) == 2
    resolution = resolve_candidates(candidates)[0]
    assert len(resolution.versions) == 2

    calls: list[str] = []
    with session_scope() as s:
        sup = Supervisor(s)
        run = sup.create_run(QUESTION)
        work = ResearchWork(canonical_title=resolution.work.canonical_title, authors=[])
        from research_os.storage.repositories import SqlWorkRepository

        SqlWorkRepository(s).create(work)
        repo = SqlSourceVersionRepository(s)
        ids = []
        for version in resolution.versions:
            version.work_id = work.id
            repo.create(version, run_id=run.id)
            ids.append(version.id)
        result = sup.run_deep_read(
            run.id,
            ids,
            cache_dir=tmp_path,
            reports_dir=tmp_path,
            client=httpx.Client(transport=_handler(_TEXT, calls)),
            preview=False,
        )
        assert result["fetched"] == 1
        assert len(calls) == 1
        assert calls[0].endswith("/pdf/2601.00001v3")
        read = [v for v in repo.list_by_run(run.id) if v.local_path]
        assert len(read) == 1 and read[0].version == "3"


def _candidate(source_type, version: str):
    from research_os.domain.models import SourceCandidate

    return SourceCandidate(
        provider="arxiv",
        provider_rank=0,
        title="Same Paper, Two Versions",
        authors=["Alice A", "Bob B"],
        year=2026,
        arxiv_id="2601.00001",
        arxiv_version=version,
        url="https://arxiv.org/abs/2601.00001",
        source_type=source_type,
    )

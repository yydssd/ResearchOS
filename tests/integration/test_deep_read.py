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
            preview=False,
        )
        events = SqlEventRepository(s).list_by_run(run.id)
        fetch_failures = [
            e
            for e in events
            if e.event_type == EventType.FAILURE and (e.payload or {}).get("stage") == "fetch"
        ]
        assert len(fetch_failures) == len(versions)         # each source, one reason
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

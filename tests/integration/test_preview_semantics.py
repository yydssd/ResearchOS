"""Preview-layer semantics and legacy-database migration.

The preview is a lightweight HTML read-around that must never behave like a
full-text read. These tests pin the four load-bearing boundaries:

- a page that parses to zero blocks is skipped silently, without touching the
  PDF leg;
- the `preview` switch reaches the HTML cache on disk, not just a function call;
- preview text never becomes chunks, evidence, or claims;
- a database created before `preview_path` existed gets the column on start-up
  without losing or rewriting its legacy rows.

Plan: docs/superpowers/plans/2026-11-16-p2-fulltext-closeout.md (Task 3c,
preview path HD-022-E).
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from research_os.domain.enums import EventType, FailureType
from research_os.orchestration.supervisor import Supervisor
from research_os.sources.fetch import HtmlFetched, PdfFetchError
from research_os.sources.providers import build_providers
from research_os.storage import tables as t
from research_os.storage.database import init_db, session_scope
from research_os.storage.repositories import (
    SqlClaimRepository,
    SqlChunkRepository,
    SqlEventRepository,
    SqlRunRepository,
    SqlSourceVersionRepository,
)

FIXTURES = Path(__file__).parents[1] / "fixtures" / "source_candidates"
QUESTION = "Does spatial conditioning help restoration?"

# Real extractable body: one heading, one paragraph the parser keeps as a block.
_HTML = (
    "<html><body><h2>3 Method</h2><p>We combine a spatial degradation encoder "
    "with a restoration backbone that operates on the resulting features.</p></body></html>"
)

# Boilerplate only: nav/footer carry no block-level text, so the parser returns
# zero pages. This is the "HTML fetched but nothing readable" shell case a
# stripped ar5iv page can hit.
_EMPTY_HTML = "<html><body><nav>menu</nav><footer>copyright 2026</footer></body></html>"


def _fake_html_writer(html: str, calls: list[str] | None = None):
    """A fetch_html stand-in that really writes into the cache dir it receives.

    The supervisor passes `DEFAULT_HTML_CACHE` as `cache_dir`; writing there
    keeps the disk-level assertions honest instead of pointing at a fixture file
    outside the cache.
    """

    def fake_html(version, cache_dir, client=None, **kwargs):
        if calls is not None:
            calls.append(version.id)
        destination = Path(cache_dir) / "v1h-preview.html"
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(html, encoding="utf-8")
        return HtmlFetched(
            source_version_id=version.id,
            url=f"https://arxiv.org/html/{version.arxiv_id}",
            path=destination,
            size_bytes=destination.stat().st_size,
        )

    return fake_html


def _fake_pdf_failure(version, cache_dir, client=None, **kwargs):
    raise PdfFetchError(FailureType.NETWORK_ERROR, "stalled at 0 B/s")


def test_preview_with_no_extracted_text_is_skipped_without_file_or_event(
    db, tmp_path, monkeypatch
):
    """Guard against deleting the `if not pages: return` early-out.

    A page whose boilerplate parses to zero blocks must not write a preview
    `.txt`, must not set `preview_path`, and must not emit SOURCE_PREVIEWED.
    The PDF fetch right after it is still attempted: an empty HTML body says
    nothing about whether the PDF is readable, so the fetch/failed tallies and
    the deep-read counter must behave exactly as if the preview had not run.
    """
    html_cache = tmp_path / "html"
    pdf_calls: list[str] = []

    monkeypatch.setattr("research_os.orchestration.supervisor.DEFAULT_HTML_CACHE", html_cache)
    monkeypatch.setattr(
        "research_os.orchestration.supervisor.fetch_html", _fake_html_writer(_EMPTY_HTML)
    )

    def fake_pdf(version, cache_dir, client=None, **kwargs):
        pdf_calls.append(version.id)
        raise PdfFetchError(FailureType.NETWORK_ERROR, "stalled at 0 B/s")

    monkeypatch.setattr("research_os.orchestration.supervisor.fetch_pdf", fake_pdf)

    with session_scope() as session:
        supervisor = Supervisor(session, providers=build_providers(["fixture"], fixture_dir=FIXTURES))
        run = supervisor.create_run(QUESTION)
        supervisor.run_source_discovery(run.id, limit=5, max_queries=1)
        target = next(
            v
            for v in SqlSourceVersionRepository(session).list_by_run(run.id)
            if v.verified and v.arxiv_id
        )

        result = supervisor.run_deep_read(
            run.id, [target.id], cache_dir=tmp_path, reports_dir=tmp_path, preview=True
        )

        stored = SqlSourceVersionRepository(session).get(target.id)
        assert stored.preview_path is None
        assert stored.local_path is None

        previewed = [
            e
            for e in SqlEventRepository(session).list_by_run(run.id)
            if e.event_type == EventType.SOURCE_PREVIEWED
        ]
        assert previewed == []

        # The fetched HTML shell may sit in the cache, but no preview text file
        # was derived from it.
        assert not list(html_cache.glob("*.txt"))

        # The PDF leg still ran, and the empty preview neither counted nor failed it.
        assert pdf_calls == [target.id]
        assert result["fetched"] == 0
        assert result["failed"] == 1
        assert SqlRunRepository(session).get(run.id).budget.sources_deep_read == 0


def test_preview_on_writes_into_the_html_cache_and_records_one_event(db, tmp_path, monkeypatch):
    """The on switch must reach the disk, not merely call fetch_html.

    Existing coverage only proved the preview function is invoked; this proves
    the fetched HTML survives in the HTML cache and exactly one SOURCE_PREVIEWED
    event lands, carrying block/char tallies.
    """
    html_cache = tmp_path / "html"

    monkeypatch.setattr("research_os.orchestration.supervisor.DEFAULT_HTML_CACHE", html_cache)
    monkeypatch.setattr(
        "research_os.orchestration.supervisor.fetch_html", _fake_html_writer(_HTML)
    )
    monkeypatch.setattr("research_os.orchestration.supervisor.fetch_pdf", _fake_pdf_failure)

    with session_scope() as session:
        supervisor = Supervisor(session, providers=build_providers(["fixture"], fixture_dir=FIXTURES))
        run = supervisor.create_run(QUESTION)
        supervisor.run_source_discovery(run.id, limit=5, max_queries=1)
        target = next(
            v
            for v in SqlSourceVersionRepository(session).list_by_run(run.id)
            if v.verified and v.arxiv_id
        )

        supervisor.run_deep_read(
            run.id, [target.id], cache_dir=tmp_path, reports_dir=tmp_path, preview=True
        )

        stored = SqlSourceVersionRepository(session).get(target.id)
        assert stored.preview_path is not None
        assert Path(stored.preview_path).exists()
        # The fetched HTML shell itself landed in the HTML cache.
        assert list(html_cache.glob("*.html"))

        previewed = [
            e
            for e in SqlEventRepository(session).list_by_run(run.id)
            if e.event_type == EventType.SOURCE_PREVIEWED
        ]
        assert len(previewed) == 1
        assert previewed[0].payload["blocks"] == 1
        assert previewed[0].payload["chars"] > 0


def test_preview_off_leaves_the_html_cache_empty_and_emits_no_event(db, tmp_path, monkeypatch):
    """Guard against `if preview:` becoming unconditional.

    With preview=False the supervisor must not fetch HTML at all: the cache
    directory stays empty and no SOURCE_PREVIEWED event is written. A call-count
    assertion alone would miss a switch that fetches but throws the file away;
    the on-disk check here catches that variant as well.
    """
    html_cache = tmp_path / "html"
    html_calls: list[str] = []

    monkeypatch.setattr("research_os.orchestration.supervisor.DEFAULT_HTML_CACHE", html_cache)
    monkeypatch.setattr(
        "research_os.orchestration.supervisor.fetch_html",
        _fake_html_writer(_HTML, html_calls),
    )
    monkeypatch.setattr("research_os.orchestration.supervisor.fetch_pdf", _fake_pdf_failure)

    with session_scope() as session:
        supervisor = Supervisor(session, providers=build_providers(["fixture"], fixture_dir=FIXTURES))
        run = supervisor.create_run(QUESTION)
        supervisor.run_source_discovery(run.id, limit=5, max_queries=1)
        target = next(
            v
            for v in SqlSourceVersionRepository(session).list_by_run(run.id)
            if v.verified and v.arxiv_id
        )

        supervisor.run_deep_read(
            run.id, [target.id], cache_dir=tmp_path, reports_dir=tmp_path, preview=False
        )

        stored = SqlSourceVersionRepository(session).get(target.id)
        assert stored.preview_path is None
        assert html_calls == []
        # Neither the HTML shell nor a derived preview .txt was ever written.
        assert not html_cache.exists() or not any(html_cache.iterdir())

        previewed = [
            e
            for e in SqlEventRepository(session).list_by_run(run.id)
            if e.event_type == EventType.SOURCE_PREVIEWED
        ]
        assert previewed == []


def test_preview_text_never_enters_chunks_or_claims(db, tmp_path, monkeypatch):
    """A preview is explicitly NOT a read: its text must never become a chunk
    or a claim.

    The only chunk source in the deep-read loop is `load_pdf`; with the PDF
    failing, the chunk and claim stores stay empty even though the preview
    succeeded and wrote its `.txt`. Otherwise "1 of 54 read" would quietly
    include papers whose HTML shell was skimmed.
    """
    monkeypatch.setattr(
        "research_os.orchestration.supervisor.DEFAULT_HTML_CACHE", tmp_path / "html"
    )
    monkeypatch.setattr(
        "research_os.orchestration.supervisor.fetch_html", _fake_html_writer(_HTML)
    )
    monkeypatch.setattr("research_os.orchestration.supervisor.fetch_pdf", _fake_pdf_failure)

    with session_scope() as session:
        supervisor = Supervisor(session, providers=build_providers(["fixture"], fixture_dir=FIXTURES))
        run = supervisor.create_run(QUESTION)
        supervisor.run_source_discovery(run.id, limit=5, max_queries=1)
        target = next(
            v
            for v in SqlSourceVersionRepository(session).list_by_run(run.id)
            if v.verified and v.arxiv_id
        )

        supervisor.run_deep_read(
            run.id, [target.id], cache_dir=tmp_path, reports_dir=tmp_path, preview=True
        )

        assert SqlChunkRepository(session).list_by_source(target.id) == []
        assert session.query(t.ChunkRow).count() == 0
        assert SqlClaimRepository(session).list_by_run(run.id) == []
        # And the preview still did not count toward the read tally.
        assert SqlRunRepository(session).get(run.id).budget.sources_deep_read == 0


def test_legacy_database_gets_preview_path_without_losing_its_row(tmp_path):
    """A pre-P2 database has no `preview_path` column.

    `create_all` only creates missing tables and never ALTERs an existing one,
    so start-up must add the column itself. The legacy row has to survive with
    its original values untouched, its new `preview_path` has to stay NULL, and
    a second `init_db` has to be idempotent. Removing `preview_path` from
    `_ADDED_COLUMNS` would make the PRAGMA assertion fail on this old file DB.
    """
    db_path = tmp_path / "legacy.db"
    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            "CREATE TABLE works ("
            "id TEXT PRIMARY KEY, canonical_title TEXT, authors JSON)"
        )
        # Pre-P2 shape: the three columns added later (pdf_url, source_tier,
        # preview_path) are deliberately absent.
        conn.execute(
            "CREATE TABLE source_versions ("
            "id TEXT PRIMARY KEY, work_id TEXT, run_id TEXT, source_type TEXT, "
            "title TEXT, url TEXT, authors JSON, year INTEGER, venue TEXT, "
            "doi TEXT, arxiv_id TEXT, version TEXT, verified BOOLEAN, "
            "verification_notes JSON, local_path TEXT)"
        )
        conn.execute(
            "INSERT INTO works (id, canonical_title, authors) "
            "VALUES ('w-1', 'Legacy Paper', '[]')"
        )
        conn.execute(
            "INSERT INTO source_versions (id, work_id, run_id, source_type, title, url, "
            "authors, year, venue, doi, arxiv_id, version, verified, verification_notes, "
            "local_path) VALUES "
            "('sv-legacy-1', 'w-1', NULL, 'arxiv', 'Legacy Paper', "
            "'https://arxiv.org/abs/2310.10123', '[]', 2023, NULL, NULL, "
            "'2310.10123', 'v5', 1, '[]', NULL)"
        )
        conn.commit()
    finally:
        conn.close()

    url = f"sqlite:///{db_path.as_posix()}"
    init_db(url=url)

    def _snapshot():
        c = sqlite3.connect(db_path)
        try:
            columns = {row[1] for row in c.execute("PRAGMA table_info(source_versions)")}
            row = c.execute(
                "SELECT id, title, arxiv_id, local_path, preview_path "
                "FROM source_versions WHERE id = 'sv-legacy-1'"
            ).fetchone()
            return columns, row
        finally:
            c.close()

    columns, row = _snapshot()
    assert "preview_path" in columns
    assert row == ("sv-legacy-1", "Legacy Paper", "2310.10123", None, None)

    # Second start-up, as every CLI run and test fixture does: the ALTER must
    # not fire twice, and the row plus its NULL preview_path must survive.
    init_db(url=url)
    columns, row = _snapshot()
    assert "preview_path" in columns
    assert row == ("sv-legacy-1", "Legacy Paper", "2310.10123", None, None)

    # Restore the global engine to an in-memory database so later tests do not
    # talk to this temp file after the test ends.
    init_db(url="sqlite:///:memory:")

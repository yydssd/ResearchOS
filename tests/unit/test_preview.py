"""A preview must be recorded without ever counting as a read."""

from __future__ import annotations

from pathlib import Path

import pytest

from research_os.domain.enums import EventType, FailureType
from research_os.orchestration.supervisor import Supervisor
from research_os.sources.fetch import HtmlFetched, PdfFetchError
from research_os.sources.providers import build_providers
from research_os.storage.database import session_scope
from research_os.storage.repositories import (
    SqlEventRepository,
    SqlRunRepository,
    SqlSourceVersionRepository,
)

FIXTURES = Path(__file__).parents[1] / "fixtures" / "source_candidates"
QUESTION = "Does spatial conditioning help restoration?"
_HTML = (
    "<html><body><h2>3 Method</h2><p>We combine a spatial degradation encoder "
    "with a restoration backbone that operates on the resulting features.</p></body></html>"
)


def test_a_preview_is_recorded_but_never_counted_as_a_read(db, tmp_path, monkeypatch):
    """The whole point of a preview is that a run can say something about a paper
    it could not afford to download. If it also incremented `sources_deep_read`,
    "1 of 54 read" would mean two different things."""
    html_path = tmp_path / "paper.html"
    html_path.write_text(_HTML, encoding="utf-8")

    def fake_html(version, cache_dir, client=None, **kwargs):
        return HtmlFetched(
            source_version_id=version.id,
            url="https://arxiv.org/html/2310.10123",
            path=html_path,
            size_bytes=html_path.stat().st_size,
        )

    def fake_pdf(*args, **kwargs):
        raise PdfFetchError(FailureType.NETWORK_ERROR, "stalled at 0 B/s")

    monkeypatch.setattr("research_os.orchestration.supervisor.fetch_html", fake_html)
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
        assert stored.preview_path is not None
        assert Path(stored.preview_path).exists()
        assert "spatial degradation encoder" in Path(stored.preview_path).read_text(encoding="utf-8")
        # The PDF failed, so nothing was read — and the preview did not change that.
        assert stored.local_path is None
        assert result["fetched"] == 0
        assert SqlRunRepository(session).get(run.id).budget.sources_deep_read == 0

        events = [
            e
            for e in SqlEventRepository(session).list_by_run(run.id)
            if e.event_type == EventType.SOURCE_PREVIEWED
        ]
        assert len(events) == 1
        assert events[0].payload["chars"] > 0
        # The memo has to say the paper was only previewed: otherwise the Sources
        # list would read as if the paper had been read.
        assert "preview only" in result["memo"]
        # And the Scope paragraph has to carry the count, not just the per-row list.
        assert "1 source(s) were previewed as text but not read" in result["memo"]


def test_turning_previews_off_makes_no_preview_request(db, tmp_path, monkeypatch):
    calls: list[str] = []

    def fake_html(version, cache_dir, client=None, **kwargs):
        calls.append(version.id)
        raise PdfFetchError(FailureType.SOURCE_UNAVAILABLE, "no html")

    monkeypatch.setattr("research_os.orchestration.supervisor.fetch_html", fake_html)
    monkeypatch.setattr(
        "research_os.orchestration.supervisor.fetch_pdf",
        lambda *a, **k: (_ for _ in ()).throw(PdfFetchError(FailureType.NETWORK_ERROR, "stalled")),
    )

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
    assert calls == []

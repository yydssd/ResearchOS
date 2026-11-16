"""A live run must leave a record even when it does not finish.

The whole chain used to ride on one transaction, so a stopped run kept nothing:
`docs/evaluation/2026-11-16-p2-live-run.md` §9.3 measured zero versions for
`run_92493101ac1d` after the process was killed. These two tests pin the two
commit points that fix it — at the CLI boundary (discovery) and inside the
per-source loop.

Both use a **file** database and read through a **second connection**: an
in-memory database runs on one shared connection (`StaticPool`), where an
uncommitted write is visible anyway and the test would pass without any commit.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from research_os.cli import main
from research_os.config import settings
from research_os.orchestration.supervisor import Supervisor, _deep_read_order
from research_os.sources.fetch import PdfFetched
from research_os.sources.providers import build_providers
from research_os.storage import tables as t
from research_os.storage.database import init_db, session_scope
from research_os.storage.repositories import SqlSourceVersionRepository

FIXTURES = Path(__file__).parents[1] / "fixtures" / "source_candidates"
QUESTION = "Does spatial conditioning help restoration?"
# 79 chars with a full stop: the extractor drops fragments under 60 chars, so a
# shorter line would yield no evidence and hide a real break.
_TEXT = "Our method achieves 39.18 dB PSNR on SIDD and improves Rain100H by 0.42 dB."


def _pdf_bytes(text: str) -> bytes:
    import fitz

    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    data = doc.tobytes()
    doc.close()
    return data


def _file_db(tmp_path: Path) -> str:
    return "sqlite:///" + (tmp_path / "live.db").as_posix()


def _rows(db_url: str) -> list[t.SourceVersionRow]:
    """Read through an independent engine — not the session under test."""
    engine = create_engine(db_url)
    try:
        with Session(engine) as other:
            return list(other.execute(select(t.SourceVersionRow)).scalars().all())
    finally:
        engine.dispose()


def test_discovery_survives_a_crash_in_deep_read(tmp_path, monkeypatch):
    """Discovery is committed before fetching starts.

    The deep read is made to crash. Without the CLI's commit the exception
    rolls the whole transaction back and a fresh connection sees nothing, which
    is exactly what a killed run looked like.
    """
    db_url = _file_db(tmp_path)
    monkeypatch.setattr(settings, "database_url", db_url)
    monkeypatch.setattr(settings, "search_providers", "fixture")
    # `init_db()` with no url keeps whatever engine the previous test left behind,
    # so a suite run would write into that test's in-memory database. Passing the
    # url explicitly replaces the global engine; patching `settings` above only
    # keeps the CLI's own `init_db()` from creating `./research_os.db`.
    init_db(url=db_url)

    # Keep a handle to the real method: patching the class attribute and then
    # calling `self.run_source_discovery` would call the stub again.
    real_discovery = Supervisor.run_source_discovery

    def discovery_on_the_fixture(self, run_id, max_queries=2):
        return real_discovery(self, run_id, limit=5, max_queries=1, fixture_dir=str(FIXTURES))

    def crash(self, *args, **kwargs):
        raise RuntimeError("fetching died")

    monkeypatch.setattr(Supervisor, "run_source_discovery", discovery_on_the_fixture)
    monkeypatch.setattr(Supervisor, "run_deep_read", crash)

    with pytest.raises(RuntimeError):
        main(["run", "--question", QUESTION, "--live", "--max-sources", "1"])

    rows = _rows(db_url)
    # Measured on this fixture: 5 candidates -> 4 works -> 5 verified versions.
    assert len(rows) == 5
    assert all(row.verified for row in rows)


def test_each_source_is_committed_before_the_next_is_fetched(tmp_path, monkeypatch):
    """The source already read is visible to another connection while the
    second one is still being fetched."""
    db_url = _file_db(tmp_path)
    init_db(url=db_url)
    pdf_path = tmp_path / "paper.pdf"
    body = _pdf_bytes(_TEXT)
    pdf_path.write_bytes(body)
    digest = hashlib.sha256(body).hexdigest()
    seen: dict[str, str | None] = {}

    with session_scope() as session:
        supervisor = Supervisor(session, providers=build_providers(["fixture"], fixture_dir=FIXTURES))
        run = supervisor.create_run(QUESTION)
        supervisor.run_source_discovery(run.id, limit=5, max_queries=1)
        verified = [v for v in SqlSourceVersionRepository(session).list_by_run(run.id) if v.verified]
        first, second = _deep_read_order(verified)[:2]

        def fake_fetch(version, cache_dir, client=None, **kwargs):
            if version.id == second.id:
                # While the second source is in flight, ask a separate engine
                # whether the first one's row already says where its PDF is.
                with Session(create_engine(db_url)) as other:
                    row = other.get(t.SourceVersionRow, first.id)
                    seen["first_local_path"] = None if row is None else row.local_path
            return PdfFetched(
                source_version_id=version.id,
                url=f"https://example.invalid/{version.id}.pdf",
                path=pdf_path,
                sha256=digest,
                size_bytes=len(body),
            )

        monkeypatch.setattr("research_os.orchestration.supervisor.fetch_pdf", fake_fetch)

        result = supervisor.run_deep_read(
            run.id,
            [first.id, second.id],
            cache_dir=tmp_path,
            reports_dir=tmp_path,
            max_sources=2,
            preview=False,
        )

    assert seen["first_local_path"] is not None, "the first source was not committed before the second"
    assert result["fetched"] == 2
    rows = _rows(db_url)
    paths = {row.id: row.local_path for row in rows}
    assert paths[first.id] is not None
    assert paths[second.id] is not None

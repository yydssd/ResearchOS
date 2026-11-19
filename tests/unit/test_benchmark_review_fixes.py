"""Red tests for the P8 review fixes (test-first round).

Covers three defects the fix round must close:

1. ``documents_read`` resolves relative ``local_path`` entries against the
   repository root, not the process CWD; unreachable paths do not count.
2. Citation locatability compares spans after an outer-whitespace strip on
   both sides; inner characters are still compared verbatim.
3. Contradiction probe fingerprints may only use the known identity fields;
   any other key (including ``source_key``) must raise and name the key.

Only ``tests/`` is touched in this round: ``src/`` stays as-is and these
tests are expected to fail against the current implementation.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from research_os.benchmark.metrics import check_citations, cost_report
from research_os.benchmark.tasks import REPO_ROOT, ContradictionProbe
from research_os.domain.enums import ClaimStatus, SourceType
from research_os.domain.models import (
    Claim,
    DocumentChunk,
    Evidence,
    SourceVersion,
)
from research_os.reporting.memo import RunGraph
from research_os.storage.database import session_scope
from research_os.storage.repositories import SqlChunkRepository


def _source(local_path: str | None = None, source_id: str = "sv1") -> SourceVersion:
    return SourceVersion(
        id=source_id,
        work_id="w1",
        source_type=SourceType.PDF,
        title="A Paper",
        verified=True,
        local_path=local_path,
    )


def _chunk(text: str, chunk_id: str = "ch1") -> DocumentChunk:
    return DocumentChunk(
        id=chunk_id,
        source_version_id="sv1",
        chunk_index=0,
        text=text,
    )


def _put_chunk(chunk: DocumentChunk) -> None:
    with session_scope() as session:
        SqlChunkRepository(session).create_many([chunk])


def _graph(
    sources: list[SourceVersion],
    *,
    evidence: list[Evidence] | None = None,
    claims: list[Claim] | None = None,
    supports: dict[str, list[Evidence]] | None = None,
) -> RunGraph:
    return RunGraph(
        run_id="run_missing",
        question_text="q",
        sources=sources,
        evidence=evidence or [],
        claims=claims or [],
        supports=supports or {},
    )


# --------------------------------------------------------------------------- #
# documents_read: repository-root resolution for relative local paths
# --------------------------------------------------------------------------- #


def test_documents_read_counts_relative_path_against_repo_root(db, tmp_path, monkeypatch) -> None:
    """A relative path must resolve against REPO_ROOT even if CWD moved away."""
    relative = "benchmarks/tasks/aioir_001.json"
    graph = _graph([_source(local_path=relative)])

    # Move the process CWD off the repository root; a CWD-based resolution
    # cannot find the file, a REPO_ROOT-based one can.
    monkeypatch.chdir(tmp_path)

    with session_scope() as session:
        report = cost_report(session, graph, "run_missing")

    entry = report["documents_read"]
    assert entry["value"] == 1
    assert entry["status"] == "MEASURED"


def test_documents_read_ignores_unreachable_relative_path(db) -> None:
    relative = ".tmp_slice/definitely-absent.html"
    graph = _graph([_source(local_path=relative)])

    with session_scope() as session:
        report = cost_report(session, graph, "run_missing")

    entry = report["documents_read"]
    assert entry["value"] == 0
    assert entry["status"] == "MEASURED"
    assert "supplied corpus" in entry["note"]


def test_documents_read_counts_absolute_path(db) -> None:
    absolute = str(REPO_ROOT / "benchmarks" / "tasks" / "aioir_001.json")
    assert Path(absolute).is_absolute()
    graph = _graph([_source(local_path=absolute)])

    with session_scope() as session:
        report = cost_report(session, graph, "run_missing")

    entry = report["documents_read"]
    assert entry["value"] == 1
    assert entry["status"] == "MEASURED"


# --------------------------------------------------------------------------- #
# Citation locatability: outer-whitespace normalization, inner verbatim match
# --------------------------------------------------------------------------- #


def test_citation_span_matches_after_outer_whitespace_strip(db) -> None:
    core = "We report a 0.44 dB improvement on SIDD."
    chunk_text = "  \n" + core + "\n  "
    chunk = _chunk(chunk_text)

    evidence = Evidence(
        id="e1",
        source_version_id="sv1",
        text=core,
        chunk_id="ch1",
        char_start=0,
        char_end=len(chunk_text),
    )
    claim = Claim(id="c1", text=core, status=ClaimStatus.SUPPORTED)
    graph = _graph(
        [_source()],
        evidence=[evidence],
        claims=[claim],
        supports={"c1": [evidence]},
    )
    _put_chunk(chunk)

    with session_scope() as session:
        check = check_citations(session, graph)

    assert check.passed == 1
    assert check.total == 1
    assert check.failures == []


def test_citation_span_inner_whitespace_is_not_stripped(db) -> None:
    chunk_text = "We report a 0.44 dB improvement."
    evidence_text = "We report a 0.44\u00a0dB improvement."
    assert "\u00a0" in evidence_text
    chunk = _chunk(chunk_text)

    evidence = Evidence(
        id="e1",
        source_version_id="sv1",
        text=evidence_text,
        chunk_id="ch1",
        char_start=0,
        char_end=len(chunk_text),
    )
    claim = Claim(id="c1", text=evidence_text, status=ClaimStatus.SUPPORTED)
    graph = _graph(
        [_source()],
        evidence=[evidence],
        claims=[claim],
        supports={"c1": [evidence]},
    )
    _put_chunk(chunk)

    with session_scope() as session:
        check = check_citations(session, graph)

    assert check.passed == 0
    assert check.total == 1
    assert check.failures[0]["reason"] == "offset text mismatch"


# --------------------------------------------------------------------------- #
# Contradiction probe: unknown fingerprint keys are rejected and named
# --------------------------------------------------------------------------- #


def test_probe_rejects_unknown_fingerprint_key() -> None:
    with pytest.raises((ValueError, ValidationError)) as exc_info:
        ContradictionProbe(
            a={"subject": "X", "colour": "red"},
            b={"subject": "Y"},
        )
    assert "colour" in str(exc_info.value)


def test_probe_rejects_unknown_source_key_field() -> None:
    with pytest.raises((ValueError, ValidationError)) as exc_info:
        ContradictionProbe(
            a={"subject": "X", "source_key": "nope"},
            b={"subject": "Y"},
        )
    assert "source_key" in str(exc_info.value)


def test_probe_accepts_known_identity_fields() -> None:
    probe = ContradictionProbe(
        a={"subject": "X", "dataset": "SIDD", "direction": "up"},
        b={"subject": "Y"},
    )
    assert probe.a["subject"] == "X"
    assert probe.a["dataset"] == "SIDD"
    assert probe.a["direction"] == "up"
    assert probe.b["subject"] == "Y"
    assert probe.relationship == "TRUE_CONTRADICTION"

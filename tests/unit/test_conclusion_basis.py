"""Red tests for P4: conclusion -> claim sidecar (``conclusion_basis``).

Test-first round: ``src/`` and ``scripts/`` stay untouched. The sidecar API
does not exist yet, so T1-T4, T6 and T7 are expected to fail against the current
implementation; T5 is a regression lock on the round-3 memo bytes and must
already be green.

Frozen contract (P8 closeout plan §2.5):

- ``collect_conclusion_basis(graph: RunGraph) -> dict`` returns
  ``{"sentences": [{"text": "...", "claim_ids": [...]}, ...], "claim_count": N,
  "supported_count": M}``.
- The conclusion prose is the body between ``# Executive Conclusion`` and the
  next ``# `` heading in ``render_memo``; sentences are split on ``". "``, the
  trailing period is dropped, whitespace is normalized. Both current branches
  yield 2 sentences.
- Each sentence's ``claim_ids`` hold SUPPORTED claim ids only, ordered by the
  existing stable content key (``_claim_content_key``); ``[]`` when no claim is
  supported.
- ``record_conclusion_basis(session, run_id, graph)`` writes one idempotent
  ``CONCLUSION_BASIS`` event whose payload is that dict.
- ``conclusion_claim_coverage(session, graph, run_id)`` reads the run's event:
  no event -> ``NOT_MEASURED`` / ``None``; otherwise denominator = sentence
  count, numerator = sentences carrying >=1 id that exists in ``graph.claims``
  with status SUPPORTED.
- Memo bytes do not change: round-3 memos match after id masking, and the
  conclusion section carries no claim id and no ``CONCLUSION_BASIS`` token.
"""

from __future__ import annotations

import difflib
import re
import sqlite3
from pathlib import Path

import pytest
from conftest import require_artifacts  # noqa: E402
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from research_os.benchmark.metrics import MetricStatus, score_run
from research_os.benchmark.tasks import REPO_ROOT, BenchmarkTask, SourceSpec
from research_os.domain.enums import ClaimStatus, RunStatus
from research_os.domain.models import Claim, ResearchQuestion, ResearchRun
from research_os.orchestration.supervisor import Supervisor
from research_os.reporting.memo import (
    RunGraph,
    _claim_content_key,
    collect_run_graph,
    render_memo,
)
from research_os.storage import tables as t
from research_os.storage.database import session_scope
from research_os.storage.repositories import (
    SqlEventRepository,
    SqlQuestionRepository,
    SqlRunRepository,
)

ROUND3_DIR = REPO_ROOT / "reports" / "bench-p8-round3" / "final2-a"
_FIXTURE_PAPER = Path(__file__).resolve().parents[1] / "fixtures" / "sample_paper.md"

# Per-run uuid fragments masked before a memo-to-memo compare.
_ID_PATTERNS = [
    re.compile(r"run_[0-9a-f]{12}"),
    re.compile(r"c_[0-9a-f]{12}"),
    re.compile(r"sv_[0-9a-f]{12}"),
    re.compile(r"e_[0-9a-f]{12}"),
    re.compile(r"q_[0-9a-f]{12}"),
    re.compile(r"w_[0-9a-f]{12}"),
    re.compile(r"chunk_[0-9a-f]{12}"),
    re.compile(r"chk_[0-9a-f]{12}"),
    re.compile(r"mp_[0-9a-f]{16}"),
    re.compile(r"mpoint_[0-9a-f]{12}"),
    re.compile(r"fa_[0-9a-f]{12}"),
    re.compile(r"con_[0-9a-f]{16}"),
]

_CLAIM_ID_TOKEN = re.compile(r"c_[0-9a-f]{12}")
_HEADING = re.compile(r"^# ")


def _mask_ids(text: str) -> str:
    for pattern in _ID_PATTERNS:
        text = pattern.sub("<ID>", text)
    return text


def _conclusion_section(memo: str) -> str:
    lines = memo.splitlines()
    start = next(i for i, line in enumerate(lines) if line.strip() == "# Executive Conclusion")
    end = next(
        (i for i in range(start + 1, len(lines)) if _HEADING.match(lines[i])),
        len(lines),
    )
    return "\n".join(lines[start + 1 : end])


def _claim(claim_id: str, text: str, status: ClaimStatus) -> Claim:
    return Claim(
        id=claim_id,
        text=text,
        status=status,
        identity_key=f"self|restoration|sidd|psnr|up||{claim_id}",
    )


def _graph(claims: list[Claim], *, discovery_stats: dict | None = None) -> RunGraph:
    return RunGraph(
        run_id="run_test0000001",
        question_text="Does the method improve restoration?",
        sources=[],
        evidence=[],
        claims=claims,
        supports={},
        discovery_stats=discovery_stats or {},
    )


def _persist_completed_run(session) -> str:
    question = ResearchQuestion(question="Does the method improve restoration?")
    SqlQuestionRepository(session).create(question)
    run = ResearchRun(question_id=question.id, status=RunStatus.COMPLETED)
    SqlRunRepository(session).create(run)
    return run.id


def _run_completed_slice(session, reports_dir: Path) -> str:
    """Drive a full COMPLETED run through the supervisor lifecycle (vertical
    slice over the local fixture paper). No provider/LLM call leaves the host."""
    supervisor = Supervisor(session)
    run = supervisor.create_run(
        question_text="Does spatial conditioning help?",
        domain="image restoration",
    )
    result = supervisor.run_vertical_slice(
        run_id=run.id,
        sources=[(str(_FIXTURE_PAPER), "sample_paper", "markdown")],
        reports_dir=reports_dir,
    )
    assert result["status"] == RunStatus.COMPLETED.value
    return run.id


# --------------------------------------------------------------------------- #
# T1: collect_conclusion_basis - two sentences, SUPPORTED-only, deterministic
# --------------------------------------------------------------------------- #


def test_collect_conclusion_basis_two_sentences_supported_only_and_sorted(db) -> None:
    from research_os.reporting.memo import collect_conclusion_basis

    claims = [
        _claim("c_aaaa11111111", "Alpha claim about PSNR.", ClaimStatus.SUPPORTED),
        _claim("c_bbbb22222222", "Beta claim about SSIM.", ClaimStatus.SUPPORTED),
        _claim("c_cccc33333333", "Gamma unsupported claim.", ClaimStatus.UNSUPPORTED),
    ]
    graph = _graph(claims)

    basis = collect_conclusion_basis(graph)

    assert set(basis) == {"sentences", "claim_count", "supported_count"}
    sentences = basis["sentences"]
    assert len(sentences) == 2
    assert basis["claim_count"] == len(claims)
    supported = [c for c in claims if c.status == ClaimStatus.SUPPORTED]
    assert basis["supported_count"] == len(supported)

    supported_ids = {c.id for c in supported}
    for sentence in sentences:
        assert set(sentence) == {"text", "claim_ids"}
        assert sentence["text"].strip()
        ids = sentence["claim_ids"]
        assert set(ids) <= supported_ids
        assert "c_cccc33333333" not in ids
        # Deterministic order: the existing stable content key, not the uuid.
        assert ids == sorted(ids, key=lambda cid: _claim_content_key(graph, cid))

    # Deterministic: a second call returns the same structure.
    assert collect_conclusion_basis(graph) == basis

    # The live-discovery branch produces two conclusion sentences as well.
    live_graph = _graph(
        claims,
        discovery_stats={
            "providers": ["openalex"],
            "queries": ["restoration"],
            "candidates": 3,
            "works": 1,
            "verified": 1,
            "unverified": 0,
        },
    )
    live_basis = collect_conclusion_basis(live_graph)
    assert len(live_basis["sentences"]) == 2


# --------------------------------------------------------------------------- #
# T2: no supported claim -> empty claim_ids, supported_count == 0
# --------------------------------------------------------------------------- #


def test_collect_conclusion_basis_no_supported_claim_empty_ids(db) -> None:
    from research_os.reporting.memo import collect_conclusion_basis

    claims = [_claim("c_dddd44444444", "Only an unsupported claim.", ClaimStatus.UNSUPPORTED)]
    graph = _graph(claims)

    basis = collect_conclusion_basis(graph)

    assert len(basis["sentences"]) == 2
    assert basis["supported_count"] == 0
    for sentence in basis["sentences"]:
        assert sentence["claim_ids"] == []


# --------------------------------------------------------------------------- #
# T3: record_conclusion_basis writes one idempotent CONCLUSION_BASIS event
# --------------------------------------------------------------------------- #


def test_record_conclusion_basis_is_idempotent(db) -> None:
    from research_os.reporting.memo import record_conclusion_basis

    claims = [_claim("c_eeee55555555", "A supported claim.", ClaimStatus.SUPPORTED)]
    graph = _graph(claims)

    with session_scope() as session:
        run_id = _persist_completed_run(session)

        first = record_conclusion_basis(session, run_id, graph)
        second = record_conclusion_basis(session, run_id, graph)

        events = [
            event
            for event in SqlEventRepository(session).list_by_run(run_id)
            if event.event_type == "CONCLUSION_BASIS"
        ]
        assert len(events) == 1
        assert events[0].event_type.value == "CONCLUSION_BASIS"
        assert events[0].payload == first
        assert second == first


# --------------------------------------------------------------------------- #
# T4: conclusion_claim_coverage - NOT_MEASURED, 2/2, forged-id drop
# --------------------------------------------------------------------------- #


def test_conclusion_claim_coverage_three_states(db) -> None:
    from research_os.benchmark.metrics import conclusion_claim_coverage

    supported = _claim("c_ffff66666666", "A supported claim.", ClaimStatus.SUPPORTED)
    graph = _graph([supported])

    # State 1: no basis event yet -> NOT_MEASURED, value None.
    with session_scope() as session:
        run_id = _persist_completed_run(session)
        metric = conclusion_claim_coverage(session, graph, run_id)
        assert metric.status == MetricStatus.NOT_MEASURED
        assert metric.value is None

    # State 2: event whose ids resolve to an existing SUPPORTED claim -> 2/2.
    ok_payload = {
        "sentences": [
            {"text": "First conclusion sentence.", "claim_ids": [supported.id]},
            {"text": "Second conclusion sentence.", "claim_ids": [supported.id]},
        ],
        "claim_count": 1,
        "supported_count": 1,
    }
    with session_scope() as session:
        run_id = _persist_completed_run(session)
        session.add(
            t.EventRow(
                id="ev_basis_ok",
                run_id=run_id,
                event_type="CONCLUSION_BASIS",
                message="",
                payload=ok_payload,
            )
        )
        session.commit()
        metric = conclusion_claim_coverage(session, graph, run_id)
        assert metric.status == MetricStatus.MEASURED
        assert (metric.numerator, metric.denominator) == (2, 2)
        assert metric.value == pytest.approx(1.0)

    # State 3: a forged id absent from the graph drops the numerator to 1/2.
    forged_payload = {
        "sentences": [
            {"text": "First conclusion sentence.", "claim_ids": [supported.id]},
            {"text": "Second conclusion sentence.", "claim_ids": ["c_forged0000000"]},
        ],
        "claim_count": 1,
        "supported_count": 1,
    }
    with session_scope() as session:
        run_id = _persist_completed_run(session)
        session.add(
            t.EventRow(
                id="ev_basis_forged",
                run_id=run_id,
                event_type="CONCLUSION_BASIS",
                message="",
                payload=forged_payload,
            )
        )
        session.commit()
        metric = conclusion_claim_coverage(session, graph, run_id)
        assert metric.status == MetricStatus.MEASURED
        assert (metric.numerator, metric.denominator) == (1, 2)
        assert metric.value == pytest.approx(0.5)
        note = metric.note.lower()
        # The conclusion paragraph is a single aggregated 2-sentence block; the
        # degenerate-denominator caveat must not be omitted from the note.
        assert "conclusion" in note and "sentence" in note


# --------------------------------------------------------------------------- #
# T5: regression lock - round-3 memo bytes are unchanged after id masking
# --------------------------------------------------------------------------- #


def test_round3_memo_text_is_unchanged() -> None:
    require_artifacts(ROUND3_DIR)
    db_path = ROUND3_DIR / "bench.db"
    memos_dir = ROUND3_DIR / "memos"
    memo_files = sorted(memos_dir.rglob("*.md"))
    assert len(memo_files) == 5

    # Read-only connection: the frozen round-3 database must not be mutated.
    raw = sqlite3.connect(
        f"file:{db_path.resolve().as_posix()}?mode=ro",
        uri=True,
        check_same_thread=False,
    )
    engine = create_engine("sqlite://", creator=lambda: raw)
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)

    total_diff_lines = 0
    with session_factory() as session:
        for memo_file in memo_files:
            run_id = memo_file.stem
            graph = collect_run_graph(session, run_id)
            assert graph is not None, run_id

            rendered = render_memo(graph)
            stored = memo_file.read_text(encoding="utf-8")
            rendered_lines = _mask_ids(rendered).splitlines()
            stored_lines = _mask_ids(stored).splitlines()

            diff = [
                line
                for line in difflib.unified_diff(stored_lines, rendered_lines, lineterm="")
                if line.startswith(("+", "-")) and not line.startswith(("+++", "---"))
            ]
            total_diff_lines += len(diff)
            assert rendered_lines == stored_lines, f"memo drift for {run_id}: {diff[:5]}"

            # The conclusion section must not leak claim ids or the event type.
            conclusion = _conclusion_section(rendered)
            assert not _CLAIM_ID_TOKEN.search(conclusion)
            assert "CONCLUSION_BASIS" not in conclusion

    assert total_diff_lines == 0


# --------------------------------------------------------------------------- #
# T6: score_run carries the new metric key in both states
# --------------------------------------------------------------------------- #


def test_scorecard_includes_conclusion_claim_coverage_metric(db, tmp_path: Path) -> None:
    task = BenchmarkTask(
        id="t_p4",
        question="Does the method improve restoration?",
        sources=[
            SourceSpec(key="paper", title="A Paper", path="x.md", source_type="markdown")
        ],
        required_source_keys=[],
        critical_facts=[],
        forbidden_claims=[],
        expected_contradictions=[],
    )

    # Case A: a hand-built completed run with no CONCLUSION_BASIS event. The key
    # must be present, but "key in" must not mean "measured": NOT_MEASURED/None.
    with session_scope() as session:
        run_id = _persist_completed_run(session)
        card = score_run(session, task, run_id, mode="local")

    assert card.status == MetricStatus.MEASURED, card.notes
    assert "conclusion_claim_coverage" in card.metrics
    no_event = card.metrics["conclusion_claim_coverage"]
    assert no_event.status == MetricStatus.NOT_MEASURED
    assert no_event.value is None

    # Case B: a supervisor-lifecycle completed run carries its own basis event,
    # so the scorecard measures the ratio over that run's conclusion sentences.
    with session_scope() as session:
        run_id = _run_completed_slice(session, tmp_path)
        card_live = score_run(session, task, run_id, mode="local")

    assert card_live.status == MetricStatus.MEASURED, card_live.notes
    live = card_live.metrics["conclusion_claim_coverage"]
    assert live.status == MetricStatus.MEASURED
    assert live.denominator == 2
    assert live.value == pytest.approx(live.numerator / live.denominator)


# --------------------------------------------------------------------------- #
# T7: the lifecycle itself writes exactly one CONCLUSION_BASIS event
# --------------------------------------------------------------------------- #


def test_inspect_conclusion_expands_each_sentence_to_a_full_chain(db, tmp_path: Path) -> None:
    """DoD: conclusion -> claim -> evidence -> source version -> location must
    be inspectable, not only claim -> evidence in a separate command."""
    from research_os.reporting.memo import inspect_conclusion

    with session_scope() as session:
        run_id = _run_completed_slice(session, tmp_path)
        info = inspect_conclusion(session, run_id)

        assert info is not None
        assert info["status"] == "MEASURED"
        assert len(info["conclusion"]["sentences"]) == 2
        assert info["coverage"]["sentences"] == 2
        assert info["claims"], "expected supported claims behind the conclusion"
        supported_ids = {
            claim.id for claim in collect_run_graph(session, run_id).claims
            if claim.status == ClaimStatus.SUPPORTED
        }
        for sentence in info["conclusion"]["sentences"]:
            assert set(sentence["claim_ids"]) <= supported_ids
        for claim in info["claims"]:
            assert claim["claim_text"].strip()
            assert claim["chain"], f"{claim['claim_id']} lost its evidence chain"
            for link in claim["chain"]:
                assert link["source_version_id"]
                assert link["source_location"]
                assert link["char_range"] is not None
                assert link["content_hash"]


def test_inspect_conclusion_without_sidecar_is_not_measured(db) -> None:
    from research_os.reporting.memo import inspect_conclusion

    with session_scope() as session:
        run_id = _persist_completed_run(session)
        info = inspect_conclusion(session, run_id)

        assert info is not None
        assert info["status"] == "NOT_MEASURED"
        assert info["claims"] == []
        assert info["coverage"]["sentences"] == 0


def test_supervisor_lifecycle_writes_conclusion_basis_event(db, tmp_path: Path) -> None:
    """The basis event is produced by the supervisor lifecycle. The test does
    not call ``record_conclusion_basis`` directly anywhere in this path."""
    with session_scope() as session:
        run_id = _run_completed_slice(session, tmp_path)
        graph = collect_run_graph(session, run_id)
        assert graph is not None

        events = SqlEventRepository(session).list_by_run(run_id)
        basis_events = [
            event for event in events if event.event_type.value == "CONCLUSION_BASIS"
        ]
        assert len(basis_events) == 1

        payload = basis_events[0].payload
        assert set(payload) == {"sentences", "claim_count", "supported_count"}
        sentences = payload["sentences"]
        assert len(sentences) == 2
        assert payload["claim_count"] == len(graph.claims)

        supported_ids = {
            claim.id for claim in graph.claims if claim.status == ClaimStatus.SUPPORTED
        }
        assert payload["supported_count"] == len(supported_ids)
        for sentence in sentences:
            assert set(sentence) == {"text", "claim_ids"}
            assert sentence["text"].strip()
            assert set(sentence["claim_ids"]) <= supported_ids

        from research_os.benchmark.metrics import conclusion_claim_coverage

        metric = conclusion_claim_coverage(session, graph, run_id)
        assert metric.status == MetricStatus.MEASURED
        assert metric.denominator == len(sentences)
        expected_numerator = sum(
            1
            for sentence in sentences
            if any(claim_id in supported_ids for claim_id in sentence["claim_ids"])
        )
        assert metric.numerator == expected_numerator
        assert metric.value == pytest.approx(expected_numerator / len(sentences))

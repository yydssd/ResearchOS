"""Red tests for the P8 round-3 benchmark fixes (test-first round).

Covers three defects plus one CLI alias:

1. ``documents_read`` counts a directory as a reachable source; only real
   files on disk should count.
2. ``Supervisor.create_run`` raising aborts the whole batch; the failure must
   be isolated to that task and reported with a ``create_run:`` stage prefix.
3. ``score_run`` raising aborts the whole batch; isolated the same way with a
   ``score_run:`` prefix. The prefix distinguishes a scorer bug from a task
   failure in the produced artifacts (nothing is silently swallowed).
4. The bench CLI only accepts ``--task``; ``--task-id`` must work as an alias.

Only ``tests/`` is touched in this round: ``src/`` stays as-is and these tests
are expected to fail against the current implementation.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from research_os.benchmark.metrics import (
    MetricStatus,
    cost_report,
    score_run as real_score_run,
)
from research_os.benchmark.runner import run_benchmark
from research_os.benchmark.tasks import BenchmarkTask, CriticalFact, SourceSpec
from research_os.cli import main
from research_os.domain.enums import SourceType
from research_os.domain.models import SourceVersion
from research_os.orchestration.supervisor import Supervisor
from research_os.reporting.memo import RunGraph
from research_os.storage.database import session_scope


CORPUS = (
    "# Tiny Paper\n\n"
    "Our method improves PSNR by 0.44 dB on the SIDD dataset compared with "
    "the previous state-of-the-art method. It also reduces parameters by 24.1% "
    "without any loss in visual quality.\n"
)


def _bench_task(tmp_path: Path, task_id: str, question: str) -> BenchmarkTask:
    corpus = tmp_path / f"{task_id}.md"
    corpus.write_text(CORPUS, encoding="utf-8")
    return BenchmarkTask(
        id=task_id,
        question=question,
        sources=[
            SourceSpec(
                key="paper",
                title="Tiny Paper",
                path=str(corpus),
                source_type="markdown",
            )
        ],
        required_source_keys=["paper"],
        critical_facts=[
            CriticalFact(
                id="cf1",
                statement="0.44 dB on SIDD",
                source_key="paper",
                must_match=["0.44 dB", "SIDD"],
            )
        ],
        forbidden_claims=[],
        expected_contradictions=[],
    )


def _task_dir(tmp_path: Path, task_id: str = "tiny_001") -> Path:
    corpus = tmp_path / f"{task_id}.md"
    corpus.write_text(CORPUS, encoding="utf-8")
    task = {
        "id": task_id,
        "question": "Does the method improve SIDD with fewer parameters?",
        "sources": [
            {
                "key": "paper",
                "title": "Tiny Paper",
                "path": str(corpus),
                "source_type": "markdown",
            }
        ],
        "required_source_keys": ["paper"],
        "critical_facts": [
            {
                "id": "cf1",
                "statement": "0.44 dB on SIDD",
                "source_key": "paper",
                "must_match": ["0.44 dB", "SIDD"],
            }
        ],
        "forbidden_claims": [],
        "expected_contradictions": [],
    }
    directory = tmp_path / "tasks"
    directory.mkdir()
    (directory / f"{task_id}.json").write_text(json.dumps(task), encoding="utf-8")
    return directory


def _graph(sources: list[SourceVersion]) -> RunGraph:
    return RunGraph(
        run_id="run_missing",
        question_text="q",
        sources=sources,
        evidence=[],
        claims=[],
        supports={},
    )


def _source(local_path: str | None) -> SourceVersion:
    return SourceVersion(
        id="sv1",
        work_id="w1",
        source_type=SourceType.MARKDOWN,
        title="A Paper",
        verified=True,
        local_path=local_path,
    )


# --------------------------------------------------------------------------- #
# documents_read: directories are not documents read
# --------------------------------------------------------------------------- #


def test_documents_read_does_not_count_a_directory(db, tmp_path: Path) -> None:
    """An existing directory on disk must not count as a read document."""
    directory = tmp_path / "corpus_dir"
    directory.mkdir()
    assert directory.is_dir()

    graph = _graph([_source(local_path=str(directory))])
    with session_scope() as session:
        report = cost_report(session, graph, "run_missing")

    assert report["documents_read"]["value"] == 0


def test_documents_read_counts_a_real_file(db, tmp_path: Path) -> None:
    """Control: a real file inside the directory still counts once."""
    doc = tmp_path / "doc.md"
    doc.write_text(CORPUS, encoding="utf-8")
    assert doc.is_file()

    graph = _graph([_source(local_path=str(doc))])
    with session_scope() as session:
        report = cost_report(session, graph, "run_missing")

    assert report["documents_read"]["value"] == 1


# --------------------------------------------------------------------------- #
# Batch isolation: create_run failure stays in its own task
# --------------------------------------------------------------------------- #


def test_create_run_failure_is_isolated_to_the_task(
    db, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    bad_task = _bench_task(
        tmp_path,
        "fail_create_001",
        "Does the fail-create branch blow up the batch?",
    )
    good_task = _bench_task(
        tmp_path,
        "ok_001",
        "Does the method improve SIDD with fewer parameters?",
    )
    original_create_run = Supervisor.create_run

    def fake_create_run(self, question_text: str, domain: str | None = None):
        if "fail-create" in question_text:
            raise RuntimeError("create boom")
        return original_create_run(self, question_text=question_text, domain=domain)

    monkeypatch.setattr(Supervisor, "create_run", fake_create_run)

    results = run_benchmark(
        session_scope, [bad_task, good_task], reports_dir=tmp_path / "out"
    )

    assert results[0].status == MetricStatus.RUN_FAILED
    assert results[0].error is not None
    assert "create_run" in results[0].error
    assert "create boom" in results[0].error
    assert results[1].status == MetricStatus.MEASURED, results[1].error
    assert results[1].scorecard is not None


# --------------------------------------------------------------------------- #
# Batch isolation: score_run failure stays in its own task
# --------------------------------------------------------------------------- #


def test_score_run_failure_is_isolated_to_the_task(
    db, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    bad_task = _bench_task(
        tmp_path,
        "fail_score_001",
        "Does the scoring step blow up the batch?",
    )
    good_task = _bench_task(
        tmp_path,
        "ok_001",
        "Does the method improve SIDD with fewer parameters?",
    )

    def raising_score_run(
        session, task: BenchmarkTask, run_id: str, *, variant: str = "researchos", mode: str = "local"
    ):
        if task.id == bad_task.id:
            raise RuntimeError("score boom")
        return real_score_run(session, task, run_id, variant=variant, mode=mode)

    monkeypatch.setattr("research_os.benchmark.runner.score_run", raising_score_run)

    results = run_benchmark(
        session_scope, [bad_task, good_task], reports_dir=tmp_path / "out"
    )

    assert results[0].status == MetricStatus.RUN_FAILED
    assert results[0].error is not None
    assert "score_run" in results[0].error
    assert "score boom" in results[0].error
    assert results[1].status == MetricStatus.MEASURED, results[1].error
    assert results[1].scorecard is not None


# --------------------------------------------------------------------------- #
# CLI: --task-id alias for --task
# --------------------------------------------------------------------------- #


def test_bench_cli_accepts_task_id_alias(tmp_path: Path) -> None:
    task_dir = _task_dir(tmp_path)
    out = tmp_path / "cli_out"
    code = main(
        [
            "bench",
            "--tasks",
            str(task_dir),
            "--out",
            str(out),
            "--db",
            "sqlite:///:memory:",
            "--task-id",
            "tiny_001",
        ]
    )
    assert code == 0
    assert (out / "scorecard.json").exists()

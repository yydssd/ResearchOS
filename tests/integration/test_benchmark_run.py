"""Benchmark runner/CLI wiring and baseline interfaces (P8 plan §2.4-2.6)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from research_os.benchmark.baselines import (
    BaselineClaim,
    BaselineReport,
    build_baseline_a_prompt,
    build_baseline_b_prompt,
    run_baseline,
    score_recorded_baseline,
)
from research_os.benchmark.metrics import MetricStatus, score_run
from research_os.benchmark.runner import run_benchmark, run_local_task, select_tasks, write_scorecards
from research_os.benchmark.tasks import REPO_ROOT, BenchmarkTask, CriticalFact, SourceSpec
from research_os.cli import main
from research_os.orchestration.supervisor import Supervisor
from research_os.storage.database import session_scope
from research_os.storage.repositories import SqlQuestionRepository, SqlRunRepository


CORPUS = (
    "# Tiny Paper\n\n"
    "Our method improves PSNR by 0.44 dB on the SIDD dataset compared with "
    "the previous state-of-the-art method. It also reduces parameters by 24.1% "
    "without any loss in visual quality.\n"
)


def _task_file(tmp_path: Path, *, missing: bool = False) -> Path:
    corpus = tmp_path / "corpus.md"
    if not missing:
        corpus.write_text(CORPUS, encoding="utf-8")
    task = {
        "id": "tiny_001",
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
    path = directory / "tiny_001.json"
    path.write_text(json.dumps(task), encoding="utf-8")
    return path


def test_run_local_task_scores_tiny_corpus(db, tmp_path: Path) -> None:
    task = select_tasks(_task_file(tmp_path).parent)[0]
    with session_scope() as session:
        result = run_local_task(session, task, reports_dir=tmp_path / "out")
    assert result.status == MetricStatus.MEASURED, result.error
    card = result.scorecard
    assert card is not None
    assert card.metrics["citation_completeness"].numerator == 1
    assert card.metrics["citation_locatability"].value == 1.0
    assert card.metrics["citation_support"].status == MetricStatus.NOT_MEASURED
    assert card.metrics["source_coverage"].status == MetricStatus.NOT_APPLICABLE
    assert card.metrics["method_acquisition"].status == MetricStatus.NOT_MEASURED
    assert result.memo_path is not None and Path(result.memo_path).exists()


def test_run_local_task_marks_corpus_missing(tmp_path: Path) -> None:
    task = select_tasks(_task_file(tmp_path, missing=True).parent)[0]
    result = run_local_task(None, task, reports_dir=tmp_path / "out")  # type: ignore[arg-type]
    assert result.status == MetricStatus.CORPUS_MISSING
    assert result.error is not None and "missing" in result.error


def test_write_scorecards_creates_json_and_markdown(db, tmp_path: Path) -> None:
    task = select_tasks(_task_file(tmp_path).parent)[0]
    with session_scope() as session:
        result = run_local_task(session, task, reports_dir=tmp_path / "memos")
    json_path, markdown_path = write_scorecards([result], tmp_path / "cards")
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    assert payload["results"][0]["task_id"] == "tiny_001"
    assert "P8 Benchmark Scorecard" in markdown_path.read_text(encoding="utf-8")


def test_bench_cli_reports_scorecard(tmp_path: Path) -> None:
    task_dir = _task_file(tmp_path).parent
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
            "--task",
            "tiny_001",
        ]
    )
    assert code == 0
    assert (out / "scorecard.json").exists()
    assert (out / "scorecard.md").exists()


def test_baseline_a_prompt_includes_all_sources(tmp_path: Path) -> None:
    task = select_tasks(_task_file(tmp_path).parent)[0]
    messages = build_baseline_a_prompt(task)
    assert messages[0]["role"] == "system"
    assert "[paper]" in messages[1]["content"]
    assert "JSON only" in messages[0]["content"]


def test_baseline_b_prompt_includes_retrieved_passages(tmp_path: Path) -> None:
    task = select_tasks(_task_file(tmp_path).parent)[0]
    messages = build_baseline_b_prompt(task)
    assert "Retrieved passages:" in messages[1]["content"]


def test_run_baseline_without_record_is_not_measured(tmp_path: Path) -> None:
    task = select_tasks(_task_file(tmp_path).parent)[0]
    card = run_baseline(task, "baseline_a")
    assert card.status == MetricStatus.NOT_MEASURED
    assert "no recorded baseline report" in card.notes[0]


def test_recorded_baseline_scores_quotes(tmp_path: Path) -> None:
    task = select_tasks(_task_file(tmp_path).parent)[0]
    report = BaselineReport(
        task_id="tiny_001",
        variant="baseline_a",
        model="recorded-test-model",
        created_at="2026-11-17T00:00:00Z",
        claims=[
            BaselineClaim(
                text="The method improves PSNR by 0.44 dB on SIDD.",
                source_key="paper",
                quote="improves PSNR by 0.44 dB on the SIDD dataset",
            ),
            BaselineClaim(
                text="It is the first method to do this.",
                source_key="paper",
                quote="This sentence does not exist.",
            ),
        ],
    )
    card = score_recorded_baseline(task, report)
    assert card.metrics["unsupported_claim_rate"].numerator == 1
    assert card.metrics["citation_completeness"].numerator == 1


def test_recorded_baseline_pdf_word_wrap_is_local_to_the_cited_page(
    tmp_path: Path, monkeypatch
) -> None:
    from research_os.documents.loader import PageText

    task = select_tasks(_task_file(tmp_path).parent)[0]
    sources = [
        task.sources[0].model_copy(update={"path": str(tmp_path / "source.pdf"), "source_type": "pdf"}),
        SourceSpec(key="other", title="Other", path=str(tmp_path / "other.md"), source_type="markdown"),
    ]
    task = task.model_copy(update={"sources": sources})

    def load(path, source_type):
        if source_type == "markdown":
            return [PageText(0, "md", "Decoder embed-\ndings detect rain.")]
        return [
            PageText(0, "p.1", "Decoder embed-\ndings detect rain. All-in-one and A-\n10 stay."),
            PageText(1, "p.2", "Somewhere else."),
        ]

    monkeypatch.setattr("research_os.benchmark.baselines.load_document", load)
    report = BaselineReport(
        task_id=task.id,
        variant="baseline_a",
        model="recorded-test",
        created_at="2026-12-07T00:00:00Z",
        claims=[
            BaselineClaim(text=q, source_key=key, quote=q)
            for key, q in [
                ("paper", "Decoder embeddings detect rain."),
                ("paper", "All-in-one"),
                ("paper", "Allin-one"),
                ("paper", "A10 stay"),
                ("paper", "embeddings detect snow"),
                ("paper", "embeddings detect rain. Somewhere else."),
                ("other", "Decoder embeddings detect rain."),
            ]
        ],
    )
    result = score_recorded_baseline(task, report).metrics
    loc = result["report_citation_locatability"]
    assert (loc.numerator, loc.denominator) == (2, 7)
    assert loc.details["pdf_word_wrap_matches"] == [
        {"claim_index": 1, "source_key": "paper", "page": "p.1"}
    ]
    assert result["report_citation_support"].status is MetricStatus.NOT_MEASURED


def test_recorded_baseline_rejects_task_id_mismatch(tmp_path: Path) -> None:
    task = select_tasks(_task_file(tmp_path).parent)[0]
    report = BaselineReport(
        task_id="other_task",
        variant="baseline_a",
        model="recorded-test-model",
        created_at="2026-11-17T00:00:00Z",
        claims=[
            BaselineClaim(text="Claim one.", source_key="paper", quote="Abstract"),
            BaselineClaim(text="Claim two.", source_key="paper", quote="Introduction"),
        ],
    )
    card = score_recorded_baseline(task, report)
    assert card.status == MetricStatus.RUN_FAILED
    assert "does not match" in card.notes[0]


def _bench_task(tmp_path: Path, task_id: str, question: str) -> BenchmarkTask:
    corpus = tmp_path / f"{task_id}.md"
    corpus.write_text(CORPUS, encoding="utf-8")
    return BenchmarkTask(
        id=task_id,
        question=question,
        sources=[
            SourceSpec(key="paper", title="Tiny Paper", path=str(corpus), source_type="markdown")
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


def test_score_run_run_failed_when_run_absent(db, tmp_path: Path) -> None:
    task = select_tasks(_task_file(tmp_path).parent)[0]
    with session_scope() as session:
        card = score_run(session, task, "run_absent")
    assert card.status == MetricStatus.RUN_FAILED
    assert card.metrics == {}


def test_score_run_run_failed_when_not_completed(db, tmp_path: Path) -> None:
    task = select_tasks(_task_file(tmp_path).parent)[0]
    with session_scope() as session:
        run = Supervisor(session).create_run(question_text=task.question, domain=task.domain)
        session.commit()
        card = score_run(session, task, run.id)
    assert card.status == MetricStatus.RUN_FAILED
    assert any("not COMPLETED" in note for note in card.notes)


def test_one_failing_task_does_not_abort_the_batch(
    db, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    task_fail = _bench_task(tmp_path, "fail_001", "Does this fail the vertical slice?")
    task_ok = _bench_task(
        tmp_path, "ok_001", "Does the method improve SIDD with fewer parameters?"
    )
    original_run = Supervisor.run_vertical_slice

    def fake_run(self, run_id, sources, reports_dir, task=None):
        run = SqlRunRepository(self._session).get(run_id)
        question = SqlQuestionRepository(self._session).get(run.question_id)
        if question is not None and "fail" in question.question.lower():
            raise RuntimeError("boom vertical slice")
        return original_run(
            self, run_id=run_id, sources=sources, reports_dir=reports_dir, task=task
        )

    monkeypatch.setattr(Supervisor, "run_vertical_slice", fake_run)
    results = run_benchmark(
        session_scope, [task_fail, task_ok], reports_dir=tmp_path / "out"
    )
    assert results[0].status == MetricStatus.RUN_FAILED
    assert results[0].error is not None and "RuntimeError" in results[0].error
    assert results[1].status == MetricStatus.MEASURED
    assert results[1].scorecard is not None


def test_memo_lands_under_per_task_directory(db, tmp_path: Path) -> None:
    task = select_tasks(_task_file(tmp_path).parent)[0]
    with session_scope() as session:
        result = run_local_task(session, task, reports_dir=tmp_path / "out")
    assert result.status == MetricStatus.MEASURED, result.error
    memo = Path(result.memo_path)
    assert memo.parent.name == task.id
    assert memo.name == f"{result.run_id}.md"


def test_bench_cli_prints_stable_substrings(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    task_dir = _task_file(tmp_path).parent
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
            "--task",
            "tiny_001",
        ]
    )
    assert code == 0
    captured = capsys.readouterr()
    assert "task: tiny_001" in captured.out
    assert "status: MEASURED" in captured.out
    assert "scorecard:" in captured.out


def test_bench_cli_defaults_to_out_scoped_db_and_never_writes_repo_db(tmp_path: Path) -> None:
    repo_db = REPO_ROOT / "research_os.db"

    def _snapshot() -> tuple[bool, int | None, int | None]:
        if repo_db.exists():
            stat = repo_db.stat()
            return True, stat.st_size, stat.st_mtime_ns
        return False, None, None

    before = _snapshot()
    out = tmp_path / "iso"
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "research_os.cli",
            "bench",
            "--tasks",
            str(_task_file(tmp_path).parent),
            "--out",
            str(out),
            "--task",
            "tiny_001",
        ],
        cwd=str(REPO_ROOT),
        env={**os.environ, "PYTHONPATH": str(REPO_ROOT / "src")},
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert (out / "bench.db").exists()
    assert "scorecard:" in proc.stdout
    after = _snapshot()
    assert before == after


def test_baseline_a_prompt_json_contract(tmp_path: Path) -> None:
    task = select_tasks(_task_file(tmp_path).parent)[0]
    messages = build_baseline_a_prompt(task)
    assert len(messages) == 2
    assert messages[0]["role"] == "system"
    assert messages[1]["role"] == "user"
    system = messages[0]["content"]
    for key in ('"claims"', '"text"', '"source_key"', '"quote"'):
        assert key in system
    assert "JSON only" in system
    user = messages[1]["content"]
    assert task.question in user
    for spec in task.sources:
        assert f"[{spec.key}]" in user

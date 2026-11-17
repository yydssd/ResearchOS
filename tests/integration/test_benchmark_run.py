"""Benchmark runner/CLI wiring and baseline interfaces (P8 plan §2.4-2.6)."""

from __future__ import annotations

import json
from pathlib import Path

from research_os.benchmark.baselines import (
    BaselineClaim,
    BaselineReport,
    build_baseline_a_prompt,
    build_baseline_b_prompt,
    run_baseline,
    score_recorded_baseline,
)
from research_os.benchmark.metrics import MetricStatus
from research_os.benchmark.runner import run_local_task, select_tasks, write_scorecards
from research_os.cli import main
from research_os.storage.database import session_scope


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

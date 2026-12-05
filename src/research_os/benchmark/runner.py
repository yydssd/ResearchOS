"""Run one benchmark task or a batch (P8).

The local mode deliberately reuses `Supervisor.run_vertical_slice`: the thing
being measured is the existing pipeline, not a second implementation written to
look good on the benchmark. One session per task and a commit after each keeps a
failed 30 MB PDF from rolling back the four tasks that already succeeded.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING, Callable, Iterable

from research_os.benchmark.metrics import MetricStatus, Scorecard, score_run
from research_os.benchmark.tasks import (
    BenchmarkTask,
    CorpusIssue,
    REPO_ROOT,
    corpus_issues,
    load_tasks,
)
from research_os.orchestration.supervisor import Supervisor

if TYPE_CHECKING:
    from research_os.llm.describer import MethodDescriber

SessionFactory = Callable[[], object]


@dataclass
class TaskRunResult:
    task: BenchmarkTask
    status: MetricStatus
    run_id: str | None = None
    memo_path: str | None = None
    scorecard: Scorecard | None = None
    issues: list[CorpusIssue] = field(default_factory=list)
    error: str | None = None


def _source_type(spec) -> str:
    if spec.source_type:
        return spec.source_type
    suffix = Path(spec.path).suffix.lower()
    return "pdf" if suffix == ".pdf" else "markdown"


def run_local_task(
    session,
    task: BenchmarkTask,
    *,
    reports_dir: str | Path,
    root: Path = REPO_ROOT,
    method_describer: "MethodDescriber | None" = None,
    model: str | None = None,
) -> TaskRunResult:
    issues = corpus_issues(task, root=root)
    if issues:
        return TaskRunResult(
            task=task,
            status=MetricStatus.CORPUS_MISSING,
            issues=issues,
            error="corpus not usable: "
            + "; ".join(f"{issue.source_key}:{issue.reason}" for issue in issues),
        )
    out_dir = Path(reports_dir) / task.id
    supervisor = Supervisor(session, method_describer=method_describer)
    run = None
    stage = "create_run"
    try:
        run = supervisor.create_run(question_text=task.question, domain=task.domain)
        sources = [
            (str(task.source(spec.key).resolved(root)), spec.title, _source_type(spec))
            for spec in task.sources
        ]
        stage = "run_vertical_slice"
        result = supervisor.run_vertical_slice(
            run_id=run.id, sources=sources, reports_dir=out_dir, task=task
        )
        session.commit()
        # score_run lives on the same boundary on purpose: a scoring exception
        # must not abort the batch. The stage prefix keeps that diagnosable —
        # a scorer bug ("score_run: ...") stays distinguishable from a task
        # failure; the original exception type and message are preserved in
        # full rather than being swallowed.
        stage = "score_run"
        scorecard = score_run(session, task, run.id, variant="researchos", mode="local")
        scorecard.model = model
    except Exception as exc:  # noqa: BLE001 - a benchmark batch must not die on one task
        session.rollback()
        return TaskRunResult(
            task=task,
            status=MetricStatus.RUN_FAILED,
            run_id=run.id if run is not None else None,
            error=f"{stage}: {type(exc).__name__}: {exc}",
        )
    return TaskRunResult(
        task=task,
        status=scorecard.status,
        run_id=run.id,
        memo_path=result.get("report_path"),
        scorecard=scorecard,
    )


def run_benchmark(
    session_factory: SessionFactory,
    tasks: Iterable[BenchmarkTask],
    *,
    reports_dir: str | Path,
    root: Path = REPO_ROOT,
    controls: bool = False,
    method_describer: "MethodDescriber | None" = None,
    model: str | None = None,
) -> list[TaskRunResult]:
    results: list[TaskRunResult] = []
    for task in tasks:
        with session_factory() as session:
            result = run_local_task(
                session,
                task,
                reports_dir=reports_dir,
                root=root,
                method_describer=method_describer,
                model=model,
            )
        results.append(result)
        if controls:
            results.extend(build_controls(task, root=root))
    return results


def build_controls(task: BenchmarkTask, *, root: Path = REPO_ROOT) -> list[TaskRunResult]:
    """Deterministic extractive controls, scored on the same task.

    They are not Baseline A/B: no model rewrites anything, so `unsupported_claim_rate`
    cannot fail and `citation_locatability` is true by construction. Their useful numbers
    are fact coverage and report size — the ceiling a dump can reach.
    """
    from research_os.benchmark.controls import control_scorecards

    cards = control_scorecards(task, root=root)
    return [
        TaskRunResult(
            task=task,
            status=card.status,
            scorecard=card,
        )
        for card in cards
    ]


def write_scorecards(results: list[TaskRunResult], out_dir: str | Path) -> tuple[Path, Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "comparison_complete": False,
        "comparison_note": (
            "three-way comparison does not hold: Baseline A/B were not run "
            "(no LLM credential / no recorded report); only ResearchOS and "
            "extractive controls are in this scorecard"
        ),
        "results": [
            {
                "task_id": result.task.id,
                "status": result.status.value,
                "run_id": result.run_id,
                "memo_path": result.memo_path,
                "issues": [issue.model_dump() for issue in result.issues],
                "error": result.error,
                "scorecard": result.scorecard.to_dict() if result.scorecard else None,
            }
            for result in results
        ],
    }
    json_path = out / "scorecard.json"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = ["# P8 Benchmark Scorecard", "", f"Generated: {payload['generated_at']}", ""]
    lines.append(
        "> **三向对比未成立**：Baseline A/B 未执行（无 LLM 凭据、无录制报告）；"
        "本表只有 ResearchOS 与两条抽取式对照，不能当成“优于 Baseline”的证据。"
    )
    lines.append("")
    lines.append("| task | variant | status | facts | unsupported(major) | citations | memo chars |")
    lines.append("|---|---|---|---|---|---|---|")
    for result in results:
        card = result.scorecard
        if card is None:
            lines.append(
                f"| `{result.task.id}` | - | {result.status.value} | - | - | - | - |"
            )
            continue
        facts = card.metrics.get("citation_completeness")
        unsupported = card.metrics.get("unsupported_claim_rate")
        citations = card.metrics.get("citation_locatability")
        facts_text = (
            f"{facts.numerator}/{facts.denominator}"
            if facts and facts.numerator is not None and facts.denominator is not None
            else "-"
        )
        unsupported_text = (
            f"{unsupported.numerator}/{unsupported.denominator}"
            if unsupported and unsupported.numerator is not None
            else "-"
        )
        citations_text = (
            f"{citations.numerator}/{citations.denominator}"
            if citations and citations.numerator is not None
            else "-"
        )
        memo_chars = (card.cost.get("memo_chars") or {}).get("value", "-")
        lines.append(
            f"| `{card.task_id}` | `{card.variant}` | {card.status.value} | {facts_text} | "
            f"{unsupported_text} | {citations_text} | {memo_chars} |"
        )
    lines.append("")
    for result in results:
        if result.scorecard is not None:
            lines.append(result.scorecard.to_markdown())
            lines.append("")
        elif result.error:
            lines.append(f"### {result.task.id}")
            lines.append("")
            lines.append(f"- {result.status.value}: {result.error}")
            lines.append("")
    markdown_path = out / "scorecard.md"
    markdown_path.write_text("\n".join(lines), encoding="utf-8")
    return json_path, markdown_path


def select_tasks(directory: str | Path, ids: list[str] | None = None) -> list[BenchmarkTask]:
    tasks = load_tasks(directory)
    if not ids:
        return tasks
    selected = [task for task in tasks if task.id in set(ids)]
    missing = sorted(set(ids) - {task.id for task in selected})
    if missing:
        raise KeyError(f"unknown benchmark task id(s): {missing}")
    return selected

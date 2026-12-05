"""Wiring test: ``bench`` must pass a configured describer to the supervisor.

Without this, a real benchmark run silently falls back to heuristic-only mode
and produces ``llm_calls=0`` even when an API key and model are configured.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from research_os.benchmark import runner
from research_os.benchmark.metrics import MetricStatus
from research_os.benchmark.tasks import BenchmarkTask, SourceSpec


def test_run_local_task_forwards_method_describer(monkeypatch, tmp_path: Path) -> None:
    corpus = tmp_path / "paper.md"
    corpus.write_text("A tiny corpus for the describer wiring test.", encoding="utf-8")
    task = BenchmarkTask(
        id="tiny_describer",
        question="What does the paper propose?",
        sources=[SourceSpec(key="paper", title="Paper", path=str(corpus))],
    )
    captured: dict[str, object] = {}

    class FakeSupervisor:
        def __init__(self, session, **kwargs):
            captured.update(kwargs)

        def create_run(self, **kwargs):
            return SimpleNamespace(id="run_fake")

        def run_vertical_slice(self, run_id, sources, reports_dir, task=None):
            return {"report_path": str(tmp_path / "memo.md")}

    fake_describer = object()
    monkeypatch.setattr(runner, "Supervisor", FakeSupervisor)
    monkeypatch.setattr(
        runner,
        "score_run",
        lambda *args, **kwargs: SimpleNamespace(status=MetricStatus.MEASURED),
    )
    session = SimpleNamespace(commit=lambda: None, rollback=lambda: None)

    result = runner.run_local_task(
        session,
        task,
        reports_dir=tmp_path / "out",
        method_describer=fake_describer,
    )

    assert result.status == MetricStatus.MEASURED
    assert captured["method_describer"] is fake_describer

"""P1 comparison tests: report-level surfaces, unknowns preserved."""

from __future__ import annotations

from research_os.benchmark.comparison import (
    BaselineRun,
    build_comparison,
    discover_baseline_reports,
    render_markdown,
)
from research_os.benchmark.tasks import BenchmarkTask, CriticalFact, SourceSpec


def _task() -> BenchmarkTask:
    return BenchmarkTask(
        id="t1",
        question="Does MethodOne reduce parameters while keeping PSNR?",
        sources=[
            SourceSpec(key="a", title="A", path="a.pdf"),
            SourceSpec(key="b", title="B", path="b.pdf"),
            SourceSpec(key="c", title="C", path="c.pdf"),
        ],
        required_source_keys=["a", "b", "c"],
        critical_facts=[
            CriticalFact(id="f1", statement="x", source_key="a", must_match=["1"]),
            CriticalFact(id="f2", statement="y", source_key="b", must_match=["2"]),
            CriticalFact(id="f3", statement="z", source_key="c", must_match=["3"]),
        ],
    )


def _scorecard() -> dict:
    def metric(**kwargs):
        return kwargs

    return {
        "task_id": "t1",
        "run_id": "r1",
        "variant": "researchos",
        "status": "MEASURED",
        "metrics": {
            "report_claim_count": metric(value=12, status="MEASURED"),
            "report_critical_fact_coverage": metric(
                numerator=2, denominator=3, value=0.667, status="MEASURED", note="strict"
            ),
            "report_critical_fact_coverage_loose": metric(
                numerator=3, denominator=3, value=1.0, status="MEASURED", note="loose"
            ),
            "report_source_coverage": metric(
                numerator=3, denominator=3, value=1.0, status="MEASURED", note="sources"
            ),
            "report_citation_locatability": metric(
                numerator=12, denominator=12, value=1.0, status="MEASURED", note="offsets"
            ),
            "report_unsupported_rate": metric(
                numerator=0, denominator=12, value=0.0, status="MEASURED", note="constructional"
            ),
            "report_citation_support": metric(status="NOT_MEASURED", note="no judge"),
            "contradiction_recall": metric(status="NOT_MEASURED", note="no labels"),
            "ledger_claim_count": metric(value=217, status="MEASURED"),
        },
        "cost": {
            "llm_calls": {"value": 3, "status": "MEASURED"},
            "llm_total_tokens": {"value": 27258, "status": "MEASURED"},
            "wall_clock_seconds": {"value": 94.97, "status": "MEASURED"},
            "cost_usd": {"value": None, "status": "NOT_APPLICABLE"},
        },
    }


def _run(variant: str, index: int, claims: int, locatable: int, unsupported: int) -> BaselineRun:
    return BaselineRun(
        variant=variant,
        run_index=index,
        report_path=f"run{index}/{variant}/t1.json",
        model="test-model",
        created_at="2026-11-17T10:00:00+00:00",
        status="MEASURED",
        claims=claims,
        chars=500,
        locatable=locatable,
        unsupported=unsupported,
        facts=2,
        fact_total=3,
        fact_ids=("f1", "f2"),
        sources=3,
        source_total=3,
        source_keys=("a", "b", "c"),
    )


def test_comparison_preserves_unknowns_and_refuses_a_winner() -> None:
    payload = build_comparison(
        _task(),
        _scorecard(),
        {
            "baseline_a": [_run("baseline_a", 1, 6, 5, 1)],
            "baseline_b": [_run("baseline_b", 1, 4, 3, 1)],
        },
    )

    assert payload["verdict"]["can_claim_researchos_better"] is False
    assert payload["researchos"]["strict_facts"] == {
        "covered": 2,
        "total": 3,
        "note": "strict",
    }
    assert payload["baselines"]["baseline_a"]["claims_total"] == 6
    assert payload["baselines"]["baseline_a"]["locatable_total"] == 5
    assert payload["baselines"]["baseline_b"]["fact_coverage"][0]["covered"] == 2

    memo = render_markdown(payload)
    assert "NOT_MEASURED" in memo
    assert "不能得出 ResearchOS 优于 Baseline" in memo
    assert "Baseline A 在严格关键事实覆盖上与 ResearchOS 打平" in memo


def test_empty_baseline_is_not_a_zero_result() -> None:
    payload = build_comparison(_task(), _scorecard(), {"baseline_a": [], "baseline_b": []})
    assert payload["baselines"]["baseline_a"]["status"] == "NOT_MEASURED"
    assert payload["baselines"]["baseline_a"]["model"] is None
    assert "NOT_MEASURED" in render_markdown(payload)


def test_discover_baseline_reports_reads_direct_and_run_layouts(tmp_path) -> None:
    direct = tmp_path / "baseline_a" / "t1.json"
    direct.parent.mkdir(parents=True)
    direct.write_text("{}", encoding="utf-8")
    run2 = tmp_path / "run2" / "baseline_a" / "t1.json"
    run2.parent.mkdir(parents=True)
    run2.write_text("{}", encoding="utf-8")

    found = discover_baseline_reports(tmp_path, "t1", "baseline_a")
    assert found == [direct, run2]

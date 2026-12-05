"""Five-task P1 panel tests: denominators and non-superiority boundaries."""

from __future__ import annotations

from research_os.benchmark.comparison import BaselineRun
from research_os.benchmark.panel import build_panel, render_panel_markdown
from research_os.benchmark.tasks import BenchmarkTask, CriticalFact, SourceSpec


def _task(task_id: str) -> BenchmarkTask:
    return BenchmarkTask(
        id=task_id,
        question="Does the method reduce parameters?",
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


def _card(task_id: str, facts: int, sources: int = 3, locatable: int = 12, completeness: int | None = None) -> dict:
    def metric(**kwargs):
        return kwargs

    result = {
        "task_id": task_id,
        "run_id": f"run_{task_id}",
        "variant": "researchos",
        "model": "test-model",
        "status": "MEASURED",
        "metrics": {
            "report_claim_count": metric(value=12, status="MEASURED"),
            "report_critical_fact_coverage": metric(
                numerator=facts, denominator=3, value=facts / 3, status="MEASURED"
            ),
            "report_critical_fact_coverage_loose": metric(
                numerator=facts, denominator=3, value=facts / 3, status="MEASURED"
            ),
            "report_source_coverage": metric(
                numerator=sources, denominator=3, value=sources / 3, status="MEASURED"
            ),
            "report_citation_locatability": metric(
                numerator=locatable, denominator=12, value=1.0, status="MEASURED"
            ),
            "report_unsupported_rate": metric(
                numerator=0, denominator=12, value=0.0, status="MEASURED"
            ),
            "report_citation_support": metric(status="NOT_MEASURED"),
            "contradiction_recall": metric(status="NOT_MEASURED"),
            "ledger_claim_count": metric(value=100, status="MEASURED"),
        },
        "cost": {
            "llm_calls": {"value": 3, "status": "MEASURED"},
            "llm_total_tokens": {"value": 10000, "status": "MEASURED"},
            "wall_clock_seconds": {"value": 50.0, "status": "MEASURED"},
            "cost_usd": {"value": None, "status": "NOT_APPLICABLE"},
        },
    }
    if completeness is not None:
        result["metrics"]["citation_completeness"] = metric(
            numerator=completeness, denominator=3, value=completeness / 3, status="MEASURED"
        )
    return result


def _run(task_id: str, variant: str, index: int, facts: int, sources: int) -> BaselineRun:
    return BaselineRun(
        variant=variant,
        run_index=index,
        report_path=f"run{index}/{variant}/{task_id}.json",
        model="test-model",
        created_at="2026-11-17T10:00:00+00:00",
        status="MEASURED",
        claims=6,
        chars=500,
        locatable=6,
        unsupported=0,
        facts=facts,
        fact_total=3,
        fact_ids=("f1",) if facts else (),
        sources=sources,
        source_total=3,
        source_keys=("a",) if sources else (),
    )


def test_panel_counts_are_per_report_and_keep_unknowns() -> None:
    tasks = [_task("t1"), _task("t2")]
    cards = {"t1": _card("t1", facts=2), "t2": _card("t2", facts=3)}
    runs = {
        "t1": {
            "baseline_a": [_run("t1", "baseline_a", 1, 2, 3), _run("t1", "baseline_a", 2, 0, 2)],
            "baseline_b": [_run("t1", "baseline_b", 1, 0, 1)],
        },
        "t2": {
            "baseline_a": [_run("t2", "baseline_a", 1, 0, 1)],
            "baseline_b": [_run("t2", "baseline_b", 1, 0, 1)],
        },
    }
    payload = build_panel(tasks, cards, runs)

    assert payload["aggregate"]["researchos"]["facts"] == 5
    assert payload["aggregate"]["researchos"]["fact_total"] == 6
    assert payload["aggregate"]["researchos"]["reports_with_2plus"] == 2
    assert payload["aggregate"]["researchos"]["reports_with_all"] == 1
    assert payload["aggregate"]["baseline_a"]["facts"] == 2
    assert payload["aggregate"]["baseline_a"]["fact_total"] == 9
    assert payload["aggregate"]["baseline_a"]["reports"] == 3
    assert payload["verdict"]["can_claim_researchos_better"] is False

    memo = render_panel_markdown(payload)
    assert "NOT_MEASURED" in memo
    assert "不能写成正确率领先" in memo
    assert "单份报告预算不同" in memo


def test_panel_compares_reports_not_the_claim_ledger() -> None:
    """ResearchOS reports cite only the selected 12 claims. Compare that report
    coverage to Baseline reports, not the larger ledger-wide completeness."""
    payload = build_panel(
        [_task("t1")],
        {"t1": _card("t1", facts=2, completeness=3)},
        {"t1": {"baseline_a": [_run("t1", "baseline_a", 1, 2, 3)], "baseline_b": []}},
    )

    ros = payload["aggregate"]["researchos"]
    assert ros["facts"] == 2 and ros["fact_total"] == 3
    assert ros["ledger_facts"] == 3


def test_panel_missing_baseline_is_not_zero_quality() -> None:
    payload = build_panel(
        [_task("t1")],
        {"t1": _card("t1", facts=2)},
        {"t1": {"baseline_a": [], "baseline_b": []}},
    )
    assert payload["aggregate"]["baseline_a"]["status"] == "NOT_MEASURED"
    assert payload["aggregate"]["baseline_a"]["facts"] == 0
    assert "NOT_MEASURED" in render_panel_markdown(payload)


def test_panel_names_the_model_when_all_three_report_the_same_one() -> None:
    runs = {
        "baseline_a": [_run("t1", "baseline_a", 1, facts=1, sources=3)],
        "baseline_b": [_run("t1", "baseline_b", 1, facts=1, sources=3)],
    }
    payload = build_panel([_task("t1")], {"t1": _card("t1", facts=2)}, {"t1": runs})

    assert payload["aggregate"]["researchos"]["model"] == "test-model"
    assert "三者均为 `test-model`" in render_panel_markdown(payload)


def test_panel_shows_a_failed_human_review_without_using_it_as_the_metric() -> None:
    payload = build_panel(
        [_task("t1")],
        {"t1": _card("t1", facts=2)},
        {"t1": {"baseline_a": [_run("t1", "baseline_a", 1, 2, 3)], "baseline_b": []}},
        human_review={
            "status": "HUMAN_REVIEW_30_FAILED_GATE",
            "overall": {"observed": 0.7, "kappa": -0.1157, "pabak": 0.4},
            "prior_anchor_conflicts": {"ROS:report:t1:03": {"human": "supported", "prior": "unsupported"}},
        },
        user_adjudication={
            "status": "USER_ADJUDICATED_AI_PREFERRED",
            "disagreements": [{"review_id": "CAL-01"}],
        },
    )
    memo = render_panel_markdown(payload)
    assert "## 30 条人工复核" in memo
    assert "HUMAN_REVIEW_30_FAILED_GATE" in memo
    assert "κ：-0.1157" in memo
    assert "与旧人工锚点冲突（原人工标签）：1 条" in memo
    assert "## 用户复审裁决" in memo
    assert "USER_ADJUDICATED_AI_PREFERRED" in memo
    assert "人工/AI 分歧：1 条" in memo
    assert "| 语义引用支持 | `NOT_MEASURED`" in memo


def test_panel_applies_human_anchors_only_to_matching_current_items() -> None:
    payload = build_panel(
        [_task("t1")],
        {"t1": _card("t1", facts=2)},
        {"t1": {"baseline_a": [_run("t1", "baseline_a", 1, 2, 3)], "baseline_b": []}},
        support_labels={
            "ROS:c1": "supported",
            "ROS:c2": "partial",
            "BA:c1": "supported",
        },
        support_anchors={"ROS:c2": "unsupported"},
        support_profile="a_v6",
    )

    screening = payload["support_screening"]
    assert screening["status"] == "HUMAN_ANCHORED_SCREENING"
    assert screening["systems"]["researchos"]["strict_rate"] == 0.5
    assert screening["systems"]["researchos"]["lenient_rate"] == 0.5
    assert screening["human_anchors"]["n"] == 1
    assert screening["human_anchors"]["disagreements"]["ROS:c2"] == {
        "ai": "partial",
        "human": "unsupported",
    }
    memo = render_panel_markdown(payload)
    assert "AI 全文筛查 + 人工锚点" in memo
    assert "人工锚点 1 条" in memo
    assert "| 语义引用支持 | `NOT_MEASURED`" in memo


def test_panel_keeps_support_screening_out_of_the_main_metric() -> None:
    payload = build_panel(
        [_task("t1")],
        {"t1": _card("t1", facts=2)},
        {"t1": {"baseline_a": [_run("t1", "baseline_a", 1, 2, 3)], "baseline_b": []}},
        support_labels={
            "ROS:c1": "supported",
            "ROS:c2": "partial",
            "BA:c1": "supported",
            "BB:c1": "unsupported",
        },
        support_profile="a_v6",
    )

    screening = payload["support_screening"]
    assert screening["status"] == "SCREENING_ONLY"
    assert screening["systems"]["researchos"]["strict_rate"] == 0.5
    assert screening["systems"]["researchos"]["lenient_rate"] == 1.0
    memo = render_panel_markdown(payload)
    assert "SCREENING_ONLY" in memo
    assert "50.0%（1/2 strict" in memo
    assert "| 语义引用支持 | `NOT_MEASURED`" in memo

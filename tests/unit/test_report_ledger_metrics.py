"""P2 red tests: ClaimLedger vs ResearchReport separation.

These tests intentionally import symbols that do not exist yet; the first run
must fail at import time.  The implementation lives in
`research_os.reporting.artifacts` and `research_os.benchmark.metrics`.
"""

from __future__ import annotations

from unittest.mock import patch

import research_os.benchmark.metrics as metrics_module
from research_os.benchmark.metrics import (
    CitationCheck,
    MetricStatus,
    citation_support_metric,
    cost_report,
    report_metrics,
)
from research_os.benchmark.tasks import BenchmarkTask, CriticalFact, SourceSpec
from research_os.domain.enums import ClaimStatus, SourceType
from research_os.domain.models import Claim, Evidence, ResearchBudget, ResearchRun, SourceVersion
from research_os.reporting.artifacts import (
    ClaimKind,
    build_claim_ledger,
    classify_claim,
    render_research_report,
    select_report_claims,
)
from research_os.reporting.memo import RunGraph, render_memo


def _source() -> SourceVersion:
    return SourceVersion(
        id="sv1",
        work_id="w1",
        source_type=SourceType.PDF,
        title="Paper",
        verified=True,
    )


def _evidence(text: str, evidence_id: str = "e1") -> Evidence:
    return Evidence(
        id=evidence_id,
        source_version_id="sv1",
        text=text,
        chunk_id=None,
        char_start=0,
        char_end=len(text),
    )


def _claim(text: str, claim_id: str, status: ClaimStatus = ClaimStatus.SUPPORTED) -> Claim:
    return Claim(id=claim_id, text=text, status=status)


def _task() -> BenchmarkTask:
    return BenchmarkTask(
        id="t1",
        question="Does the method improve SIDD?",
        sources=[SourceSpec(key="p", title="Paper", path="x")],
        critical_facts=[
            CriticalFact(
                id="cf1",
                statement="0.44 dB improvement",
                source_key="p",
                must_match=["0.44 dB"],
            )
        ],
    )


def _graph(claims: list[Claim], supports: dict[str, list[Evidence]] | None = None) -> RunGraph:
    evidence = [ev for items in (supports or {}).values() for ev in items]
    return RunGraph(
        run_id="r1",
        question_text="Does the method improve SIDD?",
        sources=[_source()],
        evidence=evidence,
        claims=claims,
        supports=supports or {},
    )


def test_t1_ledger_and_report_have_different_denominators() -> None:
    good = _claim("We report a 0.44 dB improvement on SIDD.", "c1")
    table = _claim("Method Source PSNR SSIM 25.11 0.933 0.112 UniUIR", "c2")
    graph = _graph([good, table], {"c1": [_evidence(good.text)]})
    ledger = build_claim_ledger(graph)
    selected = select_report_claims(graph)

    assert ledger["claim_count"] == 2
    assert ledger["claim_kind_counts"][ClaimKind.TABLE_FRAGMENT.value] == 1
    assert [claim.id for claim in selected] == ["c1"]
    assert len(selected) < ledger["claim_count"]


def test_t2_table_figure_and_truncated_claims_are_not_report_eligible() -> None:
    assert classify_claim("Method Source PSNR SSIM 25.11 0.933") == ClaimKind.TABLE_FRAGMENT
    assert classify_claim("Type Method Venue PSNR (↑) SSIM (↑) Pix2pix CVPR 2017 28.02 0.8547") == ClaimKind.TABLE_FRAGMENT
    assert classify_claim("Fig. 4. Sample 1 Reference Sample 2 Reference") == ClaimKind.FIGURE_CAPTION
    assert classify_claim("2: PSNR comparison with representative methods in the three-degradation setting.") == ClaimKind.FIGURE_CAPTION
    assert classify_claim("VII, they achieve average PSNR values of 32.74 dB.") == ClaimKind.TRUNCATED
    assert classify_claim("V reports the results of models trained on five degradations.") == ClaimKind.TRUNCATED
    assert classify_claim("AnyIR achieves 16.78 dB PSNR, outperforming MoCE-IR (Tab.") == ClaimKind.TRUNCATED
    assert classify_claim("prompts and AASM enhances the model's degradation awareness.") == ClaimKind.TRUNCATED
    assert classify_claim("Although MLLE [19] tend to achieve higher scores, Fig.") == ClaimKind.TRUNCATED
    assert classify_claim("While still achieving superior restoration accuracy.") == ClaimKind.TRUNCATED
    assert classify_claim("We report a 0.44 dB improvement on SIDD.") == ClaimKind.FINDING
    # A flattened result table and a paper-scaffolding sentence both look like
    # prose findings to a numeric heuristic; neither states a result.
    dump = (
        "Runtime (s) Method FLOPs ↓Resolution SSIM ↑Phone #1 Phone #2 "
        "name (G) (px) CPU GPU CPU GPU SRMDNF [45] 951 800×800 0.965 ✗ ✗"
    )
    assert classify_claim(dump) == ClaimKind.TABLE_FRAGMENT
    assert (
        classify_claim(
            "As we will prove in Section 5, this model achieves competitive "
            "performance while processing Full-HD images in real-time."
        )
        == ClaimKind.META
    )
    assert (
        classify_claim("SSIM perceptual metric results are reported for the SYNTH dataset [9].")
        == ClaimKind.META
    )


def test_t3_empty_report_is_not_measured_not_zero() -> None:
    graph = _graph([_claim("Method Source PSNR SSIM 25.11 0.933", "c2")])
    metrics = report_metrics(
        graph,
        _task(),
        CitationCheck(passed=0, total=0, passed_evidence_ids=set(), failures=[]),
    )
    assert metrics["report_claim_count"].value == 0
    assert metrics["report_citation_support"].status == MetricStatus.NOT_MEASURED
    assert metrics["report_critical_fact_coverage"].status == MetricStatus.NOT_MEASURED
    assert metrics["report_concision"].status == MetricStatus.NOT_MEASURED


def test_t4_report_render_does_not_dump_the_ledger() -> None:
    claims = [
        _claim("We report a 0.44 dB improvement on SIDD.", "c1"),
        _claim("Method Source PSNR SSIM 25.11 0.933 0.112 UniUIR", "c2"),
    ]
    graph = _graph(claims, {"c1": [_evidence(claims[0].text)]})
    report = render_research_report(graph)
    memo = render_memo(graph)

    assert "0.44 dB improvement" in report
    assert "Method Source PSNR" not in report
    assert "Finding 1" not in report
    assert len(report) < len(memo)


def test_t5_report_selection_is_unique_and_deterministic() -> None:
    claims = [
        _claim("We report a 0.44 dB improvement on SIDD.", "c1"),
        _claim("We report a 0.51 dB improvement on SIDD.", "c2"),
    ]
    graph = _graph(claims, {"c1": [_evidence(claims[0].text)], "c2": [_evidence(claims[1].text)]})
    first = [claim.id for claim in select_report_claims(graph, max_claims=2)]
    second = [claim.id for claim in select_report_claims(graph, max_claims=2)]
    assert first == second == ["c1", "c2"]


def test_t6_report_citation_support_is_not_measured_until_calibrated() -> None:
    graph = _graph([_claim("We report a 0.44 dB improvement on SIDD.", "c1")])
    metrics = report_metrics(
        graph,
        _task(),
        CitationCheck(passed=1, total=1, passed_evidence_ids={"e1"}, failures=[]),
    )
    assert metrics["report_citation_support"].status == MetricStatus.NOT_MEASURED
    assert metrics["report_citation_support"].value is None


def test_t7_legacy_citation_support_stays_not_measured() -> None:
    metric = citation_support_metric()
    assert metric.status == MetricStatus.NOT_MEASURED
    assert metric.value is None


def test_t8_ledger_records_primary_evidence_and_verbatim_flag() -> None:
    text = "We report a 0.44 dB improvement on SIDD."
    claim = _claim(text, "c1")
    graph = _graph([claim], {"c1": [_evidence(text, "e2"), _evidence(text, "e1")]})
    ledger = build_claim_ledger(graph)
    row = ledger["claims"][0]

    assert row["claim_id"] == "c1"
    assert row["primary_evidence_id"] == "e1"
    assert row["verbatim_evidence"] is True
    assert row["claim_kind"] == ClaimKind.FINDING.value


def test_t8b_primary_evidence_prefers_the_sentence_that_matches_the_claim() -> None:
    """A merged claim can carry a same-topic support row that is not its text.

    aioir_002:07 cited "While simpler methods such as WaterNet..." for a claim
    about Waternet's confidence maps; sorting by evidence id picked the wrong
    sentence and the citation-support judge then had to judge a mismatch.
    """
    text = (
        "For instance, Waternet [4] integrates enhanced input modes with "
        "confidence maps to generate improved images."
    )
    wrong = (
        "While simpler methods such as WaterNet [4] benefit from preprocessed "
        "inputs, more advanced architectures achieve better performance."
    )
    claim = _claim(text, "c1")
    graph = _graph(
        [claim],
        {"c1": [_evidence(wrong, "e_58a7a6c0f1f9"), _evidence(text, "e_b5b822889728")]},
    )
    row = build_claim_ledger(graph)["claims"][0]
    assert row["primary_evidence_id"] == "e_b5b822889728"


def test_report_marks_a_citation_retracted_by_the_source() -> None:
    text = "MIRNet obtains 0.69 dB improvement over DeepUPE5 [100] on the Adobe-FiveK dataset."
    claim = _claim(text, "c1")
    claim.conditions = ["cited_value_disputed_by_source"]
    graph = _graph([claim], {"c1": [_evidence(text, "e1")]})
    report = render_research_report(graph)
    assert "source note disputes the cited value" in report


def test_report_adds_antecedent_for_an_anaphora_led_finding() -> None:
    text = "However, this comes at the cost of slightly degraded performance, with PSNR dropping to 24.75 dB."
    claim = _claim(text, "c1")
    graph = _graph([claim], {"c1": [_evidence(text, "e1")]})
    graph.evidence_excerpts = {
        "e1": (
            "Conversely, reducing the number of diffusion steps can drastically "
            "reduce the inference time. " + text
        )
    }
    report = render_research_report(graph)
    assert "_Context:" in report
    assert "reducing the number of diffusion steps" in report


def test_t9_task_critical_fact_is_selected_before_generic_findings() -> None:
    generic = _claim("We report a 0.91 dB improvement on SIDD.", "c1")
    fact = _claim("Our method yields a 0.44 dB improvement on SIDD.", "c2")
    graph = _graph(
        [generic, fact],
        {"c1": [_evidence(generic.text)], "c2": [_evidence(fact.text, "e2")]},
    )
    selected = select_report_claims(graph, task=_task(), max_claims=1)
    assert [claim.id for claim in selected] == ["c2"]
    metrics = report_metrics(
        graph,
        _task(),
        CitationCheck(passed=1, total=1, passed_evidence_ids={"e2"}, failures=[]),
    )
    assert metrics["report_critical_fact_coverage"].numerator == 1


def test_t12_report_source_coverage_uses_selected_report_claims() -> None:
    good = _claim("We report a 0.44 dB improvement on SIDD.", "c1")
    graph = _graph([good], {"c1": [_evidence(good.text)]})
    task = _task().model_copy(update={"required_source_keys": ["p"]})
    metrics = report_metrics(
        graph,
        task,
        CitationCheck(passed=1, total=1, passed_evidence_ids={"e1"}, failures=[]),
    )
    assert metrics["report_source_coverage"].value == 1.0
    assert metrics["report_completeness"].value == metrics["report_critical_fact_coverage"].value


def test_t13_report_names_uncovered_critical_facts() -> None:
    graph = _graph([_claim("We propose a new restoration framework.", "c1")])
    report = render_research_report(graph, task=_task())
    assert "1/1 critical fact(s) are not covered" in report


def _fake_run(cost_configured: bool):
    class FakeRunRepo:
        def __init__(self, session):
            self.session = session

        def get(self, run_id):
            return ResearchRun(
                id=run_id,
                question_id="q1",
                budget=ResearchBudget(
                    llm_calls=1,
                    cost_usd=0.0,
                    cost_price_configured=cost_configured,
                ),
            )

    class FakeEventRepo:
        def __init__(self, session):
            self.session = session

        def list_by_run(self, run_id):
            return []

    return FakeRunRepo, FakeEventRepo


def test_t10_cost_usd_without_price_is_not_applicable_not_zero() -> None:
    graph = _graph([])
    run_repo, event_repo = _fake_run(cost_configured=False)
    with patch.object(metrics_module, "SqlRunRepository", run_repo), patch.object(
        metrics_module, "SqlEventRepository", event_repo
    ):
        report = cost_report(None, graph, "r1")
    assert report["cost_usd"]["value"] is None
    assert report["cost_usd"]["status"] == MetricStatus.NOT_APPLICABLE.value


def test_t11_cost_usd_with_configured_price_is_measured_zero() -> None:
    graph = _graph([])
    run_repo, event_repo = _fake_run(cost_configured=True)
    with patch.object(metrics_module, "SqlRunRepository", run_repo), patch.object(
        metrics_module, "SqlEventRepository", event_repo
    ):
        report = cost_report(None, graph, "r1")
    assert report["cost_usd"]["value"] == 0.0
    assert report["cost_usd"]["status"] == MetricStatus.MEASURED.value

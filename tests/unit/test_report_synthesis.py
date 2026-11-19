"""P3 tests: non-verbatim report synthesis, validation and metrics."""

from __future__ import annotations

from research_os.benchmark.metrics import (
    CitationCheck,
    MetricStatus,
    fact_matches_loose,
    loose_fact_details,
)
from research_os.benchmark.tasks import (
    BenchmarkTask,
    CriticalFact,
    LooseMatch,
    SourceSpec,
)

LOOSE_NOTE = (
    "paraphrase-robust coverage proxy (all numbers + one anchor term + named source); "
    "not a semantic support judgment"
)
from research_os.domain.enums import ClaimStatus, SourceType
from research_os.domain.models import Claim, Evidence, SourceVersion
from research_os.reporting.artifacts import ReportClaim
from research_os.reporting.memo import RunGraph
from research_os.reporting.synthesis import (
    ReportSynthesizer,
    SynthesisClaimDraft,
    SynthesisResponse,
    render_synthesized_report,
    synthesize_offline,
    synthesis_metrics,
    validate_synthesis,
)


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


def _claim(text: str, claim_id: str = "c1") -> Claim:
    return Claim(id=claim_id, text=text, status=ClaimStatus.SUPPORTED)


def _task() -> BenchmarkTask:
    return BenchmarkTask(
        id="t1",
        question="Does the method improve SIDD?",
        sources=[SourceSpec(key="p", title="Paper", path="x")],
        required_source_keys=["p"],
        critical_facts=[
            CriticalFact(
                id="cf1",
                statement="0.44 dB improvement",
                source_key="p",
                must_match=["0.44 dB"],
            )
        ],
    )


def _graph() -> RunGraph:
    claim = _claim("We report a 0.44 dB improvement on SIDD.")
    evidence = _evidence(claim.text)
    return RunGraph(
        run_id="r1",
        question_text="Does the method improve SIDD?",
        sources=[_source()],
        evidence=[evidence],
        claims=[claim],
        supports={"c1": [evidence]},
    )


def test_offline_synthesis_is_not_verbatim_and_keeps_citations() -> None:
    graph = _graph()
    attempt = synthesize_offline(graph, task=_task())
    assert attempt.error is None
    assert len(attempt.claims) == 1
    claim = attempt.claims[0]
    assert claim.mode == "offline"
    assert claim.evidence_ids == ("e1",)
    assert claim.text != "We report a 0.44 dB improvement on SIDD."
    assert "0.44" in claim.text


def test_validator_rejects_unknown_evidence_fabricated_numbers_and_verbatim() -> None:
    graph = _graph()
    selected = graph.claims
    drafts = [
        SynthesisClaimDraft(
            text="The method improves SIDD by 0.44 dB in the reported experiment.",
            evidence_ids=["e1"],
            claim_ids=["c1"],
        ),
        SynthesisClaimDraft(
            text="The method improves SIDD by 0.44 dB and reaches 99.9 dB.",
            evidence_ids=["e1"],
            claim_ids=["c1"],
        ),
        SynthesisClaimDraft(
            text="The method improves SIDD by 0.44 dB in the reported experiment.",
            evidence_ids=["e_missing"],
            claim_ids=["c1"],
        ),
        SynthesisClaimDraft(
            text="We report a 0.44 dB improvement on SIDD.",
            evidence_ids=["e1"],
            claim_ids=["c1"],
        ),
    ]
    claims, rejected = validate_synthesis(drafts, graph, selected)
    assert len(claims) == 1
    assert claims[0].mode == "llm"
    assert any("unsupported number" in reason for reason in rejected)
    assert any("unknown evidence id" in reason for reason in rejected)
    assert any("verbatim" in reason for reason in rejected)


class _FakeProvider:
    last_prompt_tokens = 12
    last_completion_tokens = 20
    last_cost_usd = None

    async def generate(self, messages, response_model=None):
        assert response_model is SynthesisResponse
        return SynthesisResponse(
            claims=[
                SynthesisClaimDraft(
                    text="The method improves SIDD by 0.44 dB in the reported experiment.",
                    evidence_ids=["e1"],
                    claim_ids=["c1"],
                )
            ]
        )


def test_llm_synthesizer_uses_schema_and_returns_validated_claims() -> None:
    graph = _graph()
    attempt = ReportSynthesizer(_FakeProvider()).synthesize(graph, task=_task())
    assert attempt.error is None
    assert len(attempt.claims) == 1
    assert attempt.claims[0].mode == "llm"
    assert attempt.prompt_tokens == 12
    assert attempt.completion_tokens == 20


def test_synthesis_metrics_are_report_level_and_support_stays_unmeasured() -> None:
    graph = _graph()
    claims = [
        ReportClaim(
            text="The cited evidence indicates that the method improves SIDD by 0.44 dB.",
            evidence_ids=("e1",),
            claim_ids=("c1",),
            mode="offline",
        )
    ]
    checked = CitationCheck(passed=1, total=1, passed_evidence_ids={"e1"}, failures=[])
    text = render_synthesized_report(graph, claims, task=_task())
    metrics = synthesis_metrics(graph, _task(), claims, checked, text)
    assert metrics["report_claim_count"].value == 1
    assert metrics["report_verbatim_rate"].value == 0.0
    assert metrics["report_synthesis_rate"].value == 1.0
    assert metrics["report_citation_support"].status == MetricStatus.NOT_MEASURED
    assert metrics["report_citation_locatability"].value == 1.0
    assert metrics["report_source_coverage"].value == 1.0
    assert metrics["report_critical_fact_coverage"].value == 1.0


def test_synthesized_report_has_no_table_fragment() -> None:
    graph = _graph()
    claims = [
        ReportClaim(
            text="The cited evidence indicates that the method improves SIDD by 0.44 dB.",
            evidence_ids=("e1",),
            claim_ids=("c1",),
            mode="offline",
        )
    ]
    report = render_synthesized_report(graph, claims, task=_task())
    assert "cited evidence" in report
    assert "Method Source PSNR" not in report
    assert "0.44 dB" in report


# --------------------------------------------------------------------------- #
# P3c T2: loose paraphrase-robust coverage, four hard negatives + paraphrase.
# --------------------------------------------------------------------------- #


def _psnr_fact() -> CriticalFact:
    return CriticalFact(
        id="cf1",
        statement="A UniUIR efficiency variant drops to 24.75 dB PSNR.",
        source_key="p",
        must_match=["24.75 dB"],
        loose_match=LooseMatch(numbers=["24.75"], any_of=["PSNR"]),
    )


def _psnr_task() -> BenchmarkTask:
    return BenchmarkTask(
        id="t1",
        question="Does the method improve PSNR?",
        sources=[SourceSpec(key="p", title="Paper", path="x")],
        required_source_keys=["p"],
        critical_facts=[_psnr_fact()],
    )


def test_loose_match_rejects_number_token_collisions_and_wrong_entity() -> None:
    fact = _psnr_fact()

    # Negative 1: 124.75 must not satisfy the 24.75 whole-number token.
    ok, details = fact_matches_loose(fact, "The PSNR drops to 124.75 dB.")
    assert ok is False
    assert set(details.keys()) == {
        "fact_id",
        "covered",
        "numbers_required",
        "numbers_found",
        "numbers_missing",
        "any_of",
        "any_of_found",
        "reason",
    }

    # 24.750 must not satisfy 24.75 either.
    ok, _ = fact_matches_loose(fact, "The PSNR reaches 24.750.")
    assert ok is False

    # Negative 2: 0.30 must not be hit by the 0.03 token.
    fact_030 = CriticalFact(
        id="cf2",
        statement="0.30 PSNR",
        source_key="p",
        must_match=["0.30 dB"],
        loose_match=LooseMatch(numbers=["0.30"], any_of=["PSNR"]),
    )
    ok, _ = fact_matches_loose(fact_030, "PSNR of 0.03 is reported.")
    assert ok is False

    # Negative 3: wrong entity — anchor PSNR absent, SSIM present instead.
    ok, _ = fact_matches_loose(fact, "The SSIM reaches 24.75 on SIDD.")
    assert ok is False


def test_loose_match_accepts_paraphrased_claim() -> None:
    ok, details = fact_matches_loose(
        _psnr_fact(), "The cited evidence reports a PSNR drop to 24.75 dB."
    )
    assert ok is True
    assert details["covered"] is True


def test_loose_fact_details_require_named_source_for_coverage() -> None:
    fact = _psnr_fact()

    # Negative 4: text matches but the cited source does not match the fact's source.
    bad = loose_fact_details(fact, [("c1", "a PSNR drop to 24.75 dB", False)])
    assert bad["covered"] is False
    assert bad["source_matched"] is False
    assert bad["matched_claim_ids"] == []

    good = loose_fact_details(fact, [("c1", "a PSNR drop to 24.75 dB", True)])
    assert good["covered"] is True
    assert good["source_matched"] is True
    assert good["matched_claim_ids"] == ["c1"]
    assert set(good.keys()) == {
        "fact_id",
        "covered",
        "matched_claim_ids",
        "numbers_required",
        "numbers_found",
        "numbers_missing",
        "any_of",
        "any_of_found",
        "source_matched",
        "reason",
    }


def test_synthesis_metrics_expose_loose_metric_with_fixed_note() -> None:
    graph = _graph()
    claims = [
        ReportClaim(
            text="The cited evidence indicates a PSNR drop to 24.75 dB.",
            evidence_ids=("e1",),
            claim_ids=("c1",),
            mode="offline",
        )
    ]
    checked = CitationCheck(passed=1, total=1, passed_evidence_ids={"e1"}, failures=[])
    task = _psnr_task()
    text = render_synthesized_report(graph, claims, task=task)
    metrics = synthesis_metrics(graph, task, claims, checked, text)

    loose = metrics["report_critical_fact_coverage_loose"]
    assert loose.note == LOOSE_NOTE
    assert loose.status == MetricStatus.MEASURED
    assert loose.value == 1.0

    # Exact coverage is unchanged by the loose metric.
    exact = metrics["report_critical_fact_coverage"]
    assert exact.value == 1.0
    assert exact.status == MetricStatus.MEASURED


def test_synthesis_loose_metric_is_not_applicable_without_spec() -> None:
    graph = _graph()
    claims = [
        ReportClaim(
            text="The cited evidence indicates that the method improves SIDD by 0.44 dB.",
            evidence_ids=("e1",),
            claim_ids=("c1",),
            mode="offline",
        )
    ]
    checked = CitationCheck(passed=1, total=1, passed_evidence_ids={"e1"}, failures=[])
    metrics = synthesis_metrics(graph, _task(), claims, checked, "report body")

    loose = metrics["report_critical_fact_coverage_loose"]
    assert loose.status == MetricStatus.NOT_APPLICABLE
    assert "cf1" in loose.note

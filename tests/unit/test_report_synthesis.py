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
from research_os.reporting.memo import RunGraph, centered_evidence_excerpt
from research_os.reporting.synthesis import (
    SYSTEM_PROMPT,
    ReportSynthesizer,
    SynthesisClaimDraft,
    SynthesisResponse,
    _candidate_payload,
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


def test_prompt_encourages_context_plus_evidence() -> None:
    assert "context + evidence" in SYSTEM_PROMPT
    assert "exact evidence-only" in SYSTEM_PROMPT


def test_prompt_requires_document_level_context() -> None:
    assert "DOCUMENT CONTEXT" in SYSTEM_PROMPT
    assert "document-level information" in SYSTEM_PROMPT
    assert "Do not merely repeat" in SYSTEM_PROMPT


def test_candidate_payload_includes_document_context() -> None:
    graph = _graph()
    graph.evidence_excerpts = {
        "e1": "Table VIII reports the SIDD denoising protocol at sigma=15. "
        "We report a 0.44 dB improvement on SIDD."
    }
    payload = _candidate_payload(graph, graph.claims, _task())
    assert "DOCUMENT CONTEXT [e1]" in payload
    assert "sigma=15" in payload
    plain = _candidate_payload(_graph(), graph.claims, _task())
    assert "DOCUMENT CONTEXT" not in plain


def test_validator_accepts_context_number_from_cited_excerpt_only() -> None:
    graph = _graph()
    graph.evidence_excerpts = {
        "e1": "Denoising timing is measured at sigma=15. "
        "We report a 0.44 dB improvement on SIDD.",
        "e_other": "An unrelated protocol uses sigma=50.",
    }
    from_excerpt = SynthesisClaimDraft(
        text="At sigma=15, the method improves SIDD by 0.44 dB in the reported experiment.",
        evidence_ids=["e1"],
        claim_ids=["c1"],
    )
    from_other_excerpt = SynthesisClaimDraft(
        text="At sigma=50, the method improves SIDD by 0.44 dB in the reported experiment.",
        evidence_ids=["e1"],
        claim_ids=["c1"],
    )
    fabricated = SynthesisClaimDraft(
        text="At sigma=99, the method improves SIDD by 0.44 dB in the reported experiment.",
        evidence_ids=["e1"],
        claim_ids=["c1"],
    )
    claims, rejected = validate_synthesis(
        [from_excerpt, from_other_excerpt, fabricated], graph, graph.claims
    )
    assert len(claims) == 1
    assert claims[0].text.startswith("At sigma=15")
    assert sum("unsupported number" in reason for reason in rejected) == 2


def test_validator_accepts_page_number_from_evidence_location() -> None:
    graph = _graph()
    graph.evidence[0].page_label = "p.11"
    graph.evidence_excerpts = {"e1": "We report a 0.44 dB improvement on SIDD."}
    draft = SynthesisClaimDraft(
        text="On p.11, the method improves SIDD by 0.44 dB in the reported experiment.",
        evidence_ids=["e1"],
        claim_ids=["c1"],
    )
    other_page = SynthesisClaimDraft(
        text="On p.99, the method improves SIDD by 0.44 dB in the reported experiment.",
        evidence_ids=["e1"],
        claim_ids=["c1"],
    )
    claims, rejected = validate_synthesis([draft, other_page], graph, graph.claims)
    assert len(claims) == 1
    assert claims[0].text.startswith("On p.11")
    assert any("unsupported number 99" in reason for reason in rejected)


def test_centered_evidence_excerpt_windows_and_fallbacks() -> None:
    sentence = "We report a 0.44 dB improvement on SIDD."
    chunk = ("prefix " * 200) + sentence + (" suffix" * 200)
    window = centered_evidence_excerpt(sentence, chunk)
    assert sentence in window
    assert window.startswith("...")
    assert window.endswith("...")
    assert len(window) <= 900
    # Spacing differs: fall back to stored offsets.
    offset_window = centered_evidence_excerpt(
        sentence, "x" * 1000, char_start=400, char_end=440
    )
    assert len(offset_window) <= 900
    assert offset_window.startswith("...")
    # No chunk text: no excerpt, never fabricate.
    assert centered_evidence_excerpt(sentence, "") == ""
    # Unlocatable: bounded prefix, still bounded.
    assert len(centered_evidence_excerpt("absent", "y" * 5000)) <= 900


def test_validator_allows_context_plus_evidence_but_rejects_evidence_only() -> None:
    graph = _graph()
    evidence_only = SynthesisClaimDraft(
        text="We report a 0.44 dB improvement on SIDD.",
        evidence_ids=["e1"],
        claim_ids=["c1"],
    )
    with_context = SynthesisClaimDraft(
        text="In the reported SIDD experiment, we report a 0.44 dB improvement on SIDD.",
        evidence_ids=["e1"],
        claim_ids=["c1"],
    )
    claims, rejected = validate_synthesis([evidence_only, with_context], graph, graph.claims)
    assert len(claims) == 1
    assert claims[0].text.startswith("In the reported SIDD experiment")
    assert any("verbatim" in reason for reason in rejected)


def test_strict_context_mode_rejects_paraphrase_but_accepts_context_plus_evidence() -> None:
    graph = _graph()
    paraphrase = SynthesisClaimDraft(
        text="The method improves SIDD by 0.44 dB in the reported experiment.",
        evidence_ids=["e1"],
        claim_ids=["c1"],
    )
    with_context = SynthesisClaimDraft(
        text="In the reported SIDD experiment, we report a 0.44 dB improvement on SIDD.",
        evidence_ids=["e1"],
        claim_ids=["c1"],
    )
    claims, rejected = validate_synthesis(
        [paraphrase, with_context],
        graph,
        graph.claims,
        require_context_plus_evidence=True,
    )
    assert len(claims) == 1
    assert claims[0].text.startswith("In the reported SIDD experiment")
    assert any("missing context+evidence" in reason for reason in rejected)


def test_synthesizer_strict_mode_passes_flag_to_validator() -> None:
    graph = _graph()
    attempt = ReportSynthesizer(_FakeProvider()).synthesize(
        graph, task=_task(), require_context_plus_evidence=True
    )
    assert attempt.error is None
    assert attempt.claims == []
    assert any("missing context+evidence" in reason for reason in attempt.rejected)


def test_context_plus_evidence_metric_is_descriptive() -> None:
    graph = _graph()
    evidence_text = "We report a 0.44 dB improvement on SIDD."
    claims = [
        ReportClaim(
            text=f"In the SIDD experiment, {evidence_text[0].lower() + evidence_text[1:]}",
            evidence_ids=("e1",),
            claim_ids=("c1",),
            mode="llm",
        ),
        ReportClaim(
            text=f"The cited evidence indicates that {evidence_text[0].lower() + evidence_text[1:]}",
            evidence_ids=("e1",),
            claim_ids=("c1",),
            mode="offline",
        ),
    ]
    checked = CitationCheck(passed=2, total=2, passed_evidence_ids={"e1"}, failures=[])
    text = render_synthesized_report(graph, claims, task=_task())
    metrics = synthesis_metrics(graph, _task(), claims, checked, text)
    assert metrics["report_verbatim_rate"].value == 0.0
    assert metrics["report_context_plus_evidence_rate"].value == 1.0
    assert metrics["report_context_plus_evidence_rate"].denominator == 1
    assert metrics["report_context_plus_evidence_rate"].status == MetricStatus.MEASURED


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
    assert metrics["report_context_plus_evidence_rate"].status == MetricStatus.NOT_MEASURED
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

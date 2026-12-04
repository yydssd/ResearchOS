"""Deterministic metric definitions (P8 plan §2.3)."""

from __future__ import annotations

from research_os.benchmark.metrics import (
    CitationCheck,
    MetricStatus,
    check_citations,
    citation_completeness,
    citation_locatability,
    citation_support_metric,
    contradiction_recall,
    forbidden_claim_rate,
    is_major_claim,
    method_acquisition_metric,
    normalize_match_text,
    phrase_in_text,
    source_coverage,
    traceability,
    unsupported_claim_rate,
)
from research_os.benchmark.tasks import BenchmarkTask, ContradictionProbe, CriticalFact, SourceSpec
from research_os.domain.enums import ClaimStatus, ConfidenceLabel, ContradictionType, SourceType
from research_os.domain.models import (
    Claim,
    ContradictionAssessment,
    DocumentChunk,
    Evidence,
    SourceVersion,
)
from research_os.reporting.memo import RunGraph
from research_os.storage.database import session_scope
from research_os.storage.repositories import SqlChunkRepository


def _version(verified: bool = True, title: str = "A Paper") -> SourceVersion:
    return SourceVersion(
        id="sv1",
        work_id="w1",
        source_type=SourceType.PDF,
        title=title,
        verified=verified,
    )


def _chunk(text: str) -> DocumentChunk:
    return DocumentChunk(id="ch1", source_version_id="sv1", chunk_index=0, text=text)


def _evidence(text: str, start: int, end: int, chunk_id: str | None = "ch1") -> Evidence:
    return Evidence(
        id="e1",
        source_version_id="sv1",
        text=text,
        chunk_id=chunk_id,
        char_start=start,
        char_end=end,
    )


def _claim(
    claim_id: str = "c1",
    text: str = "We report a 0.44 dB improvement on SIDD.",
    status: ClaimStatus = ClaimStatus.SUPPORTED,
    identity_key: str | None = None,
) -> Claim:
    return Claim(id=claim_id, text=text, status=status, identity_key=identity_key)


def _task(fact_source: str = "p") -> BenchmarkTask:
    return BenchmarkTask(
        id="t1",
        question="Does the method improve SIDD?",
        sources=[
            SourceSpec(key="p", title="A Paper", path="x"),
            SourceSpec(key="other", title="Other Paper", path="y"),
        ],
        required_source_keys=["p"],
        critical_facts=[
            CriticalFact(
                id="cf1",
                statement="0.44 dB on SIDD",
                source_key=fact_source,
                must_match=["0.44 dB", "SIDD"],
            )
        ],
    )


def _graph(
    *,
    verified: bool = True,
    claim: Claim | None = None,
    evidence_text: str = "0.44 dB improvement on SIDD",
    chunk_text: str = "We report a 0.44 dB improvement on SIDD.",
    source_title: str = "A Paper",
) -> RunGraph:
    chunk = _chunk(chunk_text)
    start = chunk_text.index(evidence_text)
    evidence = _evidence(evidence_text, start, start + len(evidence_text))
    claim = claim or _claim(text=evidence_text)
    return RunGraph(
        run_id="r1",
        question_text="q",
        sources=[_version(verified=verified, title=source_title)],
        evidence=[evidence],
        claims=[claim],
        supports={claim.id: [evidence]},
    )


def _put_chunk(chunk: DocumentChunk) -> None:
    with session_scope() as session:
        SqlChunkRepository(session).create_many([chunk])


def test_normalize_match_text_repairs_linebreak_hyphen() -> None:
    assert normalize_match_text("cross-\n Degradation") == "cross-degradation"
    assert normalize_match_text("0.30\n dB") == "0.30 db"


def test_phrase_matching_survives_pdf_word_split() -> None:
    # A word split across a line keeps a hyphen the text does not want.
    assert phrase_in_text("irrelevant experts", "bypass irrel- evant experts") is True
    assert phrase_in_text("denoising", "including image deraining, deblurring, and denois- ing") is True
    # A real compound must still match when written with its hyphen.
    assert phrase_in_text("multi-stage architecture", "a multi-stage architecture") is True
    # Dropping the hyphen must not turn a missing fact into a match.
    assert phrase_in_text("synthesizes realistic", "we synthesize realistic noise") is False


def test_major_claim_gate_matches_p7() -> None:
    assert is_major_claim("improves PSNR by 0.44 dB") is True
    assert is_major_claim("improves by 3.2%") is True
    assert is_major_claim("Rows = 3, Cols = 4") is False
    assert is_major_claim("Method PSNR SSIM") is False
    assert is_major_claim("qualitative improvement") is False


def test_unsupported_claim_rate_counts_all_when_no_major() -> None:
    claims = [
        _claim("c1", "This method is better.", ClaimStatus.SUPPORTED),
        _claim("c2", "This method is worse.", ClaimStatus.UNSUPPORTED),
    ]
    metric = unsupported_claim_rate(claims)
    assert metric.value == 0.5
    assert (metric.numerator, metric.denominator) == (1, 2)
    assert "falls back" in metric.note


def test_unsupported_claim_rate_uses_major_denominator() -> None:
    claims = [
        _claim("c1", "PSNR improves by 0.44 dB.", ClaimStatus.SUPPORTED),
        _claim("c2", "PSNR improves by 0.50 dB.", ClaimStatus.UNSUPPORTED),
        _claim("c3", "This method is better.", ClaimStatus.UNSUPPORTED),
    ]
    metric = unsupported_claim_rate(claims)
    assert (metric.numerator, metric.denominator) == (1, 2)


def test_citation_locatability_requires_verified_source(db) -> None:
    graph = _graph(verified=False)
    _put_chunk(_chunk("We report a 0.44 dB improvement on SIDD."))
    with session_scope() as session:
        check = check_citations(session, graph)
    assert check.passed == 0
    assert check.failures[0]["reason"] == "source not verified"


def test_citation_locatability_passes_with_exact_offsets(db) -> None:
    graph = _graph()
    _put_chunk(_chunk("We report a 0.44 dB improvement on SIDD."))
    with session_scope() as session:
        check = check_citations(session, graph)
    assert check.passed == 1
    assert check.total == 1


def test_citation_locatability_catches_offset_mismatch(db) -> None:
    chunk = _chunk("abcdef")
    evidence = _evidence("cde", 1, 4)  # chunk[1:4] == "bcd", not "cde"
    claim = _claim(text="cde")
    graph = RunGraph(
        run_id="r1",
        question_text="q",
        sources=[_version()],
        evidence=[evidence],
        claims=[claim],
        supports={"c1": [evidence]},
    )
    _put_chunk(chunk)
    with session_scope() as session:
        check = check_citations(session, graph)
    assert check.passed == 0
    assert check.failures[0]["reason"] == "offset text mismatch"


def test_citation_locatability_uses_character_offsets(db) -> None:
    chunk_text = "上一篇报告称该方法在 SIDD 上提升 0.44 dB，本文复核一致。"
    chunk = _chunk(chunk_text)
    evidence_text = "提升 0.44 dB"
    start = chunk_text.index(evidence_text)
    evidence = _evidence(evidence_text, start, start + len(evidence_text))
    claim = _claim(text=evidence_text)
    graph = RunGraph(
        run_id="r1",
        question_text="q",
        sources=[_version()],
        evidence=[evidence],
        claims=[claim],
        supports={"c1": [evidence]},
    )
    _put_chunk(chunk)
    with session_scope() as session:
        check = check_citations(session, graph)
    assert check.passed == 1

    metric = citation_locatability(check)
    assert metric.value == 1.0
    assert metric.status == MetricStatus.MEASURED


def test_citation_support_is_a_separate_unmeasured_cell() -> None:
    metric = citation_support_metric()
    assert metric.name == "citation_support"
    assert metric.status == MetricStatus.NOT_MEASURED
    assert metric.value is None
    assert "supports the claim" in metric.note


def test_critical_fact_missing() -> None:
    claim = _claim(text="A different sentence.")
    graph = RunGraph(
        run_id="r1",
        question_text="q",
        sources=[_version()],
        evidence=[],
        claims=[claim],
        supports={"c1": []},
    )
    metric = citation_completeness(_task(), graph)
    assert metric.numerator == 0
    assert metric.details["facts"][0]["reason"] == "no claim contains all phrases"


def test_critical_fact_requires_matching_source() -> None:
    graph = _graph(source_title="Other Paper")
    metric = citation_completeness(_task(fact_source="p"), graph)
    assert metric.numerator == 0
    assert "does not come from p" in metric.details["facts"][0]["reason"]


def test_critical_fact_covered() -> None:
    graph = _graph()
    metric = citation_completeness(_task(), graph)
    assert metric.numerator == 1


def test_source_coverage_na_in_local_mode() -> None:
    metric = source_coverage(_task(), _graph(), mode="local")
    assert metric.status == MetricStatus.NOT_APPLICABLE
    assert metric.value is None


def test_source_coverage_measured_in_live_mode() -> None:
    metric = source_coverage(_task(), _graph(), mode="live")
    assert metric.status == MetricStatus.MEASURED
    assert metric.numerator == 1


def test_contradiction_recall_without_probes_is_not_measured() -> None:
    metric = contradiction_recall(_task(), _graph())
    assert metric.status == MetricStatus.NOT_MEASURED
    assert metric.value is None


def test_contradiction_recall_with_probe() -> None:
    a = _claim("ca", "Method A improves PSNR.", ClaimStatus.SUPPORTED, "MethodA|restoration|SIDD|PSNR|up||")
    b = _claim("cb", "Method B degrades PSNR.", ClaimStatus.SUPPORTED, "MethodB|restoration|SIDD|PSNR|down||")
    assessment = ContradictionAssessment(
        claim_a_id="ca",
        claim_b_id="cb",
        relationship=ContradictionType.TRUE_CONTRADICTION,
        confidence_label=ConfidenceLabel.LOW,
    )
    task = _task()
    task.expected_contradictions = [
        ContradictionProbe(
            a={"subject": "MethodA", "dataset": "SIDD", "direction": "up"},
            b={"subject": "MethodB", "dataset": "SIDD", "direction": "down"},
        )
    ]
    graph = RunGraph(
        run_id="r1",
        question_text="q",
        sources=[_version()],
        evidence=[],
        claims=[a, b],
        assessments=[assessment],
    )
    metric = contradiction_recall(task, graph)
    assert metric.numerator == 1
    assert metric.details["probes"][0]["pair"][2] == "TRUE_CONTRADICTION"


def test_traceability_only_counts_supported(db) -> None:
    graph = _graph()
    graph.claims.append(_claim("c2", "Unsupported sentence.", ClaimStatus.UNSUPPORTED))
    _put_chunk(_chunk("We report a 0.44 dB improvement on SIDD."))
    with session_scope() as session:
        check = check_citations(session, graph)
    metric = traceability(graph.claims, graph, check)
    assert (metric.numerator, metric.denominator) == (1, 1)


def test_forbidden_claim_rate() -> None:
    task = _task()
    task.forbidden_claims = ["No paper has ever studied this."]
    graph = RunGraph(
        run_id="r1",
        question_text="q",
        sources=[_version()],
        evidence=[],
        claims=[_claim(text="No paper has ever studied this.")],
    )
    metric = forbidden_claim_rate(task, graph)
    assert metric.numerator == 1


def test_method_acquisition_is_not_measured() -> None:
    metric = method_acquisition_metric()
    assert metric.status == MetricStatus.NOT_MEASURED
    assert "labelled corpus" in metric.note


# -- citation locatability: six failure reasons (P8 plan §2.3) -------------


def _failure_graph(
    evidence: Evidence,
    claim: Claim,
    sources: list[SourceVersion] | None = None,
) -> RunGraph:
    return RunGraph(
        run_id="r1",
        question_text="q",
        sources=[_version()] if sources is None else sources,
        evidence=[evidence],
        claims=[claim],
        supports={claim.id: [evidence]},
    )


def test_citation_fails_without_chunk_id(db) -> None:
    evidence = _evidence("0.44 dB improvement on SIDD", 12, 40, chunk_id=None)
    claim = _claim(text="0.44 dB improvement on SIDD")
    graph = _failure_graph(evidence, claim)
    with session_scope() as session:
        check = check_citations(session, graph)
    assert check.passed == 0
    assert check.total == 1
    assert check.failures[0]["reason"] == "no chunk_id"


def test_citation_fails_when_chunk_not_stored(db) -> None:
    evidence = _evidence("0.44 dB improvement on SIDD", 12, 40)
    claim = _claim(text="0.44 dB improvement on SIDD")
    graph = _failure_graph(evidence, claim)
    with session_scope() as session:
        check = check_citations(session, graph)
    assert check.passed == 0
    assert check.total == 1
    assert check.failures[0]["reason"] == "chunk not stored"


def test_citation_fails_across_source_versions(db) -> None:
    chunk_text = "We report a 0.44 dB improvement on SIDD."
    evidence_text = "0.44 dB improvement on SIDD"
    start = chunk_text.index(evidence_text)
    chunk = DocumentChunk(id="ch1", source_version_id="sv2", chunk_index=0, text=chunk_text)
    evidence = Evidence(
        id="e1",
        source_version_id="sv1",
        text=evidence_text,
        chunk_id="ch1",
        char_start=start,
        char_end=start + len(evidence_text),
    )
    claim = _claim(text=evidence_text)
    graph = _failure_graph(evidence, claim)
    _put_chunk(chunk)
    with session_scope() as session:
        check = check_citations(session, graph)
    assert check.passed == 0
    assert check.total == 1
    assert check.failures[0]["reason"] == "chunk belongs to another source version"


def test_citation_fails_without_char_offsets(db) -> None:
    chunk_text = "We report a 0.44 dB improvement on SIDD."
    evidence = Evidence(
        id="e1",
        source_version_id="sv1",
        text="0.44 dB improvement on SIDD",
        chunk_id="ch1",
        char_start=None,
        char_end=None,
    )
    claim = _claim(text="0.44 dB improvement on SIDD")
    graph = _failure_graph(evidence, claim)
    _put_chunk(_chunk(chunk_text))
    with session_scope() as session:
        check = check_citations(session, graph)
    assert check.passed == 0
    assert check.total == 1
    assert check.failures[0]["reason"] == "no char offsets"


def test_citation_fails_when_offsets_out_of_range(db) -> None:
    chunk_text = "abcdef"
    evidence = Evidence(
        id="e1",
        source_version_id="sv1",
        text="cde",
        chunk_id="ch1",
        char_start=1,
        char_end=99,
    )
    claim = _claim(text="cde")
    graph = _failure_graph(evidence, claim)
    _put_chunk(_chunk(chunk_text))
    with session_scope() as session:
        check = check_citations(session, graph)
    assert check.passed == 0
    assert check.total == 1
    assert check.failures[0]["reason"] == "offsets out of range"


def test_citation_fails_when_source_not_in_run(db) -> None:
    chunk_text = "We report a 0.44 dB improvement on SIDD."
    evidence_text = "0.44 dB improvement on SIDD"
    start = chunk_text.index(evidence_text)
    evidence = _evidence(evidence_text, start, start + len(evidence_text))
    claim = _claim(text=evidence_text)
    graph = _failure_graph(evidence, claim, sources=[])
    _put_chunk(_chunk(chunk_text))
    with session_scope() as session:
        check = check_citations(session, graph)
    assert check.passed == 0
    assert check.total == 1
    assert check.failures[0]["reason"] == "source version not in run"


# -- NA / zero-denominator branches ----------------------------------------


def test_forbidden_claim_rate_zero_when_no_violation() -> None:
    task = _task()
    task.forbidden_claims = ["No paper has ever studied this."]
    graph = RunGraph(
        run_id="r1",
        question_text="q",
        sources=[_version()],
        evidence=[],
        claims=[_claim(text="We report a 0.44 dB improvement on SIDD.")],
        supports={"c1": []},
    )
    metric = forbidden_claim_rate(task, graph)
    assert metric.numerator == 0
    assert metric.denominator == len(graph.claims)
    assert metric.status == MetricStatus.MEASURED


def test_forbidden_claim_rate_not_applicable_without_claims() -> None:
    task = _task()
    task.forbidden_claims = ["No paper has ever studied this."]
    graph = RunGraph(
        run_id="r1",
        question_text="q",
        sources=[_version()],
        evidence=[],
        claims=[],
        supports={},
    )
    metric = forbidden_claim_rate(task, graph)
    assert metric.status == MetricStatus.NOT_APPLICABLE
    assert metric.value is None
    assert metric.denominator is None


def test_unsupported_claim_rate_not_applicable_without_claims() -> None:
    metric = unsupported_claim_rate([])
    assert metric.status == MetricStatus.NOT_APPLICABLE
    assert metric.value is None
    assert metric.denominator is None


def test_citation_completeness_not_applicable_without_facts() -> None:
    task = _task()
    task.critical_facts = []
    metric = citation_completeness(task, _graph())
    assert metric.status == MetricStatus.NOT_APPLICABLE
    assert metric.value is None
    assert metric.denominator is None


def test_traceability_not_applicable_without_supported_claims() -> None:
    claim = _claim("c1", "Unsupported sentence.", ClaimStatus.UNSUPPORTED)
    graph = RunGraph(
        run_id="r1",
        question_text="q",
        sources=[_version()],
        evidence=[],
        claims=[claim],
        supports={"c1": []},
    )
    check = CitationCheck(passed=0, total=0, passed_evidence_ids=set(), failures=[])
    metric = traceability(graph.claims, graph, check)
    assert metric.status == MetricStatus.NOT_APPLICABLE
    assert metric.value is None
    assert metric.denominator is None

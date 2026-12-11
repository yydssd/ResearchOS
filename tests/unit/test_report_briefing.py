"""Phase 6 briefing tests: bounded findings with audit fields attached."""

from __future__ import annotations

from research_os.benchmark.tasks import BenchmarkTask, CriticalFact, SourceSpec
from research_os.domain.enums import ClaimStatus, ConfidenceLabel, SourceType
from research_os.domain.models import Claim, Evidence, MethodProfile, SourceVersion
from research_os.reporting.briefing import build_briefing, render_briefing
from research_os.reporting.memo import RunGraph


def _source() -> SourceVersion:
    return SourceVersion(
        id="sv1",
        work_id="w1",
        source_type=SourceType.PDF,
        title="MethodOne: A Paper",
        verified=True,
        local_path="paper.pdf",
    )


def _evidence(evidence_id: str, text: str, section: str = "Results") -> Evidence:
    return Evidence(
        id=evidence_id,
        source_version_id="sv1",
        text=text,
        section=section,
        char_start=0,
        char_end=len(text),
    )


def _claim(
    claim_id: str,
    text: str,
    status: ClaimStatus = ClaimStatus.SUPPORTED,
    confidence: ConfidenceLabel = ConfidenceLabel.MEDIUM,
) -> Claim:
    return Claim(
        id=claim_id,
        text=text,
        status=status,
        confidence_label=confidence,
        scope="SIDD",
    )


def _graph(claims: list[Claim], supports: dict[str, list[Evidence]]) -> RunGraph:
    evidence = [item for items in supports.values() for item in items]
    return RunGraph(
        run_id="r1",
        question_text="Does MethodOne reduce parameters while keeping PSNR?",
        sources=[_source()],
        evidence=evidence,
        claims=claims,
        supports=supports,
        counterevidence={"c2": [_evidence("e4", "The gain is only observed on one dataset.")]},
        methods=[MethodProfile(source_version_id="sv1", name="MethodOne", missing_layers=["L3"])],
    )


def _task() -> BenchmarkTask:
    return BenchmarkTask(
        id="t1",
        question="Does MethodOne reduce parameters while keeping PSNR?",
        sources=[SourceSpec(key="p", title="MethodOne: A Paper", path="paper.pdf")],
        critical_facts=[
            CriticalFact(
                id="cf1",
                statement="MethodOne reduces parameters by 40%.",
                source_key="p",
                must_match=["40%", "parameters"],
            )
        ],
        expected_scope_issues=["different parameter budgets"],
    )


def _claims() -> list[Claim]:
    return [
        _claim("c1", "MethodOne reduces parameters by 40% on SIDD."),
        _claim("c2", "MethodOne improves PSNR by 0.44 dB on SIDD.", confidence=ConfidenceLabel.HIGH),
        _claim("c3", "The method uses a two-stage encoder."),
        _claim(
            "c4",
            "An earlier method uses more parameters.",
            confidence=ConfidenceLabel.LOW,
        ),
    ]


def _supports() -> dict[str, list[Evidence]]:
    return {
        "c1": [_evidence("e1", "MethodOne reduces parameters by 40% on SIDD.")],
        "c2": [_evidence("e2", "MethodOne improves PSNR by 0.44 dB on SIDD.")],
        "c3": [_evidence("e3", "The method uses a two-stage encoder.")],
        "c4": [_evidence("e5", "An earlier method uses more parameters.")],
    }


def test_briefing_has_two_findings_and_the_phase6_fields() -> None:
    briefing = build_briefing(_graph(_claims(), _supports()), task=_task())

    assert [finding.id for finding in briefing.findings] == ["F1", "F2"]
    assert briefing.findings[0].title == "MethodOne — reported results and numbers"
    assert briefing.findings[1].title == "MethodOne — method and scope"
    assert {claim.id for finding in briefing.findings for claim in finding.claims} == {
        "c1",
        "c2",
        "c3",
        "c4",
    }
    assert briefing.findings[0].confidence == "MEDIUM"
    assert briefing.findings[1].confidence == "LOW"
    assert any("L3 method description" in line for line in briefing.findings[0].limitations)

    memo = render_briefing(briefing)

    for heading in (
        "# Research Question",
        "# Executive Conclusion",
        "# Scope and Search Strategy",
        "# Key Findings",
        "# Contradictions and Open Questions",
        "# Uncertainty",
        "# Candidate Research Gaps",
        "# Sources",
    ):
        assert heading in memo
    assert "**Claim**" in memo
    assert "**Evidence**" in memo
    assert "**Counterevidence**" in memo
    assert "**Confidence**" in memo
    assert "**Limitations**" in memo
    assert "The gain is only observed on one dataset." in memo
    assert "different parameter budgets" in memo
    assert "40%" in memo

    # The conclusion names the selected claims, so the downstream chain is
    # conclusion -> claim -> evidence -> source location rather than a count-only
    # paragraph followed by an unlinked ledger.
    conclusion = memo.split("# Scope and Search Strategy", 1)[0]
    for claim_id in ("c1", "c2", "c3", "c4"):
        assert f"`{claim_id}`" in conclusion


def test_briefing_selection_is_deterministic_and_deduplicates_claims() -> None:
    graph = _graph(_claims(), _supports())
    first = build_briefing(graph, task=_task())
    second = build_briefing(graph, task=_task())

    ids = [claim.id for finding in first.findings for claim in finding.claims]
    assert ids == [claim.id for finding in second.findings for claim in finding.claims]
    assert len(ids) == len(set(ids))


def test_briefing_serializes_without_losing_the_trace_chain() -> None:
    briefing = build_briefing(_graph(_claims(), _supports()), task=_task())
    payload = briefing.to_dict()

    assert payload["run_id"] == "r1"
    assert payload["counts"]["findings"] == 2
    assert payload["findings"][0]["claims"][0]["claim_id"] == "c1"
    assert payload["findings"][0]["evidence"][0]["evidence_id"] == "e1"
    assert payload["findings"][0]["counterevidence"][0]["evidence_id"] == "e4"


def test_empty_briefing_is_not_a_zero_quality_claim() -> None:
    table = _claim(
        "c9",
        "Method Source PSNR SSIM 25.11 0.933 0.112 UniUIR",
        confidence=ConfidenceLabel.LOW,
    )
    graph = _graph([table], {})
    briefing = build_briefing(graph, task=_task())
    memo = render_briefing(briefing)

    assert briefing.findings == ()
    assert "No eligible report finding was selected" in memo
    assert "does not promote table fragments" in memo


def test_briefing_counts_read_sources_separately_from_candidates() -> None:
    graph = _graph(_claims(), _supports())
    graph.sources.append(
        SourceVersion(
            id="sv2",
            work_id="w2",
            source_type=SourceType.WEB,
            title="An unread candidate",
            verified=True,
            local_path=None,
        )
    )
    graph.discovery_stats = {
        "providers": ["arxiv"],
        "queries": ["q"],
        "candidates": 2,
        "works": 2,
        "verified": 2,
        "unverified": 0,
    }
    graph.fetch_stats = {"fetched": 1, "failed": 0}

    memo = render_briefing(build_briefing(graph, task=_task()))

    assert "1 source(s) read in full from 2 candidate work(s) (2 metadata-verified)" in memo
    assert "from 2 verified source(s)" not in memo


def test_broken_extractions_do_not_leak_into_any_displayed_evidence():
    clean = _claim("c1", "MethodOne improves PSNR by 0.44 dB on SIDD.")
    good = _evidence("ok", clean.text)
    cost = _evidence(
        "junk_table",
        "Method Adaptation Time Inference Time GPU Memory PSNR "
        "MethodOne 0.59s 3232M 15.64 Adapted 32.25s 0.59s 23504M 20.21.",
    )
    broken = _evidence(
        "junk_folio",
        "MethodOne improves PSNR by 4.47 dB on Rain100H and 2.79 dB on RealBlur- 15480.",
    )
    graph = _graph([clean], {"c1": [good, cost, broken]})
    graph.counterevidence["c1"] = [broken]
    rendered = render_briefing(build_briefing(graph), graph=graph)
    assert good.text in rendered
    assert "junk_table" not in rendered
    assert "junk_folio" not in rendered
    assert cost.text not in rendered
    assert broken.text not in rendered

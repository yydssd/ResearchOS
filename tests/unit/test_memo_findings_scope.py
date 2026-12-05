"""The memo expands the report selection, not the whole ledger.

With method claims admitted the ledger reached 100+ claims and one paper's memo
passed half a megabyte. The full claim set stays queryable; the memo should stay
readable.
"""

from __future__ import annotations

from research_os.domain.enums import ClaimStatus, ConfidenceLabel
from research_os.domain.models import Claim, Evidence
from research_os.reporting.memo import RunGraph, render_memo


def _graph(n: int = 20) -> tuple[RunGraph, list[Claim]]:
    claims = [
        Claim(
            text=f"Our method improves PSNR by {i}.0 dB on benchmark B{i}.",
            status=ClaimStatus.SUPPORTED,
            confidence_label=ConfidenceLabel.MEDIUM,
        )
        for i in range(n)
    ]
    supports = {
        claim.id: [
            Evidence(source_version_id="sv_1", text=claim.text, chunk_id="c1", page_label="p1")
        ]
        for claim in claims
    }
    return (
        RunGraph(
            run_id="run_scope",
            question_text="Does it help?",
            sources=[],
            evidence=[ev for items in supports.values() for ev in items],
            claims=claims,
            supports=supports,
        ),
        claims,
    )


def test_memo_expands_at_most_twelve_findings():
    graph, claims = _graph()

    memo = render_memo(graph)

    assert memo.count("## Finding ") == 12
    # At least one claim is in the ledger but not expanded; none is invented.
    assert any(claim.text not in memo for claim in claims)
    assert len({claim.id for claim in claims}) == 20


def test_memo_says_where_the_rest_lives():
    graph, _ = _graph()

    memo = render_memo(graph)

    assert "20 claim(s) in total" in memo
    assert "research-os claims run_scope" in memo
    assert "research-os inspect-claim run_scope" in memo

def test_memo_expands_the_task_facts_the_report_is_scored_on():
    """The scorecard reads `render_research_report(task=...)`; the memo is what a
    reader opens. Both must select the same claims, or coverage is measured on an
    artifact nobody sees (aioir_002 cf3)."""
    from types import SimpleNamespace

    claims = [
        Claim(
            text=f"Our method improves PSNR by {i}.0 dB on benchmark B{i}.",
            status=ClaimStatus.SUPPORTED,
            confidence_label=ConfidenceLabel.MEDIUM,
        )
        for i in range(12)
    ]
    fact_claim = Claim(
        text="We present a new all-in-one network for weather removal.",
        status=ClaimStatus.SUPPORTED,
        confidence_label=ConfidenceLabel.MEDIUM,
    )
    supports = {
        claim.id: [
            Evidence(
                source_version_id="sv_1",
                text=claim.text,
                chunk_id="c1",
                page_label="p1",
                section="IV Results",
            )
        ]
        for claim in claims
    }
    supports[fact_claim.id] = [
        Evidence(
            source_version_id="sv_1",
            text=fact_claim.text,
            chunk_id="c2",
            page_label="p2",
            section="I Introduction",
        )
    ]
    graph = RunGraph(
        run_id="run_fact",
        question_text="Does it help?",
        sources=[],
        evidence=[ev for items in supports.values() for ev in items],
        claims=claims + [fact_claim],
        supports=supports,
    )
    task = SimpleNamespace(
        critical_facts=[
            SimpleNamespace(
                id="cf1",
                statement="an all-in-one network",
                source_key="k",
                must_match=["all-in-one network"],
                loose_match=[],
            )
        ]
    )

    assert "all-in-one network" not in render_memo(graph)
    scoped = render_memo(graph, task=task)
    assert "all-in-one network" in scoped
    assert scoped.count("## Finding ") == 12

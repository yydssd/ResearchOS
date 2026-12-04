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

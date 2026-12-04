"""Claim candidacy for inflected result verbs.

The marker list used whole words (`demonstrate`, `improve`), so `demonstrating`
and `improving` failed to match and a result sentence never became a claim.
"""

from __future__ import annotations

from research_os.domain.models import Evidence
from research_os.research.claim_builder import HeuristicClaimBuilder


def _claims(text: str):
    evidence = [
        Evidence(source_version_id="sv_1", text=text, chunk_id="c1", page_label="md")
    ]
    claims, _ = HeuristicClaimBuilder().build(evidence)
    return claims


def test_progressive_tense_still_reaches_the_ledger():
    claims = _claims(
        "Extensive experiments demonstrating the ability to bypass redundant experts "
        "while maintaining superior performance."
    )

    assert len(claims) == 1


def test_present_tense_still_works():
    claims = _claims("Our method improves PSNR by 0.42 dB on Rain100H.")

    assert len(claims) == 1

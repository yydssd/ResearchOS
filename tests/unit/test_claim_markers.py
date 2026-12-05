"""Claim candidacy for inflected result verbs.

The marker list used whole words (`demonstrate`, `improve`), so `demonstrating`
and `improving` failed to match and a result sentence never became a claim.
"""

from __future__ import annotations

from research_os.domain.models import DocumentChunk, Evidence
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


def test_claim_is_flagged_when_the_same_chunk_retracts_its_citation():
    text = (
        "MIRNet obtains 0.69 dB improvement over DeepUPE5 [100] on the "
        "Adobe-FiveK dataset."
    )
    chunk = DocumentChunk(
        id="c1",
        source_version_id="sv_1",
        chunk_index=0,
        text=(
            f"{text} Note that the quantitative results reported in [100] "
            "are incorrect. The correct scores are released by the authors."
        ),
    )
    evidence = Evidence(source_version_id="sv_1", text=text, chunk_id="c1")
    claims, _ = HeuristicClaimBuilder().build([evidence], chunks=[chunk])

    assert len(claims) == 1
    assert "cited_value_disputed_by_source" in claims[0].conditions


def test_correction_for_a_different_citation_does_not_flag_the_claim():
    text = "MIRNet obtains 0.69 dB improvement over DeepUPE5 [100] on the Adobe-FiveK dataset."
    chunk = DocumentChunk(
        id="c1",
        source_version_id="sv_1",
        chunk_index=0,
        text=f"{text} Note that the results reported in [99] are incorrect.",
    )
    evidence = Evidence(source_version_id="sv_1", text=text, chunk_id="c1")
    claims, _ = HeuristicClaimBuilder().build([evidence], chunks=[chunk])

    assert "cited_value_disputed_by_source" not in claims[0].conditions

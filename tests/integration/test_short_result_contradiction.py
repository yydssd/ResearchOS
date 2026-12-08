"""Prose-to-contradiction regressions without hand-written identity keys."""

import pytest

from research_os.documents.chunks import chunk_pages
from research_os.documents.loader import PageText
from research_os.domain.enums import ContradictionType
from research_os.research.claim_builder import HeuristicClaimBuilder
from research_os.research.contradiction import HeuristicContradictionAssessor
from research_os.research.evidence_extractor import HeuristicEvidenceExtractor
from research_os.research.quantitative import HeuristicQuantitativeExtractor


def _extract(text, source):
    chunks = chunk_pages([PageText(0, "p.1", text, "Image Restoration Results")], source)
    evidence = HeuristicEvidenceExtractor().extract(chunks)
    for item in evidence:
        chunk = next(chunk for chunk in chunks if chunk.id == item.chunk_id)
        assert chunk.text[item.char_start:item.char_end] == item.text
    quant = HeuristicQuantitativeExtractor().extract(evidence)
    claims, _ = HeuristicClaimBuilder().build(evidence, quantitative=quant, chunks=chunks)
    return evidence, claims


def _compare(a, b):
    _, left = _extract(a, "sv_a")
    _, right = _extract(b, "sv_b")
    assert len(left) == len(right) == 1
    judged, stats = HeuristicContradictionAssessor().assess(left + right)
    return left[0], right[0], [row.relationship for row in judged], stats


def test_prefix_backbone_stays_a_condition_and_short_result_reaches_judgment():
    left, right, verdicts, stats = _compare(
        "With a CNN backbone, ClearNet raises PSNR on SIDD.",
        "With a CNN backbone, ClearNet lowers PSNR on SIDD.",
    )
    assert left.identity_key.startswith("clearnet|image restoration|sidd|psnr|UP|backbone=cnn")
    assert right.identity_key.startswith("clearnet|image restoration|sidd|psnr|DOWN|backbone=cnn")
    assert stats.total_before_cap == 1
    assert verdicts == [ContradictionType.TRUE_CONTRADICTION]


def test_capitalized_method_after_setup_is_not_replaced_by_architecture():
    _, claims = _extract("With a CNN backbone, Restormer improves PSNR on SIDD by 0.4 dB.", "sv_a")
    assert [c.identity_key.split("|")[0] for c in claims] == ["restormer"]


@pytest.mark.parametrize("negative", [
    "With a CNN backbone, ClearNet lowers PSNR on DND.",
    "With a transformer backbone, ClearNet lowers PSNR on SIDD.",
])
def test_distinct_dataset_or_backbone_is_not_confirmed_as_conflict(negative):
    _, _, verdicts, _ = _compare("With a CNN backbone, ClearNet raises PSNR on SIDD.", negative)
    assert verdicts == [ContradictionType.SCOPE_DIFFERENCE]


def test_missing_experimental_conditions_remain_insufficient():
    _, _, verdicts, _ = _compare("ClearNet raises PSNR on SIDD.", "ClearNet lowers PSNR on SIDD.")
    assert verdicts == [ContradictionType.INSUFFICIENT_EVIDENCE]


def test_no_gain_with_stated_backbone_kept_without_inventing_metric():
    evidence, claims = _extract("ClearNet shows no gain on SIDD with a CNN backbone.", "sv_a")
    assert len(evidence) == len(claims) == 1
    assert claims[0].identity_key.split("|")[3:6] == ["", "LEVEL", "backbone=cnn"]


@pytest.mark.parametrize("fragment", [
    "ClearNet PSNR SIDD results.",
    "ClearNet raises PSNR.",
    "CNN raises PSNR on SIDD.",
    "ClearNet | improves PSNR | SIDD.",
    "ClearNet raises PSNR on SIDD",
])
def test_unscoped_fragments_still_do_not_become_short_evidence(fragment):
    evidence, claims = _extract(fragment, "sv_a")
    assert not evidence and not claims

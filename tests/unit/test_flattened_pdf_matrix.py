from research_os.domain.enums import EvidenceType
from research_os.domain.models import Evidence
from research_os.research.claim_builder import HeuristicClaimBuilder, looks_like_table_dump
from research_os.research.quantitative import HeuristicQuantitativeExtractor


def test_two_table_orientations_are_not_statements_or_prose_facts():
    for text in (
        "Method PSNR SSIM Alpha [3] 28.61 0.866 Beta [5] 24.66 0.850 Ours 30.80 0.893 More text after the grid.",
        "Method Alpha [3] Beta [5] Model-C (Ours) PSNR 21.96 23.04 23.73 SSIM 0.866 0.893 0.925 More text.",
    ):
        ev = Evidence(source_version_id="sv_test", evidence_type=EvidenceType.TEXT, text=text)
        assert looks_like_table_dump(text)
        assert HeuristicQuantitativeExtractor().extract([ev]) == []
        assert HeuristicClaimBuilder().build([ev]) == ([], [])


def test_claim_with_named_results_does_not_look_like_matrix():
    text = "Method Alpha reaches PSNR 31.60 dB and SSIM 0.930 on SIDD, and Beta reports 30.50 dB and 0.880."
    assert not looks_like_table_dump(text)
    assert HeuristicQuantitativeExtractor().extract_from_text(text, "e1")



def test_flattened_cost_table_with_only_one_quality_metric_is_quarantined():
    text = (
        "Method Adaptation Time Inference Time GPU Memory PSNR "
        "Baseline - 0.59s 3232M 15.64 Adapted 32.25s 0.59s 23504M 20.21 4.3."
    )
    ev = Evidence(source_version_id="sv_test", evidence_type=EvidenceType.TEXT, text=text)
    assert looks_like_table_dump(text)
    assert HeuristicQuantitativeExtractor().extract([ev]) == []
    assert HeuristicClaimBuilder().build([ev]) == ([], [])


def test_cost_metrics_in_normal_prose_remain_eligible():
    text = (
        "Our method reports inference time of 0.59s, GPU memory of 3232M, "
        "and PSNR of 15.64 dB on the same benchmark in 4 runs."
    )
    assert not looks_like_table_dump(text)

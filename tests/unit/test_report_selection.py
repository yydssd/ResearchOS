"""Report selection: an equation or a journal header is not a finding, and a
result sentence from the experiments section outranks a related-work sentence
even when the latter's claim kind sorts higher.
"""

from research_os.domain.enums import ClaimStatus, EvidenceType
from research_os.domain.models import Claim, Evidence
from research_os.reporting.artifacts import ClaimKind, classify_claim, is_report_eligible
from research_os.reporting.memo import RunGraph

FORMULA = (
    "For the reverse step from Zt to Zt−1, we use the posterior distribution as: "
    "p(Zt−1 | Zt, Ẑ) = N(Zt−1; µt(Zt, Ẑ), 1 −¯αt−1 1 −¯αt βtI), (14) "
    "µt(Zt, Ẑ) = 1 √αt (Zt −1 −αt √1 −¯αt ϵ), (15) where ϵ represents the noise."
)


def _claim(text: str, section: str | None) -> tuple[Claim, Evidence]:
    claim = Claim(text=text, status=ClaimStatus.SUPPORTED)
    evidence = Evidence(source_version_id="sv_1", text=text, section=section, evidence_type=EvidenceType.TEXT)
    return claim, evidence


def _graph(pairs: list[tuple[Claim, Evidence]], question: str = "Does it help?") -> RunGraph:
    claims = [claim for claim, _ in pairs]
    evidence = [ev for _, ev in pairs]
    return RunGraph(
        run_id="run_sel",
        question_text=question,
        sources=[],
        evidence=evidence,
        claims=claims,
        supports={claim.id: [ev] for claim, ev in pairs},
    )


def test_displayed_equation_is_not_a_quantitative_claim():
    assert classify_claim(FORMULA) == ClaimKind.EQUATION
    claim, _ = _claim(FORMULA, "III-A Method")
    assert not is_report_eligible(claim)


def test_journal_front_matter_is_not_a_claim():
    header = "14, NO. 8, AUGUST 2021 1 UniUIR: Considering Underwater Image Restoration Xu Zhang, H"
    assert classify_claim(header) == ClaimKind.FRONT_MATTER
    claim, _ = _claim(header, None)
    assert not is_report_eligible(claim)


def test_pdf_running_title_with_page_number_is_not_a_claim():
    title = "Learning Enriched Features for Real Image Restoration and Enhancement"
    for fragment in (f"{title} 17 47.", f"{title} 15 References 1.", f"{title} 19 98."):
        assert classify_claim(fragment) == ClaimKind.FRONT_MATTER

    table_caption = f"{title} 9 Table 1: Denoising comparisons on the SIDD dataset [1]."
    assert classify_claim(table_caption) == ClaimKind.FRONT_MATTER

    # A real contribution sentence after the same header must survive.
    contribution = (
        f"{title} 3 Our main contributions include a novel feature extraction "
        "model that preserves high-resolution spatial details."
    )
    assert classify_claim(contribution) != ClaimKind.FRONT_MATTER


def test_results_section_outranks_a_related_work_finding():
    from research_os.reporting.artifacts import select_report_claims

    method, method_ev = _claim(
        "We propose a wavelet module that reduces the computational burden.", "IV-E Ablation Studies"
    )
    background, background_ev = _claim(
        "Recent methods have shown strong performance in image restoration.", "I Introduction"
    )

    selected = select_report_claims(_graph([(background, background_ev), (method, method_ev)]))

    assert selected[0].id == method.id


def test_question_relevance_outranks_a_training_schedule_sentence():
    from research_os.reporting.artifacts import select_report_claims

    runtime, runtime_ev = _claim(
        "Efficiency analysis shows that our compact model is x5 faster than DISCNet.", None
    )
    schedule, schedule_ev = _claim(
        "The learning rate is reduced by 50% during plateaus up to a minimum of 1e-6.", None
    )
    background, background_ev = _claim(
        "Deep learning methods for image restoration can significantly reduce the "
        "degradation of captured images.",
        None,
    )
    graph = _graph(
        [
            (schedule, schedule_ev),
            (background, background_ev),
            (runtime, runtime_ev),
        ],
        question="Does lightweight image restoration reduce runtime?",
    )

    selected = select_report_claims(graph)

    assert selected[0].id == runtime.id


def test_a_sentence_that_cites_a_table_is_not_a_table_fragment():
    prose = "As we show in Table 4, our model is 5x faster than DISCNet."
    caption = "Table 4. Runtime comparison on commercial mobile devices."

    assert classify_claim(prose) != ClaimKind.TABLE_FRAGMENT
    assert classify_claim(caption) == ClaimKind.TABLE_FRAGMENT


def test_a_reference_list_row_is_not_a_claim():
    reference = (
        "Conde, M.V., Burchi, M., Timofte, R.: Conformer and blind noisy students "
        "for improved image restoration. In: CVPR, pp. 1-10 (2022)"
    )

    assert classify_claim(reference) == ClaimKind.REFERENCE
    claim, _ = _claim(reference, None)
    assert not is_report_eligible(claim)


def test_a_running_header_glued_to_a_sentence_is_not_a_claim():
    text = (
        "Real-time UDC Image Restoration and HDR on Smartphones 7 Loss function "
        "The model is trained using a weighted sum of L1 loss, SSIM loss and gradient loss."
    )

    assert classify_claim(text) == ClaimKind.TRUNCATED


def test_a_method_question_boosts_method_claims():
    from research_os.reporting.artifacts import select_report_claims

    ablation, ablation_ev = _claim(
        "We changed the fusion from addition to concatenation, which degraded performance.", None
    )
    method, method_ev = _claim(
        "We propose a lightweight dual-branch network with a learnable lookup table.", None
    )
    graph = _graph(
        [(ablation, ablation_ev), (method, method_ev)],
        question="What method does the paper propose?",
    )

    selected = select_report_claims(graph)

    assert selected[0].id == method.id

def test_prose_listing_two_metrics_is_not_a_table_row():
    """`PSNR, SSIM` in a sentence used to match the flattened-header pattern,
    which excluded real findings from every report (aioir_002 cf3)."""
    prose = (
        "Integrating depth information priors derived from Depth Anything V2 "
        "demonstrably improves restoration quality, increasing PSNR, SSIM, and "
        "reducing LPIPS."
    )
    header = "PSNR SSIM LPIPS Rain100H 29.37 0.881 0.055"

    assert classify_claim(prose) != ClaimKind.TABLE_FRAGMENT
    assert classify_claim(header) == ClaimKind.TABLE_FRAGMENT


def test_report_does_not_publish_legacy_cost_table_or_glued_folio():
    cost = (
        "Method Adaptation Time Inference Time GPU Memory PSNR "
        "Baseline - 0.59s 3232M 15.64 Adapted 32.25s 0.59s 23504M 20.21 4.3."
    )
    broken = (
        "When integrated into the baseline, the method gains +4.47 dB on "
        "Rain100H and +2.79 dB on RealBlur- 15480."
    )
    good = (
        "When integrated into the baseline, the method gains +4.47 dB on "
        "Rain100H and +2.79 dB on RealBlur-J."
    )
    assert classify_claim(cost) == ClaimKind.TABLE_FRAGMENT
    assert classify_claim(broken) == ClaimKind.TRUNCATED
    for text in (cost, broken):
        assert not is_report_eligible(_claim(text, "Results")[0])
    assert is_report_eligible(_claim(good, "Results")[0])

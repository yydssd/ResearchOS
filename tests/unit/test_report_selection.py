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


def _graph(pairs: list[tuple[Claim, Evidence]]) -> RunGraph:
    claims = [claim for claim, _ in pairs]
    evidence = [ev for _, ev in pairs]
    return RunGraph(
        run_id="run_sel",
        question_text="Does it help?",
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

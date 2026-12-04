"""Table rows are facts, not report sentences.

The five-task P8 rerun produced 265 findings for one task because every numeric
table row matched `_CLAIM_MARKERS` (`PSNR`/`SSIM`/`%`) and became a claim whose
text was a cell concatenation. The row still belongs to the table answer and
the quantitative ledger; it must not enter the prose claim ledger.
"""

from __future__ import annotations

from research_os.domain.enums import EvidenceType
from research_os.domain.models import Evidence
from research_os.research.claim_builder import HeuristicClaimBuilder


def _evidence(text: str, evidence_type: EvidenceType = EvidenceType.TEXT) -> Evidence:
    return Evidence(
        source_version_id="sv_1",
        evidence_type=evidence_type,
        text=text,
        chunk_id="chunk_1",
        char_start=0,
        char_end=len(text),
        table="Table 1" if evidence_type == EvidenceType.TABLE else None,
    )


def test_a_table_row_never_becomes_a_claim():
    table_row = _evidence(
        "Learnable | λ — | PSNR 32.80 dB | SSIM .919", EvidenceType.TABLE
    )

    claims, relations = HeuristicClaimBuilder().build([table_row])

    assert claims == []
    assert relations == []


def test_table_rows_do_not_enter_a_prose_claim_ledger():
    table_row = _evidence(
        "FReSH-IR | 11.42 ms | 31.11 dB", EvidenceType.TABLE
    )
    prose = _evidence("Our method improves PSNR by 0.42 dB on SIDD.")

    claims, relations = HeuristicClaimBuilder().build([table_row, prose])

    assert len(claims) == 1
    assert claims[0].text == prose.text
    assert {relation.evidence_id for relation in relations} == {prose.id}

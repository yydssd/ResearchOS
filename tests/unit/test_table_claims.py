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


def test_a_text_typed_flat_table_row_never_becomes_a_claim():
    # The HTML loader can flatten a <tr> into TEXT before the extractor sees it;
    # the type check alone misses this row, and the PSNR/SSIM cells then become a
    # "claim" that pollutes pairing and the report.
    table_row = _evidence(
        "Restormer | Column 1 29.37 | Snow PSNR 0.881 | Snow SSIM 29.22 | "
        "Rain + Fog PSNR 0.907 | Rain + Fog SSIM 31.21",
        EvidenceType.TEXT,
    )

    claims, relations = HeuristicClaimBuilder().build([table_row])

    assert claims == []
    assert relations == []


def test_a_pdf_table_dump_never_becomes_a_prose_claim():
    """PyMuPDF renders a whole PDF table as TEXT; its header σ=25 must not
    become a PSNR and its rows must not enter the prose ledger."""
    table_dump = _evidence(
        "Task Type Method Step PSNR SSIM FID Time Parameters Memory "
        "Raindrop Removal DuRN 31.24dB 0.926 30.63 0.09s 10.2M 4108MB "
        "CCN 31.44dB 0.947 28.94 0.80s 12.4M 3738MB "
        "Rain100L Method PSNR SSIM PSNR SSIM PSNR SSIM 29.92 0.970 35.64 0.971 "
        "33.81 0.932 31.00 0.880 27.85 0.792 31.62 0.909",
        EvidenceType.TEXT,
    )

    claims, relations = HeuristicClaimBuilder().build([table_dump])

    assert claims == []
    assert relations == []


def test_a_long_prose_paragraph_with_many_numbers_survives():
    prose = _evidence(
        "On SOTS, the method reaches 29.92 dB PSNR and 0.970 SSIM; on Rain100L, "
        "it reaches 35.64 dB PSNR and 0.971 SSIM, while the baseline is lower. "
        "The improvements are consistent across the three runs.",
        EvidenceType.TEXT,
    )

    claims, _ = HeuristicClaimBuilder().build([prose])

    assert len(claims) == 1


def test_a_prose_sentence_with_one_pipe_and_one_metric_survives():
    prose = _evidence(
        "The baseline reports PSNR 28.1 | our method improves it by 0.4 dB.",
        EvidenceType.TEXT,
    )

    claims, _ = HeuristicClaimBuilder().build([prose])

    assert len(claims) == 1
    assert claims[0].text == prose.text

def test_a_checkmark_ablation_row_never_becomes_a_claim():
    """A flattened ablation row ("D | Deform ✓ | Deg-Cond ✓ | Seam ✓ | TTD × |
    PSNR 28.25 | Grid Score 38.7") has one metric and only two numbers, so the
    metric/number rule let it through; it then paired with sibling rows as a prose
    claim carrying a PSNR value and no benchmark."""
    row = _evidence(
        "D | Deform ✓ | Deg-Cond ✓ | Seam ✓ | TTD × | PSNR 28.25 | Grid Score 38.7.",
        EvidenceType.TEXT,
    )

    claims, _ = HeuristicClaimBuilder().build([row])

    assert claims == []


def test_a_sentence_with_a_multiplication_sign_is_not_a_table_row():
    """'5×5' twice plus a pipe must not read as a checkmark matrix: the mark rule
    needs a table-shaped pipe line, not arithmetic."""
    prose = _evidence(
        "We use a 5×5 and a 7×7 kernel | the larger one wins on PSNR by 0.3 dB.",
        EvidenceType.TEXT,
    )

    claims, _ = HeuristicClaimBuilder().build([prose])

    assert len(claims) == 1

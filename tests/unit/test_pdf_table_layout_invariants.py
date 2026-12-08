"""Public-path invariants for PDF table facts, independent of any paper layout."""
from collections import Counter

import pytest

from research_os.documents.chunks import chunk_pages
from research_os.documents.loader import load_document
from research_os.research.table_evidence import extract_table_evidence, table_facts


@pytest.mark.parametrize(
    "offset, reverse, leading_page, dataset, omit",
    [
        ((0, 0), False, False, "DND", False),
        ((188, 72), False, False, "DND", False),
        ((52, 91), True, False, "DND", False),
        ((118, 51), True, True, "DND", False),
        ((70, 44), False, True, "SIDD", False),
        ((180, 38), True, True, "DND", True),
    ],
    ids=("baseline", "move", "text-order", "new-page", "rename-dataset", "blank-cell"),
)
def test_numeric_identity_is_invariant_under_pdf_layout_changes(
    tmp_path, offset, reverse, leading_page, dataset, omit,
):
    fitz = pytest.importorskip("pymupdf")
    pytest.importorskip("pymupdf4llm")
    pdf = tmp_path / "layout-variation.pdf"
    with fitz.open() as doc:
        if leading_page:
            doc.new_page().insert_text((30, 30), "Review copy")
        page = doc.new_page()
        dx, dy = offset
        rows = [
            (108, ("Method", "LabAlpha", "LabBeta", "LabGamma")),
            (121, ("PSNR", "31.24", None if omit else "33.58", "38.12")),
            (132, ("SSIM", "0.801", "0.867", "0.928")),
        ]
        items = [(x, y, t) for y, row in rows for x, t in zip((64, 110, 155, 200), row) if t]
        if reverse:
            items.reverse()
        for x, y, label in items:
            width = fitz.get_text_length(label, fontsize=7)
            page.insert_text((x + dx - width / 2, y + dy), label, fontsize=7)
        page.insert_text((52 + dx, 89 + dy), f"Table 7: Evaluation on {dataset}.", fontsize=7)
        doc.save(pdf)

    pages = load_document(pdf)
    chunks = chunk_pages(pages, "synthetic-layout")
    index = {chunk.id: chunk for chunk in chunks}
    bundle = extract_table_evidence(chunks)
    evidences = {ev.id: ev for ev in bundle.evidence}
    observed = Counter()
    for fact in table_facts(bundle.rows):
        evidence = evidences[fact.evidence_id]
        assert evidence.page_index == int(leading_page)
        assert fact.table == "Table 7"
        assert fact.dataset == dataset
        assert evidence.char_start is not None and evidence.char_end is not None
        assert index[evidence.chunk_id].text[evidence.char_start:evidence.char_end] == evidence.text
        observed[fact.row, fact.metric, fact.value] += 1

    expected = Counter({
        ("LabAlpha", "PSNR", 31.24): 1,
        ("LabAlpha", "SSIM", 0.801): 1,
        ("LabBeta", "SSIM", 0.867): 1,
        ("LabGamma", "PSNR", 38.12): 1,
        ("LabGamma", "SSIM", 0.928): 1,
    })
    if not omit:
        expected["LabBeta", "PSNR", 33.58] = 1
    assert observed == expected

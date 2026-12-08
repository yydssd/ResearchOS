import pytest

from research_os.documents.pdf_tables import extract_pdf_tables


_DIRECTION = 'The left side of the arrow "→" indicates the training set, and the right side indicates the test set.'


def _protocol_pdf(tmp_path, *, label="OTS→O-HAZE", reference=2, direction=_DIRECTION,
                  metrics="PSNR and SSIM", example="18.9 dB/0.760", duplicate=False):
    pymupdf = pytest.importorskip("pymupdf")
    pytest.importorskip("pymupdf4llm")
    path = tmp_path / "protocols.pdf"
    font = pymupdf.Font("Helvetica")

    def put(page, x, y, text, *, center=False):
        if center:
            x -= font.text_length(text, fontsize=8) / 2
        page.insert_text((x, y), text, fontsize=8, fontname="protocolfont")

    def grid(page, top, name, protocols):
        put(page, 45, top - 13, f"Table {name}: Quantitative comparison on benchmark datasets.")
        xs = (75, 155, 240, 325)
        for x, word in zip(xs, ("Protocol", "Alpha [5]", "Beta", "Gamma (Ours)")):
            put(page, x, top + 12, word, center=True)
        for y in (top, top + 17, top + 35, top + 53, top + 71):
            page.draw_line((42, y), (370, y))
        for j, (scope, values) in enumerate(protocols):
            for x, word in zip(xs, (scope, *values)):
                if word:
                    put(page, x, top + 29 + j * 18, word, center=True)

    with pymupdf.open() as doc:
        page = doc.new_page()
        page.insert_font(fontname="protocolfont", fontbuffer=font.buffer)
        if direction:
            put(page, 45, 45, direction)
        grid(page, 105, 2, [("ITS→ITS", ("31.0/0.960", "33.0/0.971", "35.5/0.991")),
                            (label, ("17.2/0.712", "18.3/0.766", "19.1/0.786")),
                            (label if duplicate else "OTS→NH-HAZE", ("13.4/0.548", "14.8/0.638", "15.8/0.648"))])
        grid(page, 215, 3, [("OTS→O-HAZE", ("22.2/0.711", "23.3/0.733", "24.4/0.755")),
                            ("OTS→NH-HAZE", ("25.5/0.788", "26.6/0.799", "27.7/0.822"))])
        next_page = doc.new_page()
        next_page.insert_font(fontname="protocolfont", fontbuffer=font.buffer)
        put(next_page, 45, 75, f"As shown in Table {reference}, {_DIRECTION}")
        put(next_page, 45, 91, f"The quantitative results report {metrics}. A model achieves {example}, for example.")
        doc.save(path)
    return path


def _read(path):
    return {p.table.label: p.table for p in extract_pdf_tables(path) if p.table.rows}


def test_directed_protocol_uses_referenced_metric_order_in_its_own_table(tmp_path):
    tables = _read(_protocol_pdf(tmp_path))
    assert set(tables) == {"Table 2"}
    t = tables["Table 2"]
    assert [(c.train_dataset, c.dataset) for c in t.columns] == [("ITS", "ITS"), ("OTS", "O-HAZE"), ("OTS", "NH-HAZE")]
    beta = next(r for r in t.rows if r.label == "Beta")
    assert [(v.label, v.value, v.unit) for v in beta.cells[1].values] == [("PSNR", 18.3, "dB"), ("SSIM", .766, None)]


@pytest.mark.parametrize("label, expected", [(None, None), ("OTS←O-HAZE", None), ("O-HAZE→OTS", ("O-HAZE", "OTS"))])
def test_directed_protocol_does_not_inherit_missing_or_swap_direction(tmp_path, label, expected):
    table = _read(_protocol_pdf(tmp_path, label=label))["Table 2"]
    scopes = {(c.train_dataset, c.dataset) for c in table.columns}
    assert scopes == ({("ITS", "ITS"), ("OTS", "NH-HAZE")} | ({expected} if expected else set()))


@pytest.mark.parametrize("options", [
    {"direction": ""}, {"reference": 9}, {"duplicate": True}, {"metrics": "SSIM and PSNR"}, {"example": "18.9 dB/76.0%"},
])
def test_directed_protocol_rejects_ambiguous_or_unqualified_facts(tmp_path, options):
    assert not _read(_protocol_pdf(tmp_path, **options))

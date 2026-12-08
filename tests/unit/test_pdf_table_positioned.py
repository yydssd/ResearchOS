import pytest

from research_os.documents.pdf_tables import _geometry_positioned_tables, extract_pdf_tables


def _words(items):
    return [(x - 2, y - 2, x + 2, y + 2, token) for x, y, token in items]


def _transposed(*, x=0, y=0, missing=False, straddles=False):
    return _words([(a + x, b + y, token) for a, b, token in [
        (34, 30, "Method"), (70, 30, "Method-A"), (104, 30, "Method-B"), (138, 30, "Ours"),
        (70, 37, "[1]"), (104, 37, "[2]"),
        (34, 45, "PSNR"), (70, 45, "31.20"), (138, 45, "39.56"),
        (34, 56, "SSIM"), (70, 56, "0.810"), (104, 56, "0.880"), (138, 56, "0.956"),
        *([] if missing else [(121 if straddles else 104, 45, "34.13")]),
    ]])


def _vertical(*, x=0, y=0, datasets=("Rain100H", "Rain100L")):
    return _words([(a + x, b + y, token) for a, b, token in [
        (93, 34, datasets[0]), (145, 34, datasets[1]),
        (44, 44, "Method"), (80, 44, "PSNR"), (106, 44, "SSIM"), (132, 44, "PSNR"), (158, 44, "SSIM"),
        (44, 55, "Model-A"), (80, 55, "30.24"), (106, 55, "0.810"), (132, 55, "34.40"), (158, 55, "0.930"),
        (44, 66, "Model-B"), (80, 66, "30.65"), (106, 66, "0.894"), (132, 66, "37.28"), (158, 66, "0.970"),
    ]])


def _caption(left, right, y, text):
    return (left, y - 2, right, y + 2, text)


def test_transposed_missing_slot_keeps_later_value_with_its_method():
    words = _transposed(missing=True) + [_caption(32, 140, 17, "Table 3: Results on DND.")]
    [table] = _geometry_positioned_tables(words)
    assert [(col.dataset, col.label) for col in table.columns] == [("DND", "PSNR"), ("DND", "SSIM")]
    assert [(r.label, [cell.value for cell in r.cells]) for r in table.rows] == [
        ("Method-A", [31.20, 0.810]), ("Method-B", [None, 0.880]), ("Ours", [39.56, 0.956]),
    ]


def test_transposed_rejects_a_numeric_word_straddling_two_methods():
    words = _transposed(straddles=True) + [_caption(32, 140, 17, "Table 3: Results on DND.")]
    assert not _geometry_positioned_tables(words)


def test_two_transposed_methods_can_have_a_missing_value():
    words = [w for w in _transposed(missing=True) if w[0] < 130]
    [table] = _geometry_positioned_tables(words + [_caption(32, 140, 17, "Table 3: Results on DND.")])
    assert [cell.value for cell in table.rows[1].cells] == [None, 0.880]


def test_transposed_caption_does_not_name_the_grid_in_the_other_column():
    a = _transposed() + [_caption(32, 140, 17, "Table 3: Results on DND.")]
    b = _transposed(x=220) + [_caption(252, 360, 71, "Figure 1: Results on SIDD.")]
    [table] = _geometry_positioned_tables(a + b)
    assert table.label == "Table 3"
    assert {column.dataset for column in table.columns} == {"DND"}


def test_bottom_caption_binds_to_its_unique_adjacent_grid():
    words = _vertical() + [_caption(27, 174, 82, "Table 1: Benchmark on Rain100H and Rain100L.")]
    [table] = _geometry_positioned_tables(words)
    assert table.label == "Table 1"
    assert [c.dataset for c in table.columns] == ["Rain100H", "Rain100H", "Rain100L", "Rain100L"]
    assert [c.value for c in table.rows[-1].cells] == [30.65, 0.894, 37.28, 0.970]


@pytest.mark.parametrize("intervening", [
    [_caption(45, 152, 75, "Figure 9: A separate result.")],
    _words([(44, 74, "Method"), (90, 74, "Time"), (135, 74, "Memory")]),
])
def test_bottom_caption_does_not_leap_over_another_object(intervening):
    words = _vertical() + intervening + [_caption(27, 174, 89, "Table 1: Results on Rain100H and Rain100L.")]
    assert not _geometry_positioned_tables(words)


def test_bottom_caption_rejects_an_equally_near_grid_on_the_other_side():
    title = _caption(27, 174, 82, "Table 1: Results on Rain100H and Rain100L.")
    words = _vertical() + [title] + _vertical(y=64)
    assert not _geometry_positioned_tables(words)


def test_bottom_caption_does_not_bind_to_the_other_column():
    words = _vertical() + [_caption(240, 390, 82, "Table 1: Results on Rain100H and Rain100L.")]
    assert not _geometry_positioned_tables(words)


def test_bottom_caption_rejects_a_raster_figure_without_text():
    class Page:
        def get_image_info(self):
            return [{"bbox": (40, 69, 158, 78)}]

    words = _vertical() + [_caption(27, 174, 82, "Table 1: Results on Rain100H and Rain100L.")]
    assert not _geometry_positioned_tables(words, page=Page())


@pytest.mark.parametrize("layout", ["straddled", "tie", "intervening", "other_column"])
def test_public_pdf_extraction_skips_geometrically_ambiguous_bindings(tmp_path, layout):
    pymupdf = pytest.importorskip("pymupdf")
    pytest.importorskip("pymupdf4llm")
    if layout == "straddled":
        words = _transposed(straddles=True) + [_caption(32, 140, 17, "Table 3: Results on DND.")]
    elif layout == "other_column":
        words = _vertical() + [_caption(240, 390, 82, "Table 1: Results on Rain100H and Rain100L.")]
    else:
        words = _vertical() + [_caption(27, 174, 82, "Table 1: Results on Rain100H and Rain100L.")]
        if layout == "tie":
            # Distinct values in the lower grid make a mistaken association visible.
            words += [(x0, y0, x1, y1, "38.02" if token == "37.28" else token)
                      for x0, y0, x1, y1, token in _vertical(y=64)]
        else:
            words.append(_caption(34, 174, 74, "Figure 9: Unrelated result."))

    pdf_path = tmp_path / "geometry.pdf"
    with pymupdf.open() as doc:
        page = doc.new_page()
        for left, top, right, bottom, token in sorted(words, key=lambda w: (w[1], w[0])):
            width = pymupdf.get_text_length(token, fontsize=6)
            x = left if token.startswith(("Table ", "Figure ")) else (left + right - width) / 2
            page.insert_text((x, (top + bottom) / 2 + 5), token, fontsize=6)
        doc.save(pdf_path)
    assert not any(item.table.rows for item in extract_pdf_tables(pdf_path))

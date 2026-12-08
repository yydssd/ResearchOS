"""Bounded coordinate recovery for PDF metrics that Markdown grids misalign."""
from contextlib import nullcontext

import pytest

from research_os.documents.pdf_tables import (
    PdfTable,
    _geometry_fallback,
    _geometry_tables,
    parse_markdown_tables,
)


def _words(items):
    return [(x-2, y-2, x+2, y+2, token, 0, 0, i) for i, (x, y, token) in enumerate(items)]


def _grid(start=0, number="1", *, include_second_header=True):
    def at(x, y, token):
        return (x, y + start, token)

    grid = [
        at(45, 10, "TABLE"), at(58, 10, number), at(34, 19, "Benchmark"),
        at(44, 29, "Method"), at(72, 29, "Venue"), at(112, 29, "SIDD"),
    ]
    if include_second_header:
        grid.append(at(174, 29, "DND"))
    grid.extend(at(x, 42, m) for x, m in zip(
        [100, 124, 162, 186], ["PSNR", "SSIM", "PSNR", "SSIM"]
    ))
    for y, name, cells in ((56, "Method-A", [(100,"31.61"),(124,"0.810"),(174,"-")]),
                           (67, "Method-B", [(100,"32.62"),(124,"0.820"),(162,"35.43"),(186,"0.901")]),
                           (78, "Method-C", [(100,"32.75"),(124,"0.830"),(162,"36.01"),(186,"0.911")])):
        grid += [at(44, y, name), at(72, y, "CVPR22")]
        grid.extend(at(x, y, t) for x, t in cells)
    return grid


def test_recovery_ignores_venue_and_preserves_centered_missing_pair():
    grid = _grid() + [(240, 62, "Unrelated"), (260, 62, "paragraph")]
    [table] = _geometry_tables(_words(grid))
    assert [(c.dataset, c.label) for c in table.columns] == [
        ("SIDD", "PSNR"), ("SIDD", "SSIM"), ("DND", "PSNR"), ("DND", "SSIM")
    ]
    assert [r.label for r in table.rows] == ["Method-A", "Method-B", "Method-C"]
    assert [cell.value for cell in table.rows[0].cells] == [31.61, .810, None, None]
    assert [cell.value for cell in table.rows[1].cells] == [32.62, .820, 35.43, .901]


def test_no_geometry_recovery_if_benchmark_header_is_missing_or_ambiguous():
    assert not _geometry_tables(_words(_grid(include_second_header=False)))
    assert not _geometry_tables(_words(_grid() + [(173, 26, "SOTS")]))


def test_separate_same_page_captions_do_not_mix_benchmark_rows():
    a = _grid()
    b = [(x, y, {"Method-A": "Other-A", "Method-B": "Other-B", "Method-C": "Other-C"}.get(t, t))
         for x,y,t in _grid(start=94,number="2")]
    first, second = _geometry_tables(_words(a + b))
    assert (first.label, second.label) == ("Table 1", "Table 2")
    assert {r.label for r in first.rows}.isdisjoint({r.label for r in second.rows})


def test_side_by_side_captions_and_headers_bind_only_to_their_own_rows():
    a = _grid()
    b = [(x + 210, y, token.replace("Method-", "Other-")) for x, y, token in _grid(number="2")]
    first, second = _geometry_tables(_words(a + b))
    assert (first.label, second.label) == ("Table 1", "Table 2")
    assert [row.label for row in first.rows] == ["Method-A", "Method-B", "Method-C"]
    assert [row.label for row in second.rows] == ["Other-A", "Other-B", "Other-C"]


@pytest.mark.parametrize("x,value", [(174,"31.65"), (162,"34.12")])
def test_unclear_numeric_row_is_not_emitted_or_used_to_shift_next_row(x, value):
    # Out-of-column number or duplicate PSNR in B: never reassign it.
    grid = _grid() + [(x, 67, value)]
    [table] = _geometry_tables(_words(grid))
    assert [r.label for r in table.rows] == ["Method-A", "Method-C"]
    assert table.rows[-1].cells[-2].value == 36.01


@pytest.mark.parametrize("offset", [0, 300])
def test_unqualified_caption_blocks_attachment_to_another_table(offset):
    earlier = [(45, 10, "Table"), (58, 10, "1:"), (90, 10, "Benchmark results.")]
    other = [(x + offset, y + 8, token) for x, y, token in _grid() if y >= 29]
    if offset:
        assert not _geometry_tables(_words(earlier + other))
    other += [(45 + offset, 18, "Table"), (58 + offset, 18, "2:"),
              (90 + offset, 18, "Noise levels.")]
    assert not _geometry_tables(_words(earlier + other))


def test_non_target_metric_does_not_fill_a_blank_psnr_column():
    grid = [(x, y, token) for x, y, token in _grid() if (x, y) != (162, 67)]
    grid += [(149, 42, "LPIPS"), (154, 67, "0.17"), (149, 78, "0.18")]
    [table] = _geometry_tables(_words(grid))
    assert [(column.dataset, column.label) for column in table.columns] == [
        ("SIDD", "PSNR"), ("SIDD", "SSIM"), ("DND", "PSNR"), ("DND", "SSIM"),
    ]
    assert [row.label for row in table.rows] == ["Method-A", "Method-C"]
    assert table.rows[-1].cells[-2].value == 36.01


@pytest.mark.parametrize("x", [92, 149])
def test_unknown_metric_header_in_the_grid_makes_its_columns_ambiguous(x):
    grid = _grid() + [(x, 42, "NIQE")]
    assert not _geometry_tables(_words(grid))


@pytest.mark.parametrize("conflict", [False, True])
def test_fallback_preserves_existing_values_rows_and_provenance(monkeypatch, conflict):
    pymupdf = pytest.importorskip("pymupdf")
    old_value = "32.63" if conflict else "32.62"
    [old] = parse_markdown_tables(f"""Table 1: Benchmark results. * denotes values taken from the original paper.

| Method | PSNR | SSIM | PSNR | SSIM |
| --- | --- | --- | --- | --- |
| Method-A* | 31.61 | 0.810 | - | - |
| Method-B | {old_value} | 0.820 | 35.43 | 0.901 |
| Method-C | 32.75 | 0.830 | 36.01 | 0.911 |
""")
    grid = [(x, y, "Method-A*" if token == "Method-A" else token)
            for x, y, token in _grid() if (x, y) != (186, 78)]

    class Page:
        def get_text(self, mode=None):
            return _words(grid) if mode == "words" else "Table 1 PSNR SSIM"

    monkeypatch.setattr(pymupdf, "open", lambda _: nullcontext([Page()]))
    [result] = _geometry_fallback("in-memory.pdf", [PdfTable(0, "p.1", old)])
    assert result.table.rows == old.rows
    assert result.table.footnotes == old.footnotes
    assert result.table.rows[0].marker == "*"
    assert result.table.rows[2].cells[3].value == 0.911
    assert [column.dataset for column in result.table.columns] == (
        [None] * 4 if conflict else ["SIDD", "SIDD", "DND", "DND"]
    )

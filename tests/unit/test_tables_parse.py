from pathlib import Path

from research_os.documents.chunks import chunk_pages
from research_os.documents.html import html_to_pages
from research_os.documents.tables import parse_tables, strip_tables

FIXTURE = Path(__file__).resolve().parent.parent / "fixtures" / "tables" / "fresh_v3_table.html"
REAL_FIXTURE = (
    Path(__file__).resolve().parent.parent
    / "fixtures"
    / "tables"
    / "fresh_v3_real_table1.html"
)
SPAN_FIXTURE = (
    Path(__file__).resolve().parent.parent
    / "fixtures"
    / "tables"
    / "latex_span_tables.html"
)


def _raw() -> str:
    return FIXTURE.read_text(encoding="utf-8")


def test_parser_keeps_row_column_unit_and_footnote():
    parsed = parse_tables(_raw())
    assert len(parsed.tables) == 1
    table = parsed.tables[0]

    assert table.label == "Table 1"
    assert "Runtime and average PSNR-Y" in table.caption
    assert [(column.label, column.unit) for column in table.columns] == [
        ("Runtime", "ms"),
        ("PSNR-Y", "dB"),
    ]
    assert [row.label for row in table.rows] == ["FReSH-IR", "AdaIR†"]

    fresh = table.rows[0]
    assert fresh.cells[0].value == 11.42
    assert fresh.cells[0].unit == "ms"
    assert fresh.cells[1].value == 31.11
    assert fresh.cells[1].unit == "dB"

    adair = table.rows[1]
    assert adair.marker == "†"
    assert table.footnotes["†"] == "Data from [18], not a run under our setup."


def test_row_line_is_the_exact_quote_evidence_will_store():
    table = parse_tables(_raw()).tables[0]
    assert table.row_line(table.rows[0]) == "FReSH-IR | Runtime 11.42 ms | PSNR-Y 31.11 dB."
    assert table.row_line(table.rows[1]) == "AdaIR† | Runtime 58.64 ms | PSNR-Y 31.58 dB."


def test_strip_tables_removes_cells_from_the_prose_pass():
    raw = _raw()
    stripped = strip_tables(raw, parse_tables(raw).spans)
    assert "11.42" not in stripped
    assert "58.64" not in stripped
    # Length is preserved, so any offset computed on the stripped page still
    # points into the original document.
    assert len(stripped) == len(raw)


def test_table_becomes_one_chunk_not_one_chunk_per_cell():
    pages = html_to_pages(_raw())
    table_pages = [page for page in pages if page.table is not None]
    assert len(table_pages) == 1
    chunks = chunk_pages(table_pages, "sv-test")
    assert len(chunks) == 1
    assert chunks[0].table_block is table_pages[0].table
    assert "11.42" not in "".join(
        page.text for page in pages if page.table is None
    )


def test_latexml_trailing_caption_and_composite_cells():
    tables = parse_tables(REAL_FIXTURE.read_text(encoding="utf-8")).tables
    assert len(tables) == 1
    table = tables[0]
    assert table.label == "Table 1"
    assert "Comparison" in table.caption
    assert [column.label for column in table.columns] == [
        "Computational Cost",
        "Snow100K",
        "OutdoorData",
        "Raindrop A",
        "Average",
    ]
    values = next(row for row in table.rows if "FReSH" in row.label).cells[0].values
    assert [(value.label, value.value, value.unit) for value in values] == [
        ("Params", 3.46, "M"),
        ("MACs", 8.32, "G"),
        ("Runtime", 11.42, "ms"),
    ]


def test_layout_table_without_numbers_is_not_numbered_as_a_data_table():
    raw = """
    <html><body>
      <table><tr><td><img src="a.png"/></td><td><img src="b.png"/></td></tr></table>
    </body></html>
    """
    assert parse_tables(raw).tables == []


def test_latexml_span_tabular_is_parsed_as_a_table():
    tables = parse_tables(SPAN_FIXTURE.read_text(encoding="utf-8")).tables
    assert [table.label for table in tables] == ["Table 2", "Table 3"]

    second = tables[0]
    assert [(column.label, column.unit) for column in second.columns] == [
        ("Runtime", "ms"),
        ("PSNR-Y", "dB"),
    ]
    assert [row.label for row in second.rows] == ["FReSH-IR", "AdaIR†"]
    assert second.rows[0].cells[0].value == 11.42
    assert second.rows[1].cells[0].value == 58.64
    assert second.rows[1].marker == "†"
    assert second.footnotes["†"] == "Data from [18], not a run under our setup."

    third = tables[1]
    assert [row.label for row in third.rows] == ["Full model", "w/o gate"]
    assert third.rows[0].cells[1].value == 3.46


def test_span_table_cells_are_stripped_from_prose_but_captions_remain():
    raw = SPAN_FIXTURE.read_text(encoding="utf-8")
    spans = parse_tables(raw).spans
    stripped = strip_tables(raw, spans)
    assert "11.42" not in stripped
    assert "58.64" not in stripped
    assert "Average runtime and PSNR-Y" in stripped
    assert len(stripped) == len(raw)


def test_void_element_in_a_layout_table_does_not_swallow_the_next_table():
    """An <img> has no </img>. Pushing it on the table stack left the layout
    table open to the end of the document and hid every real table after it."""
    raw = """
    <html><body>
      <figure><table class="ltx_tabular"><tr><td><img src="teaser.png"></td></tr></table>
        <figcaption>Figure 1: teaser</figcaption></figure>
      <figure><table class="ltx_tabular">
        <tr><th>Method</th><th>PSNR-Y</th></tr>
        <tr><td>FReSH-IR</td><td>31.11</td></tr>
      </table><figcaption>Table 1: result</figcaption></figure>
    </body></html>
    """
    tables = parse_tables(raw).tables
    assert [table.label for table in tables] == ["Table 1"]
    assert tables[0].rows[0].cells[0].value == 31.11


def test_math_annotation_text_does_not_leak_into_a_column_label():
    raw = """
    <html><body><table>
      <tr><th>Method</th><th>PSNR-Y<math><semantics><mo>↑</mo>
        <annotation encoding="application/x-tex">\\uparrow</annotation></semantics></math></th></tr>
      <tr><td>FReSH-IR</td><td>31.11</td></tr>
    </table></body></html>
    """
    table = parse_tables(raw).tables[0]
    assert table.columns[0].label == "PSNR-Y"
    assert "\\uparrow" not in table.columns[0].raw


def test_two_level_header_keeps_the_group_name_on_every_sub_column():
    """LaTeXML puts "RTX 4090" (colspan 3) above "360p" / "720p"; a group row
    with a digit in its name must not be mistaken for the first data row."""
    raw = """
    <html><body><table class="ltx_tabular">
      <tr><td></td><td colspan="2">RTX 4090</td></tr>
      <tr><td>Method</td><td>360p</td><td>720p</td></tr>
      <tr><td>FReSH-IR</td><td>0.400</td><td>0.500</td></tr>
    </table></body></html>
    """
    table = parse_tables(raw).tables[0]
    assert [(column.label, column.unit) for column in table.columns] == [
        ("RTX 4090 360p", None),
        ("RTX 4090 720p", None),
    ]
    assert [row.label for row in table.rows] == ["FReSH-IR"]
    assert table.rows[0].cells[0].value == 0.4


def test_trailing_caption_does_not_become_the_next_layout_tables_caption():
    raw = """
    <html><body>
      <table><tr><td>Method</td><td>PSNR</td></tr>
        <tr><td>FReSH-IR</td><td>31.11</td></tr></table>
      <figcaption>Table 1: result</figcaption>
      <table><tr><td><img src="logo.png"></td></tr></table>
    </body></html>
    """
    tables = parse_tables(raw).tables
    assert [table.label for table in tables] == ["Table 1"]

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

"""PDF table rows are conservative: one method, one value per metric column."""

from __future__ import annotations

from pathlib import Path

import pytest

from research_os.documents.pdf_tables import parse_markdown_tables
from research_os.domain.models import DocumentChunk
from research_os.research.table_evidence import extract_table_evidence, table_facts

UFORMER = Path("data/pdfs/v1-01774d34117ffeec.pdf")


def _uformer_table() -> str:
    return "\n".join(
        [
            "Table 1. Denoising results on the SIDD [1] and DND [43] datasets.",
            "||SI|DD|DN|D|",
            "|---|---|---|---|---|",
            "|Method|PSNR _↑_|SSIM _↑_|PSNR _↑_|SSIM _↑_|",
            "|BM3D [12]|25.65|0.685|34.51|0.851|",
            "|RIDNet [4]|38.71|0.914|39.26|0.953|",
        ]
    )


def test_two_level_header_keeps_each_dataset_on_its_columns():
    tables = parse_markdown_tables(_uformer_table())

    assert len(tables) == 1
    table = tables[0]
    assert table.label == "Table 1"
    assert [column.label for column in table.columns] == ["PSNR", "SSIM", "PSNR", "SSIM"]
    assert [column.dataset for column in table.columns] == ["SIDD", "SIDD", "DND", "DND"]
    assert [row.label for row in table.rows] == ["BM3D", "RIDNet"]
    assert [cell.value for cell in table.rows[0].cells] == [25.65, 0.685, 34.51, 0.851]


def test_table_facts_carry_the_dataset_from_the_column():
    table = parse_markdown_tables(_uformer_table())[0]
    chunk = DocumentChunk(
        source_version_id="sv_1",
        chunk_index=0,
        text=table.to_text(),
        table_block=table,
    )

    bundle = extract_table_evidence([chunk])
    facts = table_facts(bundle.rows)

    assert len(bundle.evidence) == 2
    assert {(fact.dataset, fact.metric) for fact in facts} == {
        ("SIDD", "PSNR"),
        ("SIDD", "SSIM"),
        ("DND", "PSNR"),
        ("DND", "SSIM"),
    }
    assert {fact.method for fact in facts} == {"BM3D", "RIDNet"}


def test_a_leader_per_column_table_yields_no_rows():
    """FReSH-ClusIR's Table 3 is rank-aligned: each cell in one visual row names a
    *different* method. A row is not one method, so no fact may be emitted."""
    text = "\n".join(
        [
            "Table 3: Single-task restoration results, including denoising on Kodak24, dehazing on SOTS.",
            "|**Kodak24**|_σ_=15|**PSNR**<br> _σ_=25|_σ_=50|**SOTS**|**PSNR/SSIM**|**Rain100L**|**PSNR/SSIM**|",
            "|---|---|---|---|---|---|---|---|",
            "|DnCNN [79]|34.60|32.14|28.95|DehazeNet [2]|22.46/0.851|UMR [67]|32.39/0.921|",
        ]
    )

    tables = parse_markdown_tables(text)

    assert len(tables) == 1
    assert len(tables[0].columns) == 5
    assert tables[0].rows == []
    assert "no row had exactly one method" in tables[0].parse_notes[0]


def test_a_transposed_method_table_is_not_a_row_table():
    """Uformer Table 5 puts methods in columns and metrics in rows; reading the
    PSNR row as a method would invent a method called PSNR."""
    text = "\n".join(
        [
            "Table 5. Ablation on the deraining dataset.",
            "||DMENet [29]|JNB [50]|",
            "|---|---|---|",
            "|PSNR_↑_|23.41|23.84|",
            "|SSIM_↑_|0.714|0.715|",
        ]
    )

    tables = parse_markdown_tables(text)

    assert all(table.rows == [] for table in tables)


@pytest.mark.skipif(not UFORMER.exists(), reason=f"gitignored cache missing: {UFORMER}")
def test_the_real_uformer_table_has_both_datasets():
    from research_os.documents.loader import load_pdf

    pages = load_pdf(UFORMER)
    table = next(page.table for page in pages if page.table and page.table.label == "Table 1")

    assert [column.dataset for column in table.columns] == ["SIDD", "SIDD", "DND", "DND"]
    assert len(table.rows) == 9


def test_adjacent_pdf_grids_do_not_share_caption():
    text = "\n".join([
        "Table 1. SIDD benchmark.",
        "|Method|PSNR|", "|---|---|", "|A|31.5|", "",
        "|Method|PSNR|", "|---|---|", "|B|32.5|",
        "Table 2. DND benchmark.",
    ])
    tables = parse_markdown_tables(text)
    assert [(t.label, t.rows[0].label) for t in tables] == [("Table 1", "A"), ("Table 2", "B")]


def test_unknown_explicit_dataset_never_inherits_previous_group():
    text = "\n".join([
        "Table 1. Benchmark.",
        "|Method|SIDD|NewSet|", "|---|---|---|",
        "|Method|PSNR|PSNR|", "|A|31.5|32.5|",
    ])
    assert parse_markdown_tables(text)[0].rows == []


def test_pdf_numbers_are_complete_and_psnr_y_is_distinct():
    text = "\n".join([
        "Table 1. Benchmark.",
        "|Method|PSNR-Y|", "|---|---|", "|A|−2.5|",
        "|B|1e-3|", "|C|Model-31.5|",
    ])
    table = parse_markdown_tables(text)[0]
    assert table.columns[0].label == "PSNR-Y"
    assert [(r.label, r.cells[0].value) for r in table.rows] == [("A", -2.5), ("B", 0.001)]


def test_method_marker_keeps_prior_work_footnote():
    text = "\n".join([
        "Table 1. Benchmark. † methods reported from prior work.",
        "|Method|PSNR|", "|---|---|", "|† A|31.5|",
    ])
    table = parse_markdown_tables(text)[0]
    chunk = DocumentChunk(
        source_version_id="sv_1", chunk_index=0, text=table.to_text(), table_block=table
    )
    [fact] = table_facts(extract_table_evidence([chunk]).rows)
    assert (fact.method, fact.marker, fact.footnote) == (
        "A", "†", "† methods reported from prior work."
    )


def test_cache_invalidates_when_pdf_at_same_path_changes(tmp_path, monkeypatch):
    import sys
    from types import SimpleNamespace

    from research_os.documents.pdf_tables import extract_pdf_tables

    path = tmp_path / "same.pdf"
    calls = []

    def render(name, *, page_chunks):
        value = Path(name).read_text(encoding="utf-8")
        calls.append(value)
        return [{
            "metadata": {"page_number": 1},
            "text": f"Table 1. Benchmark.\n|Method|PSNR|\n|---|---|\n|A|{value}|",
        }]

    monkeypatch.setitem(sys.modules, "pymupdf4llm", SimpleNamespace(to_markdown=render))
    path.write_text("31.5", encoding="utf-8")
    assert extract_pdf_tables(path)[0].table.rows[0].cells[0].value == 31.5
    assert extract_pdf_tables(path)[0].table.rows[0].cells[0].value == 31.5
    path.write_text("32.55", encoding="utf-8")
    assert extract_pdf_tables(path)[0].table.rows[0].cells[0].value == 32.55
    assert calls == ["31.5", "32.55"]


def test_pdf_marker_definition_in_caption_is_preserved():
    text = "\n".join([
        "Table 2. Deblurring results. _†_ denotes recurrent/multi-stage designs for better performance.",
        "|Method|PSNR|", "|---|---|", "|_†_A|31.5|",
    ])
    table = parse_markdown_tables(text)[0]
    assert table.rows[0].marker == "†"
    assert table.footnotes["†"] == "† denotes recurrent/multi-stage designs for better performance."



def test_empty_header_corner_is_a_label_only_for_attested_efficiency_rows():
    text = "\n".join([
        "Table 5. Comparison for denoising on the SIDD dataset.",
        "||GMACs|# Param|PSNR _↑_|",
        "|---|---|---|---|",
        "|UNet-T|15.49G|9.50M|39.62|",
        "|Uformer-T|12.00G|5.23M|39.66|",
    ])
    table = parse_markdown_tables(text)[0]
    assert [column.label for column in table.columns] == ["GMACs", "Params", "PSNR"]
    assert [(row.label, row.cells[1].value, row.cells[2].value) for row in table.rows] == [
        ("UNet-T", 9.5, 39.62), ("Uformer-T", 5.23, 39.66),
    ]
    transposed = text.replace("|UNet-T|", "|PSNR|")
    assert parse_markdown_tables(transposed)[0].rows == []


@pytest.mark.skipif(not UFORMER.exists(), reason=f"gitignored cache missing: {UFORMER}")
def test_cached_uformer_table5_recovers_same_row_parameters_and_psnr():
    from research_os.documents.loader import load_pdf

    page = next(page for page in load_pdf(UFORMER) if page.table and page.table.label == "Table 5")
    assert page.page_label == "p.7"
    assert "SIDD" in page.table.caption
    methods = {row.label: row for row in page.table.rows}
    assert methods["Uformer-T"].cells[1].value == 5.23
    assert methods["Uformer-T"].cells[2].value == 39.66
    assert methods["UNet-T"].cells[1].value == 9.50
    assert methods["UNet-T"].cells[2].value == 39.62


def test_explicit_transposed_measurements_keep_method_scope_and_evidence():
    text = "\n".join([
        "Table 6: Enhancement on the MIT-Adobe FiveK dataset.",
        "|Method|Model Alpha [10]|Model-B [20]|Model-C (Ours)|",
        "|---|---|---|---|",
        "|PSNR (dB)|21.96|23.04|**23.73**|",
        "|SSIM|.866|.893|.925|",
    ])
    [table] = parse_markdown_tables(text)
    chunk = DocumentChunk(
        source_version_id="sv_test", chunk_index=0, text=table.to_text(), table_block=table
    )
    bundle = extract_table_evidence([chunk])
    facts = table_facts(bundle.rows)
    assert table.label == "Table 6"
    assert [(fact.method, fact.metric, fact.value) for fact in facts] == [
        ("Model Alpha", "PSNR", 21.96), ("Model Alpha", "SSIM", .866),
        ("Model-B", "PSNR", 23.04), ("Model-B", "SSIM", .893),
        ("Model-C", "PSNR", 23.73), ("Model-C", "SSIM", .925),
    ]
    assert all(fact.dataset == "MIT-Adobe FiveK" for fact in facts)
    assert {fact.unit for fact in facts if fact.metric == "PSNR"} == {"dB"}
    assert all(chunk.text[ev.char_start:ev.char_end] == ev.text for ev in bundle.evidence)


@pytest.mark.parametrize(("header", "last"), [
    ("|Method|A [1]|A [2]|", "|SSIM|.7|.8|"),
    ("|Method|A|B|", "|SSIM|.7|"),
    ("|Method|A|B|", "|PSNR|30.2|31.0|"),
    ("|Method|A|B|", "|SSIM|A=0.7|.8|"),
    ("|Method|A|B|", "|SSIM on DND|.7|.8|"),
])
def test_ambiguous_transposed_grid_does_not_guess(header, last):
    [table] = parse_markdown_tables("\n".join([
        "Table 1. SIDD.", header, "|---|---|---|", "|PSNR|30.0|31.0|", last,
    ]))
    assert not table.rows
    assert "ambiguous transposed method table; table skipped" in table.parse_notes


def test_ours_needs_source_scoped_method_and_mixed_caption_leaves_dataset_unset():
    [table] = parse_markdown_tables("\n".join([
        "Table 2. Comparison on LoL and MIT-Adobe FiveK.",
        "|Method|PSNR|", "|---|---|", "|Ours|30.8|",
    ]))
    chunk = DocumentChunk(
        source_version_id="sv1", chunk_index=0, text=table.to_text(), table_block=table
    )
    rows = extract_table_evidence([chunk]).rows
    [unknown] = table_facts(rows, {"sv2": "WrongSource"})
    [wrong_role] = table_facts(rows, {"sv1": "proposed method"})
    [resolved] = table_facts(rows, {"sv1": "VerifiedModel"})
    assert (unknown.method, unknown.row, unknown.dataset) == (None, "Ours", None)
    assert wrong_role.method is None
    assert (resolved.method, resolved.row) == ("VerifiedModel", "Ours")

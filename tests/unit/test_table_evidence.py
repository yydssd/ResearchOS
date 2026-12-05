from pathlib import Path

from research_os.documents.chunks import chunk_pages
from research_os.documents.html import html_to_pages
from research_os.domain.enums import EvidenceType
from research_os.research.table_evidence import extract_table_evidence, table_facts

FIXTURE = Path(__file__).resolve().parent.parent / "fixtures" / "tables" / "fresh_v3_table.html"
REAL_FIXTURE = (
    Path(__file__).resolve().parent.parent
    / "fixtures"
    / "tables"
    / "fresh_v3_real_table1.html"
)


def _chunks(path: Path = FIXTURE):
    raw = path.read_text(encoding="utf-8")
    return chunk_pages(html_to_pages(raw), "sv-test")


def test_each_row_is_one_evidence_object_with_exact_offsets():
    bundle = extract_table_evidence(_chunks())
    assert len(bundle.evidence) == 2
    assert bundle.unparsed == []

    chunk = next(chunk for chunk in _chunks() if chunk.table_block is not None)
    for evidence in bundle.evidence:
        assert evidence.evidence_type == EvidenceType.TABLE
        assert evidence.table == "Table 1"
        assert evidence.char_start is not None and evidence.char_end is not None
        assert chunk.text[evidence.char_start : evidence.char_end] == evidence.text


def test_facts_keep_table_row_column_unit_marker_and_footnote():
    bundle = extract_table_evidence(_chunks())
    facts = table_facts(bundle.rows)
    assert len(facts) == 4

    fresh_runtime = next(
        fact for fact in facts if fact.row == "FReSH-IR" and fact.column == "Runtime"
    )
    assert fresh_runtime.value == 11.42
    assert fresh_runtime.unit == "ms"
    assert fresh_runtime.table == "Table 1"
    assert fresh_runtime.row_index == 0
    assert fresh_runtime.col_index == 1

    adair_psnr = next(
        fact for fact in facts if fact.row == "AdaIR†" and fact.column == "PSNR-Y"
    )
    assert adair_psnr.value == 31.58
    assert adair_psnr.marker == "†"
    assert adair_psnr.footnote.startswith("Data from [18]")


def test_no_numeric_row_is_reported_as_unparsed_not_as_zero():
    chunks = _chunks()
    table = next(chunk.table_block for chunk in chunks if chunk.table_block is not None)
    table.rows = []
    bundle = extract_table_evidence(chunks)
    assert bundle.evidence == []
    assert bundle.unparsed == ["Table 1"]


def test_real_latexml_shape_splits_cost_and_psnr_ssim():
    bundle = extract_table_evidence(_chunks(REAL_FIXTURE))
    facts = table_facts(bundle.rows)

    fresh_runtime = next(
        fact for fact in facts if fact.row.startswith("FReSH") and fact.column == "Runtime"
    )
    assert fresh_runtime.value == 11.42
    assert fresh_runtime.unit == "ms"
    assert fresh_runtime.method == "FReSH-IR"

    fresh_average = next(
        fact
        for fact in facts
        if fact.row.startswith("FReSH")
        and fact.column == "PSNR-Y"
        and fact.dataset == "Average"
    )
    assert fresh_average.value == 31.11
    assert fresh_average.unit == "dB"

    adair = next(
        fact
        for fact in facts
        if fact.row.startswith("AdaIR")
        and fact.column == "PSNR-Y"
        and fact.dataset == "Average"
    )
    assert adair.value == 31.58
    assert adair.marker == "†"
    assert "[18]" in (adair.footnote or "")


def test_numeric_row_label_is_a_config_index_not_a_method():
    """FReSH-IR Appendix C Table 7 ablates "Channels" and labels rows 48 / 24.
    A pure-number label is a configuration index, not a method called "24";
    the method stays unset and the configuration is preserved in `row`."""
    from research_os.research.table_evidence import TableCellFact, TableRowPayload

    payload = TableRowPayload(
        evidence_id="e1",
        source_version_id="sv-test",
        table="Table 7",
        table_caption="Ablation on channels.",
        row="24",
        row_index=1,
        dataset=None,
        cells=[TableCellFact(column="PSNR", unit="dB", value=28.10, col_index=2)],
    )
    facts = table_facts([payload], method_names={"sv-test": "FReSH-IR"})

    assert facts[0].method is None
    assert facts[0].row == "24"
    assert facts[0].value == 28.10


def test_named_methods_with_digits_are_not_config_indices():
    """'ResNet50' and '3D-UNet' contain digits but are real method names; only a
    pure-number label is treated as a configuration index."""
    from research_os.research.table_evidence import TableCellFact, TableRowPayload

    for label in ("ResNet50", "3D-UNet", "AdaIR†"):
        payload = TableRowPayload(
            evidence_id="e1",
            source_version_id="sv-test",
            table="Table 1",
            table_caption="",
            row=label,
            row_index=0,
            dataset=None,
            cells=[TableCellFact(column="PSNR", unit="dB", value=30.0, col_index=1)],
        )
        facts = table_facts([payload])
        assert facts[0].method == label

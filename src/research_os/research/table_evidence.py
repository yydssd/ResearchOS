"""Turn a parsed table into evidence rows and structured facts.

A table row is the unit of evidence: the row keeps the method, every metric column,
the unit and the footnote marker attached to that row. Splitting by cell would
lose which numbers belong together; splitting by table would lose which number
belongs to which method.
"""

from __future__ import annotations

import hashlib
import math
import re
from dataclasses import dataclass, field

from research_os.domain.enums import EvidenceType
from research_os.domain.models import (
    DocumentChunk,
    Evidence,
    QuantitativeEvidence,
    TableBlock,
    TableRow,
    new_id,
)
from research_os.research.lexicon import DATASETS

# A row labelled "Ours" is the paper's own method, not a method called "Ours".
_SELF_ROW_LABELS = {
    "ours",
    "our",
    "our method",
    "ours (full)",
    "ours full",
    "proposed",
    "proposed method",
    "the proposed method",
}

# A pure-number row label ("24", "48") is a configuration index, not a method
# name: FReSH-IR's Appendix C Table 7 ablates the "Channels" hyperparameter and
# labels its rows 48 / 24. Storing method="24" invents a method called 24; the
# configuration is still carried by `row`, so nothing is lost by leaving the
# method unset. A trailing footnote marker is allowed ("24†").
_CONFIG_INDEX = re.compile(r"^\d+(?:\.\d+)?[†‡*]?$")


_SIGMA_TAG = r"(?:\bsigma\b|\u03c3)"
_SIGMA = re.compile(
    _SIGMA_TAG + r"[\s_]*=[\s_]*(\d+(?:\.\d+)?)(?![\d.]|[\s_]*(?:[/,;\u2013\u2014-]|\b(?:or|and|to)\b)[\s_]*\d)",
    re.I,
)


def identify_noise_sigma(text: str) -> tuple[bool, float | None]:
    """Recognize one explicit sigma, without interpreting ranges or lists."""
    tags = list(re.finditer(_SIGMA_TAG, text, re.I))
    matches = list(_SIGMA.finditer(text))
    if len(tags) != 1 or len(matches) != 1:
        return bool(tags), None
    value = float(matches[0][1])
    return True, value if math.isfinite(value) else None


@dataclass
class TableCellFact:
    column: str
    unit: str | None
    value: float
    col_index: int
    marker: str | None = None
    dataset: str | None = None
    noise_sigma: float | None = None
    train_dataset: str | None = None


@dataclass
class TableRowPayload:
    evidence_id: str
    source_version_id: str
    table: str
    table_caption: str
    row: str
    row_index: int
    dataset: str | None
    cells: list[TableCellFact] = field(default_factory=list)
    marker: str | None = None
    footnote: str | None = None


@dataclass
class TableBundle:
    evidence: list[Evidence] = field(default_factory=list)
    rows: list[TableRowPayload] = field(default_factory=list)
    # Tables that produced no numeric row. A table that parsed to nothing is not
    # the same as a paper with no table, and the memo must be able to say so.
    unparsed: list[str] = field(default_factory=list)
    notes: dict[str, list[str]] = field(default_factory=dict)


_DATASET_NAMES = {name.lower(): name for name in DATASETS}


def _caption_footnote(caption: str, marker: str) -> str | None:
    """Pull the sentence that explains a table-wide marker ("† methods ...")."""
    for sentence in re.split(r"(?<=[.!?])\s+", caption):
        if marker in sentence and any(word in sentence.lower() for word in ("collected", "taken", "reported", "from")):
            return sentence.strip()
    return None


def _dataset(caption: str) -> str | None:
    lowered = caption.lower()
    # Keep this benchmark alias local to table captions. It is not a
    # general-purpose match on the word "FiveK" or on an unlabeled number.
    if re.search(r"\bmit(?:[-\u2013\u2014]|\s+)?adobe\s+fivek\b", lowered):
        # A mixed caption cannot assign one benchmark to the whole grid.
        if re.search(r"\blol\b", lowered) or any(
            re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", lowered)
            for name in _DATASET_NAMES if name != "lol"
        ):
            return None
        return "MIT-Adobe FiveK"
    for name, display in _DATASET_NAMES.items():
        if name in lowered:
            return display
    return None


def _row_fact_cells(table: TableBlock, row: TableRow) -> tuple[list[TableCellFact], str | None]:
    facts: list[TableCellFact] = []
    row_marker = row.marker
    for index, (column, cell) in enumerate(zip(table.columns, row.cells)):
        if cell.value is None and not cell.values:
            continue
        marker = cell.marker or row_marker
        dataset = column.dataset or _DATASET_NAMES.get(column.label.lower())
        tagged, written_sigma = identify_noise_sigma(column.raw)
        explicit_sigma = column.noise_sigma
        noise_sigma = explicit_sigma if explicit_sigma is not None else written_sigma
        train_dataset = (column.train_dataset or "").strip() or None
        if tagged and (written_sigma is None or written_sigma != noise_sigma):
            continue  # A conflicting or ambiguous label cannot turn into qualified evidence.
        if (tagged or explicit_sigma is not None or train_dataset) and not column.dataset:
            continue  # A condition must bind to an explicitly identified test dataset.
        if cell.values:
            # In a result table, a composite "PSNR/SSIM" cell sits under the
            # dataset name itself ("Snow100K", "Average"). That column header
            # is the dataset, not a metric.
            if (
                column.dataset is None
                and column.label not in {"PSNR/SSIM", "PSNR-Y/SSIM"}
                and any(value.label == "PSNR-Y" for value in cell.values)
            ):
                dataset = column.label
            for value in cell.values:
                facts.append(
                    TableCellFact(
                        column=value.label,
                        unit=value.unit,
                        value=value.value,
                        col_index=index + 1,
                        marker=marker,
                        dataset=dataset,
                        noise_sigma=noise_sigma,
                        train_dataset=train_dataset,
                    )
                )
            continue
        facts.append(
            TableCellFact(
                column=column.label,
                unit=column.unit or cell.unit,
                value=cell.value,
                col_index=index + 1,
                marker=marker,
                dataset=dataset,
                noise_sigma=noise_sigma,
                train_dataset=train_dataset,
            )
        )
    return facts, row_marker


def extract_table_evidence(chunks: list[DocumentChunk]) -> TableBundle:
    bundle = TableBundle()
    for chunk in chunks:
        table = chunk.table_block
        if table is None:
            continue
        if not table.rows:
            if table.label not in bundle.unparsed:
                bundle.unparsed.append(table.label)
            bundle.notes.setdefault(table.label, []).extend(table.parse_notes or ["no rows parsed"])
            continue

        produced = 0
        search_from = 0
        for row_index, row in enumerate(table.rows):
            cells, row_marker = _row_fact_cells(table, row)
            if not cells:
                continue
            line = table.row_line(row)
            # Search forward from the previous row: two methods with identical
            # numbers must not both point at the first occurrence.
            start = chunk.text.find(line, search_from)
            if start < 0:
                # The chunk is built from `to_text`, so a miss means the row was
                # edited after the text was rendered. Keep the row but record
                # that its offset is not exact rather than invent one.
                bundle.notes.setdefault(table.label, []).append(
                    f"row {row.label}: not found in chunk text; offsets omitted"
                )
                start, end = None, None
            else:
                end = start + len(line)
                search_from = end
            digest = hashlib.sha256(line.encode("utf-8")).hexdigest()
            evidence = Evidence(
                id=new_id("e"),
                source_version_id=chunk.source_version_id,
                evidence_type=EvidenceType.TABLE,
                text=line,
                section=chunk.section or table.section,
                page_index=chunk.page_index,
                page_label=chunk.page_label,
                table=table.label,
                chunk_id=chunk.id,
                char_start=start,
                char_end=end,
                content_hash=digest,
            )
            bundle.evidence.append(evidence)
            produced += 1
            marker = row_marker or next((cell.marker for cell in cells if cell.marker), None)
            bundle.rows.append(
                TableRowPayload(
                    evidence_id=evidence.id,
                    source_version_id=chunk.source_version_id,
                    table=table.label,
                    table_caption=table.caption,
                    row=row.label,
                    row_index=row_index,
                    dataset=_dataset(table.caption),
                    cells=cells,
                    marker=marker,
                    footnote=(
                        table.footnotes.get(marker)
                        or (_caption_footnote(table.caption, marker) if marker else None)
                    ),
                )
            )
        if produced == 0:
            if table.label not in bundle.unparsed:
                bundle.unparsed.append(table.label)
            bundle.notes.setdefault(table.label, []).extend(table.parse_notes or ["no numeric row"])
    return bundle


def table_facts(
    payloads: list[TableRowPayload],
    method_names: dict[str, str] | None = None,
) -> list[QuantitativeEvidence]:
    """Structured facts for every numeric cell, keeping row/column identity."""
    names = method_names or {}
    facts: list[QuantitativeEvidence] = []
    for payload in payloads:
        method = payload.row
        # "FReSH-IR (Ours)" is the same method as the profile's "FReSH-IR".
        # Strip the suffix even when no profile resolved, so the row still names
        # a method rather than a parenthetical.
        method = re.sub(r"\s*\(ours?\)\s*", "", method, flags=re.IGNORECASE).strip()
        method = re.sub(r"\s*\[\d+(?:\s*,\s*\d+)*\]\s*$", "", method)
        if method.strip().lower() in _SELF_ROW_LABELS:
            # Without a source-scoped profile, keep "Ours" in the original
            # row for provenance but do not publish it as a canonical method.
            method = names.get(payload.source_version_id)
            if method and method.strip().lower() in _SELF_ROW_LABELS:
                method = None
        if method and _CONFIG_INDEX.match(method):
            # A configuration index is not a method name; keep it in `row` only.
            method = None
        for seq, cell in enumerate(payload.cells):
            facts.append(
                QuantitativeEvidence(
                    evidence_id=payload.evidence_id,
                    seq=seq,
                    dataset=cell.dataset or payload.dataset,
                    metric=cell.column,
                    method=method,
                    value=cell.value,
                    unit=cell.unit,
                    noise_sigma=cell.noise_sigma,
                    train_dataset=cell.train_dataset,
                    table=payload.table,
                    row=payload.row,
                    column=cell.column,
                    row_index=payload.row_index,
                    col_index=cell.col_index,
                    marker=cell.marker,
                    footnote=payload.footnote,
                )
            )
    return facts

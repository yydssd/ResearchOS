"""Conservative PDF table rows from PyMuPDF4LLM's markdown rendering.

PyMuPDF's plain-text page gives a table as a wall of numbers: the header
``PSNR ... σ=25`` becomes ``psnr=25.0`` and a row of values becomes a prose
"claim". `pymupdf4llm` renders the same table as a pipe grid, which is enough to
recover *some* rows without inventing a layout parser from glyph coordinates.

The contract here is deliberately narrow: emit a row only when the header names
one metric per column, the data row has exactly that many cells, and each cell
holds one number (or one ``PSNR/SSIM`` pair). A table that merges two methods
into one row, transposes methods into columns, or uses a multi-row ragged header
is returned with no rows and a parse note. A missing row is recoverable; a row
with the wrong dataset is a false fact that survives every later check.
"""

from __future__ import annotations

import contextlib
import io
import math
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from research_os.domain.models import TableBlock, TableCell, TableColumn, TableRow, TableValue
from research_os.research.lexicon import DATASETS

# Display names seen in restoration tables that the shared lexicon does not yet
# carry. Kept local: widening the lexicon changes claim identity across the whole
# project, while a table header is a narrower, observable context.
_EXTRA_DATASETS = {
    "bsd68",
    "cbsd68",
    "kodak24",
    "mcmaster",
    "realblur-r",
    "realblur-j",
    "spad",
    "rain100h",
    "o-haze",
    "lol-v2-real",
    "cdd-11",
    "set12",
    "urban100",
}
_DATASET_NAMES = {name.lower(): name for name in (*DATASETS, *_EXTRA_DATASETS)}
# Canonical display casing for names whose header is all lower case.
_DATASET_DISPLAY = {
    "bsd68": "BSD68",
    "cbsd68": "CBSD68",
    "kodak24": "Kodak24",
    "mcmaster": "McMaster",
    "realblur-r": "RealBlur-R",
    "realblur-j": "RealBlur-J",
    "spad": "SPAD",
    "rain100h": "Rain100H",
    "o-haze": "O-HAZE",
    "lol-v2-real": "LOL-v2-real",
    "cdd-11": "CDD-11",
    "set12": "Set12",
    "urban100": "Urban100",
}

_METRICS = {
    "psnr": "PSNR",
    "psnr-y": "PSNR-Y",
    "ssim": "SSIM",
    "lpips": "LPIPS",
    "fid": "FID",
    "time": "Time",
    "runtime": "Time",
    "params": "Params",
    "param": "Params",
    "parameters": "Params",
    "memory": "Memory",
    "flops": "FLOPs",
    "gmacs": "GMACs",
    "madds": "MADDs",
}
_COMPOSITE = re.compile(r"^\s*(PSNR(?:-Y)?)\s*/\s*(SSIM)\s*$", re.IGNORECASE)
_METRIC_TOKEN = re.compile(
    r"\b(PSNR(?:-Y)?|SSIM|LPIPS|FID|Time|Runtime|Params?|Parameters?|Memory|FLOPs|GMACs|MADDs)\b",
    re.IGNORECASE,
)
_CAPTION = re.compile(
    r"^(?:table|tab\.?)\s+([0-9]+[A-Za-z]?|[IVX]+)(?:\s*[:.]\s*(.*))?$",
    re.IGNORECASE,
)
_NUMBER = re.compile(
    r"([+\-\u2212]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)(?:[eE][+\-\u2212]?[0-9]+)?)"
    r"\s*(dB|ms|s|seconds?|MB|GB|M|G|%)?",
    re.IGNORECASE,
)
_METHOD_MARKER = re.compile(r"^\s*([†‡*∗])\s*|\s*([†‡*∗])\s*$")
_CONDITION = re.compile(r"_?\s*[σ𝜎]\s*_?\s*=\s*_?\s*([0-9.]+)", re.IGNORECASE)


@dataclass
class PdfTable:
    page_index: int
    page_label: str
    table: TableBlock


def extract_pdf_tables(path: str | Path) -> list[PdfTable]:
    """Every captioned table pymupdf4llm can render, with conservative rows.

    Returns an empty list when the optional renderer is unavailable or the PDF
    cannot be opened. The caller keeps the plain-text page, so a failed table
    extraction does not erase the source: it stays as quarantined table text.

    Cache by file identity, not just the resolved path: a file may be replaced
    without renaming, while the plain-text pass already reads the new version.
    """
    pdf = Path(path).resolve()
    try:
        stat = pdf.stat()
    except OSError:
        return []
    stamp = (stat.st_mtime_ns, stat.st_ctime_ns, stat.st_size, stat.st_ino)
    return list(_extract_pdf_tables_cached(str(pdf), stamp))


@lru_cache(maxsize=64)
def _extract_pdf_tables_cached(path: str, _stamp: tuple[int, int, int, int]) -> tuple[PdfTable, ...]:
    try:
        import pymupdf4llm
    except Exception:  # noqa: BLE001 - optional dependency
        return ()
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            chunks = pymupdf4llm.to_markdown(path, page_chunks=True)
    except Exception:  # noqa: BLE001 - a table pass must not fail the document
        return ()
    if not isinstance(chunks, list):
        return ()

    tables: list[PdfTable] = []
    for chunk in chunks:
        if not isinstance(chunk, dict):
            continue
        metadata = chunk.get("metadata") or {}
        page_number = metadata.get("page_number")
        text = chunk.get("text") or ""
        if not isinstance(page_number, int) or not text:
            continue
        page_index = page_number - 1
        tables.extend(
            PdfTable(
                page_index=page_index,
                page_label=f"p.{page_number}",
                table=table,
            )
            for table in parse_markdown_tables(text)
        )
    return tuple(tables)


def parse_markdown_tables(text: str) -> list[TableBlock]:
    """Parse the pipe tables in one page's markdown into TableBlocks."""
    lines = text.splitlines()
    blocks: list[tuple[int, int]] = []
    index = 0
    while index < len(lines) - 1:
        if _is_pipe_row(lines[index]) and _is_separator(lines[index + 1]):
            end = index + 2
            while end < len(lines) and _is_pipe_row(lines[end]):
                if not _is_separator(lines[end]):
                    end += 1
                else:
                    break
            blocks.append((index, end))
            index = end
        else:
            index += 1

    tables: list[TableBlock] = []
    captions = _bind_captions(lines, blocks)
    for (start, end), (label, caption) in captions.items():
        table = _parse_block(lines, start, end, label, caption)
        if table is not None:
            tables.append(table)
    return tables


def _parse_block(
    lines: list[str], start: int, end: int, label: str, caption: str
) -> TableBlock | None:
    header = _cells(lines[start])
    body = [_cells(line) for line in lines[start + 2 : end]]
    if not header or not body:
        return None

    table = TableBlock(label=label, caption=caption)
    for sentence in re.split(r"(?<=[.!?])\s+", caption):
        note = re.match(r"^_?([†‡*∗])_?\s+(?:denotes?|indicates?|marks?|means?)\b", sentence, re.I)
        if note:
            table.footnotes[note.group(1)] = sentence.replace("_", "").strip()
    if not caption:
        table.parse_notes.append("no caption")
    if not any(_canonical_metric(cell) or _COMPOSITE.match(_clean(cell)) for cell in header):
        # A second header row can carry the metrics (SIDD/DND above PSNR/SSIM).
        if not body or not _looks_like_subheader(body[0]):
            return None

    headers = [header]
    data = body
    if _looks_like_subheader(body[0]):
        headers.append(body[0])
        data = body[1:]

    label_index = _label_index(headers)
    if label_index is None:
        # A missing method header is common: the first header cell spans the
        # first dataset group, while data rows still begin with the method.
        # Insert the implicit method column before deciding the table is bad.
        first = _clean(headers[0][0]) if headers[0] else ""
        if first and (_dataset(first) or _canonical_metric(first) or _CONDITION.search(first)):
            headers = [[""] + row for row in headers]
            label_index = 0
        elif first:
            label_index = 0
        elif len(headers) == 1 and _unnamed_efficiency_row_label(headers[0], data):
            label_index = 0
    if label_index is None:
        table.parse_notes.append("no method/algorithm column; table skipped")
        return table
    columns = _build_columns(headers, label_index, caption)
    if not columns:
        table.parse_notes.append("header does not name one metric per column; table skipped")
        return table
    table.columns = columns

    for cells in data:
        row = _parse_row(cells, label_index, columns, caption)
        if row is not None:
            table.rows.append(row)
    if not table.rows:
        table.parse_notes.append("no row had exactly one method and one value per column")
    return table


def _bind_captions(
    lines: list[str], blocks: list[tuple[int, int]]
) -> dict[tuple[int, int], tuple[str, str]]:
    # A caption may sit on either side, but never borrow it across another grid.
    # Require a unique nearest grid and a unique nearest caption for that grid.
    candidates: dict[tuple[int, int], list[tuple[int, tuple[str, str]]]] = {}
    for index, line in enumerate(lines):
        caption = _caption_line(line)
        if not caption:
            continue
        nearby: list[tuple[int, tuple[int, int]]] = []
        for n, (start, end) in enumerate(blocks):
            lower = blocks[n - 1][1] if n else 0
            upper = blocks[n + 1][0] if n + 1 < len(blocks) else len(lines)
            if max(lower, start - 5) <= index < start:
                nearby.append((start - index, (start, end)))
            elif end <= index < min(upper, end + 6):
                nearby.append((index - end + 1, (start, end)))
        if nearby:
            distance = min(d for d, _ in nearby)
            nearest = [block for d, block in nearby if d == distance]
            if len(nearest) == 1:
                candidates.setdefault(nearest[0], []).append((distance, caption))
    bound = {}
    for block, options in candidates.items():
        shortest = min(d for d, _ in options)
        nearest = [caption for d, caption in options if d == shortest]
        if len(nearest) == 1:
            bound[block] = nearest[0]
    return bound


def _caption_line(line: str) -> tuple[str, str] | None:
    clean = _clean(line).strip("*# ")
    match = _CAPTION.match(clean)
    if not match:
        return None
    number, rest = match.group(1), (match.group(2) or "").strip()
    return f"Table {number}", rest


def _label_index(headers: list[list[str]]) -> int | None:
    for row in headers:
        for index, cell in enumerate(row):
            text = _clean(cell).lower().strip(" .:")
            if text in {"method", "methods", "model", "models", "algorithm", "algorithms"}:
                return index
    return None


def _unnamed_efficiency_row_label(header: list[str], rows: list[list[str]]) -> bool:
    """An empty corner is a row-label slot only for an explicit efficiency grid.

    The metric columns must all be named, including parameter count and PSNR.
    Requiring non-metric, non-numeric row labels and exact widths prevents
    transposed metric tables and layout grids from being treated as methods.
    """
    metrics = {_canonical_metric(cell) for cell in header[1:]}
    return (
        "Params" in metrics
        and bool(metrics & {"PSNR", "PSNR-Y"})
        and None not in metrics
        and bool(rows)
        and all(
            len(row) == len(header)
            and bool(label := _method(row[0]))
            and _canonical_metric(label) is None
            and _number(label) is None
            for row in rows
        )
    )


def _looks_like_subheader(cells: list[str]) -> bool:
    non_empty = [_clean(cell) for cell in cells if _clean(cell)]
    if len(non_empty) < 2:
        return False
    if any(re.search(r"\d+\.\d+", cell) for cell in non_empty):
        return False
    return sum(1 for cell in non_empty if _canonical_metric(cell) or _COMPOSITE.match(cell)) >= 2


def _build_columns(headers: list[list[str]], label_index: int, caption: str) -> list[TableColumn]:
    if len(headers) >= 2:
        return _two_level_columns(headers[0], headers[1], label_index)
    direct = _single_level_columns(headers[0], label_index, caption)
    if direct:
        return direct
    return _nested_columns(headers[0], label_index)


def _two_level_columns(group_row: list[str], metric_row: list[str], label_index: int) -> list[TableColumn]:
    width = max(len(group_row), len(metric_row))
    groups = _spans(group_row, label_index, width)
    columns: list[TableColumn] = []
    previous_dataset: str | None = None
    for index in range(label_index + 1, width):
        metric_raw = metric_row[index] if index < len(metric_row) else ""
        metric = _canonical_metric(metric_raw)
        if metric is None:
            metric = _canonical_metric(group_row[index]) if index < len(group_row) else None
        if metric is None:
            return []
        raw = metric_raw or (group_row[index] if index < len(group_row) else metric)
        if index in groups:
            previous_dataset = groups[index]
        elif index < len(group_row) and _clean(group_row[index]):
            # An explicit but unrecognized heading is not a continuation of
            # the previous dataset. Do not emit potentially misbound facts.
            return []
        dataset = previous_dataset
        columns.append(
            TableColumn(
                label=metric,
                unit=_unit(metric_raw or ""),
                raw=_clean(raw),
                dataset=dataset,
            )
        )
    return columns


def _single_level_columns(header: list[str], label_index: int, caption: str) -> list[TableColumn]:
    # A caption can supply the metric when every column is a dataset name, e.g.
    # "PSNR/SSIM on House/Barbara/..." with one composite value per dataset.
    caption_metric = _caption_metric(caption)
    columns: list[TableColumn] = []
    for index in range(label_index + 1, len(header)):
        raw = _clean(header[index])
        if not raw:
            continue
        metric = _canonical_metric(raw)
        if metric is None and caption_metric and _looks_like_benchmark(raw):
            metric = caption_metric
            columns.append(
                TableColumn(
                    label=metric,
                    unit=None,
                    raw=raw,
                    dataset=_DATASET_DISPLAY.get(raw.lower(), raw),
                )
            )
            continue
        if metric is None:
            return []
        columns.append(TableColumn(label=metric, unit=_unit(raw), raw=raw, dataset=None))
    return columns


def _nested_columns(header: list[str], label_index: int) -> list[TableColumn]:
    """Expand a dataset/condition/metric header into one column per value.

    FReSH-ClusIR's Table 3 puts ``Kodak24 | σ=15 | PSNR | σ=25 | σ=50`` over
    three PSNR columns and ``SOTS | PSNR/SSIM`` over two. Treating each header
    cell as a column would invent seven metrics; expanding the group keeps the
    dataset and the three noise levels attached to the right values.
    """
    tokens = [_clean(cell) for cell in header[label_index + 1 :]]
    if not tokens or not any(_canonical_metric(token) or _COMPOSITE.match(token) for token in tokens):
        return []

    columns: list[TableColumn] = []
    dataset: str | None = None
    conditions: list[str] = []
    metric: str | None = None

    def flush() -> None:
        nonlocal metric
        if dataset is None or metric is None:
            metric = None
            return
        if metric in {"PSNR/SSIM", "PSNR-Y/SSIM"}:
            columns.append(TableColumn(label=metric, raw=f"{dataset} {metric}", dataset=dataset))
        elif conditions:
            for condition in conditions:
                columns.append(
                    TableColumn(
                        label=metric,
                        raw=f"{dataset} {condition} {metric}",
                        dataset=dataset,
                    )
                )
        else:
            columns.append(TableColumn(label=metric, raw=f"{dataset} {metric}", dataset=dataset))
        metric = None

    for token in tokens:
        if not token:
            continue
        found_dataset = _dataset(token)
        if found_dataset:
            flush()
            dataset = found_dataset
            conditions = []
            continue
        condition = _CONDITION.search(token)
        if condition and dataset:
            conditions.append(f"σ={condition.group(1)}")
        found_metric = _canonical_metric(token)
        if found_metric:
            metric = found_metric
            if metric in {"PSNR/SSIM", "PSNR-Y/SSIM"}:
                flush()
            continue
        if condition:
            continue
        # A stray word inside a spanning header ("Bold ...") is not a column.
        if dataset is None:
            return []
    flush()
    return columns


def _spans(group_row: list[str], label_index: int, width: int) -> dict[int, str]:
    """Map each metric column to the dataset named by a spanning header.

    PyMuPDF4LLM splits a merged cell into its glyph groups ("SI" + "DD" for
    SIDD). Merge adjacent fragments only when the concatenation is a known
    dataset; otherwise each non-empty cell stands for its own column group.
    """
    spans: dict[int, str] = {}
    index = label_index + 1
    while index < width:
        fragment = _clean(group_row[index]) if index < len(group_row) else ""
        if not fragment or _canonical_metric(fragment) or _COMPOSITE.match(fragment):
            index += 1
            continue
        best: tuple[int, str] | None = None
        joined = ""
        for end in range(index, width):
            part = _clean(group_row[end]) if end < len(group_row) else ""
            if not part:
                break
            joined += part.replace(" ", "")
            candidate = _dataset(joined)
            if candidate:
                best = (end, candidate)
                break
        if best is None:
            index += 1
            continue
        end, name = best
        for column in range(index, end + 1):
            spans[column] = name
        index = end + 1
    return spans


def _parse_row(
    cells: list[str],
    label_index: int,
    columns: list[TableColumn],
    caption: str,
) -> TableRow | None:
    if len(cells) <= label_index:
        return None
    raw_method = cells[label_index]
    clean_method = _clean(raw_method).replace("_", " ")
    match = _METHOD_MARKER.search(clean_method)
    marker = (match.group(1) or match.group(2)) if match else None
    method = _method(raw_method)
    if not method or _canonical_metric(method):
        return None
    values = cells[label_index + 1 :]
    while values and not _clean(values[-1]):
        values.pop()
    if len(values) != len(columns):
        return None

    row_cells: list[TableCell] = []
    for column, raw in zip(columns, values):
        cell = _parse_cell(raw, column)
        if cell is None:
            return None
        row_cells.append(cell)
    return TableRow(label=method, cells=row_cells, marker=marker)


def _parse_cell(raw: str, column: TableColumn) -> TableCell | None:
    text = _clean(raw)
    if not text or text in {"-", "–", "—", "N/A", "n/a"}:
        return TableCell(text=text, value=None)
    if "±" in text or "↑" in raw or "↓" in raw:
        return None
    if column.label in {"PSNR/SSIM", "PSNR-Y/SSIM"}:
        parts = [part.strip() for part in text.split("/")]
        if len(parts) != 2:
            return None
        first, second = _number(parts[0]), _number(parts[1])
        if first is None or second is None:
            return None
        value, unit = first
        metric = column.label.split("/")[0]
        return TableCell(
            text=text,
            value=value,
            unit=unit,
            values=[
                TableValue(label=metric, value=value, unit=unit),
                TableValue(label="SSIM", value=second[0], unit=second[1]),
            ],
        )

    parsed = _number(text)
    if parsed is None:
        return None
    value, unit = parsed
    return TableCell(text=text, value=value, unit=unit)


def _number(text: str) -> tuple[float, str | None] | None:
    match = _NUMBER.fullmatch(text.strip().strip("_").strip())
    if not match:
        return None
    value = float(match.group(1).replace("\u2212", "-"))
    if not math.isfinite(value):
        return None
    return value, _unit(match.group(2) or "")


def _method(raw: str) -> str:
    text = _clean(raw).replace("_", " ")
    text = _METHOD_MARKER.sub("", text)
    text = re.sub(r"\s*\[\d+(?:\s*,\s*\d+)*\]\s*", " ", text)
    return " ".join(text.split()).strip(" .")


def _clean(text: str) -> str:
    text = re.sub(r"<br\s*/?>", " ", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", " ", text)
    text = text.replace("**", "").replace("__", "")
    text = re.sub(r"[\u2191\u2193\u2190\u2192]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def _cells(line: str) -> list[str]:
    text = line.strip()
    if text.startswith("|"):
        text = text[1:]
    if text.endswith("|"):
        text = text[:-1]
    return [cell.strip() for cell in text.split("|")]


def _is_pipe_row(line: str) -> bool:
    return line.strip().startswith("|") and line.count("|") >= 2


def _is_separator(line: str) -> bool:
    cells = _cells(line)
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", cell.strip()) for cell in cells)


def _canonical_metric(raw: str) -> str | None:
    text = _clean(raw)
    if not text:
        return None
    composite = _COMPOSITE.match(text)
    if composite:
        return f"{composite.group(1).upper()}/SSIM"
    token = _METRIC_TOKEN.search(text)
    if not token:
        return None
    key = token.group(1).lower().replace(" ", "")
    return _METRICS.get(key)


def _caption_metric(caption: str) -> str | None:
    lowered = caption.lower()
    if "psnr" in lowered:
        metric = "PSNR-Y" if "psnr-y" in lowered else "PSNR"
        return f"{metric}/SSIM" if "ssim" in lowered else metric
    if "ssim" in lowered:
        return "SSIM"
    return None


def _unit(raw: str) -> str | None:
    text = raw.lower()
    if "db" in text:
        return "dB"
    if "%" in text:
        return "%"
    if "ms" in text:
        return "ms"
    if re.search(r"\bs\b|second", text):
        return "s"
    if re.search(r"\bmb\b", text):
        return "MB"
    if re.search(r"\bgb\b", text):
        return "GB"
    if re.search(r"\bm\b", text):
        return "M"
    if re.search(r"\bg\b", text):
        return "G"
    return None


def _dataset(raw: str) -> str | None:
    key = re.sub(r"\[\d+(?:\s*,\s*\d+)*\]", "", raw).replace(" ", "").lower()
    if not key:
        return None
    if key in _DATASET_NAMES:
        return _DATASET_DISPLAY.get(key, _DATASET_NAMES[key])
    return None


def _looks_like_benchmark(raw: str) -> bool:
    text = _clean(raw).lower()
    return bool(text) and not _canonical_metric(text) and not _CONDITION.search(text) and len(text) <= 30

"""Conservative PDF table rows from PyMuPDF4LLM's markdown rendering.

PyMuPDF's plain-text page gives a table as a wall of numbers: the header
``PSNR ... σ=25`` becomes ``psnr=25.0`` and a row of values becomes a prose
"claim". `pymupdf4llm` renders the same table as a pipe grid, which is enough to
recover *some* rows without inventing a layout parser from glyph coordinates.

The contract here is deliberately narrow: emit a row only when the header names
one metric per column, the data row has exactly that many cells, and each cell
holds one number (or one ``PSNR/SSIM`` pair). A table that merges two methods
into one row or uses a multi-row ragged header
is returned with no rows and a parse note. An explicit methods-in-columns grid
is normalized only when the dimensions and metric labels are unambiguous. A missing row is recoverable; a row
with the wrong dataset is a false fact that survives every later check.
"""

from __future__ import annotations

import contextlib
import io
import math
import re
from collections import Counter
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
_UNIT_QUALIFIED_METRIC = r"(?:PSNR(?:-Y)?\s*\(\s*dB\s*\)|SSIM\s*\(\s*%\s*\))"
_UNIT_QUALIFIED_PAIR = re.compile(rf"(?<![\w/])({_UNIT_QUALIFIED_METRIC})\s*/\s*({_UNIT_QUALIFIED_METRIC})(?!\s*/)", re.I)
_SCALAR_TOKEN = r"[+\-−]?(?:\d+(?:\.\d+)?|\.\d+)(?:dB|%)?"
_PAIR_PART = r"(?:[+\-−]?(?:\d+(?:[.,]\d+)?|\.\d+)(?:dB|%)?|[-–—])?"
_PAIR_TOKEN = re.compile(rf"{_PAIR_PART}/{_PAIR_PART}", re.I)
_METRIC_TOKEN = re.compile(
    r"\b(PSNR(?:-Y)?|SSIM|LPIPS|FID|Time|Runtime|Params?|Parameters?|Memory|FLOPs|GMACs|MADDs)\b",
    re.IGNORECASE,
)
_CAPTION = re.compile(
    r"^(?:table|tab\.?)\s+([0-9]+[A-Za-z]?|[IVX]+)(?:\s*[:.]\s*(.*))?$",
    re.IGNORECASE,
)
_REPORTS_SINGLE_METRIC = r"(?:average\s+)?(PSNR(?:-Y)?|SSIM)\s*(?:\(\s*(dB)\s*\))?\s+(?:results?|scores?|values?)\b"
_UNPUNCTUATED_METRIC_CAPTION = re.compile(
    rf"^(?:table|tab\.?)\s+(\d+[A-Za-z]?|[IVX]+)\s+((?={_REPORTS_SINGLE_METRIC}).+)$", re.I,
)
_FIGURE_CAPTION = re.compile(r"^(?:fig(?:ure)?\.?)\s+(?:\d+[A-Za-z]?|[IVX]+)\s*[:.]", re.I)
_NUMBER = re.compile(
    r"([+\-\u2212]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)(?:[eE][+\-\u2212]?[0-9]+)?)"
    r"\s*(dB|ms|s|seconds?|MB|GB|M|G|%)?",
    re.IGNORECASE,
)
_METHOD_MARKER = re.compile(r"^\s*([†‡*∗])\s*|\s*([†‡*∗])\s*$")
_INLINE_METHOD_MARKER = re.compile(r"(?<=[A-Za-z0-9)])([†‡*∗])(?=\s|$)")
_CONDITION = re.compile(r"_?\s*(?:[σ𝜎]|\bsigma)\s*_?\s*=\s*_?\s*([0-9.]+)", re.IGNORECASE)


@dataclass
class PdfTable:
    page_index: int
    page_label: str
    table: TableBlock


@dataclass(frozen=True)
class _GeometryCaption:
    y: float
    left: float
    center: float
    label: str
    text: str
    standalone: bool
    end_y: float | None = None

    def matches_region(self, method_left: float, grid_right: float) -> bool:
        return abs(self.left - method_left) <= 25 or (
            self.standalone and abs(self.center - (method_left + grid_right) / 2) <= 25
        )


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
    return tuple(_geometry_fallback(path, tables))

def _geometry_captions(lines: list[tuple[float, list[tuple]]]) -> list[_GeometryCaption]:
    # A physical baseline can contain text from multiple page columns.
    segments = []
    for y, line in lines:
        group = []
        right = -math.inf
        for word in line:
            if word[0] - right > 35 and group:
                segments.append((y, group[0][0], right, " ".join(w[3] for w in group)))
                group = []
                right = -math.inf
            group.append(word)
            right = max(right, 2 * word[1] - word[0])
        if group:
            segments.append((y, group[0][0], right, " ".join(w[3] for w in group)))

    captions = []
    for i, (y, left, right, text) in enumerate(segments):
        parsed = _caption_line(text)
        if not parsed:
            continue
        label, caption = parsed
        standalone = not caption
        if standalone:
            following = []
            for yy, ll, rr, line in segments[i + 1:]:
                if yy - y > 25 or (following and yy > following[0][0]):
                    break
                if yy > y and ll <= right + 15 and rr >= left - 15:
                    following.append((yy, line))
            if len(following) == 1 and not (_caption_line(following[0][1]) or _FIGURE_CAPTION.match(following[0][1])):
                caption = following[0][1]
        # Every recognized caption is a boundary, even without recoverable metrics.
        captions.append(_GeometryCaption(y, left, (left + right) / 2, label, caption, standalone))
    return captions


def _geometry_native_captions(
    lines: list[tuple[float, list[tuple]]], page,
) -> list[_GeometryCaption]:
    captions = _geometry_captions(lines)
    if page is None:
        return captions
    blocks = getattr(page, "get_text", lambda _: [])("blocks")
    if not isinstance(blocks, list):
        return captions
    for left, top, right, bottom, text, _, kind in blocks:
        parts = text.splitlines()
        if kind != 0 or not parts:
            continue
        parsed = _caption_line(parts[0])
        if not parsed and (unpunctuated := _UNPUNCTUATED_METRIC_CAPTION.match(_clean(parts[0]))):
            parsed = f"Table {unpunctuated[1]}", unpunctuated[2]
        if not parsed or not (parsed[1] or len(parts) > 1) or any(
            _caption_line(part) or _FIGURE_CAPTION.match(part.strip()) for part in parts[1:]
        ):
            continue
        label, caption = parsed
        ys = [y for y, line in lines if top <= y <= bottom
              and any(left - 1 <= w[0] and _word_right(w) <= right + 1 for w in line)]
        if not ys:
            continue
        captions = [c for c in captions if not (c.label == label and abs(c.y - ys[0]) <= 2.1
                                                and (abs(c.left - left) <= 3 or c.standalone and left <= c.left <= right))]
        captions.append(_GeometryCaption(ys[0], left, (left + right) / 2, label,
                                         " ".join([caption, *parts[1:]]).strip(), False, ys[-1]))
    return sorted(captions, key=lambda c: (c.y, c.left))


def _geometry_lines(words: list[tuple]) -> list[tuple[float, list[tuple]]]:
    positioned = sorted(
        ((float(x0), (float(x0) + float(x1)) / 2, (float(y0) + float(y1)) / 2, str(t))
         for x0, y0, x1, y1, t, *_ in words if t),
        key=lambda w: w[2],
    )
    lines: list[tuple[float, list[tuple]]] = []
    for word in positioned:
        if not lines or word[2] - lines[-1][0] > 2.1:
            lines.append((word[2], []))
        lines[-1][1].append(word)
    for _, line in lines:
        line.sort(key=lambda w: w[0])
    return lines


def _geometry_tables(words: list[tuple]) -> list[TableBlock]:
    """Recover captioned benchmark grids with alternating PSNR/SSIM columns.

    Read the PDF text coordinates, not the renderer's split/merged cells.
    Unrecognized headers still occupy their physical slots. Never shift a
    number over an unknown column or assign a benchmark by elimination.
    """
    lines = _geometry_lines(words)
    captions = _geometry_captions(lines)
    output: list[TableBlock] = []
    for title in captions:
        if not re.search(r"\b(results?|comparison|evaluation|performance|benchmark)\b", title.text, re.I):
            continue
        if sum(other.label == title.label for other in captions) != 1:
            continue
        band = [(y, ln) for y, ln in lines if y > title.y]
        candidates = []
        for i, (y, ln) in enumerate(band):
            if y - title.y > 75:
                break
            metrics = [(w, metric) for w in ln if (metric := _canonical_metric(w[3]))]
            if len(metrics) < 4:
                continue
            hdr = [w for yy, ln2 in band[:i + 1] if y - yy <= 18 for w in ln2]
            methods = sorted(w for w in hdr if w[3].casefold() in {"method", "methods", "model"})
            for m, method in enumerate(methods):
                region_end = methods[m + 1][0] if m + 1 < len(methods) else math.inf
                physical = []
                for word, metric in metrics:
                    if not method[1] + 12 < word[1] < region_end:
                        continue
                    if physical and word[1] - physical[-1][0][1] > 64:
                        break
                    physical.append((word, metric))
                target_slots = [k for k, (_, metric) in enumerate(physical) if metric in ("PSNR", "SSIM")]
                target_metrics = [physical[k][1] for k in target_slots]
                if not 4 <= len(target_slots) <= 24 or target_metrics != ["PSNR", "SSIM"] * (len(target_slots) // 2):
                    continue
                xs = [physical[k][0][1] for k in target_slots]
                gaps = [b - a for a, b in zip(xs, xs[1:])]
                if min(gaps) < 11 or max(gaps) > 64 or max(gaps) > 2.2 * min(gaps):
                    continue
                if any(2 * a[1] - a[0] > b[0] for (a, _), (b, _) in zip(physical, physical[1:])):
                    continue
                grid_right = xs[-1] + gaps[-1] / 2
                if any(xs[0] - gaps[0] / 2 < w[1] < min(grid_right, region_end)
                       and not _canonical_metric(w[3]) and _clean(w[3]).strip(" ()").casefold() not in {"", "db"}
                       for w in ln):
                    continue  # An unrecognized header inside the grid can own a numeric slot.
                if not title.matches_region(method[0], grid_right):
                    continue
                boundaries = [other.y for other in captions if other is not title
                              and other.y >= title.y and other.matches_region(method[0], grid_right)]
                stop = min(boundaries, default=math.inf)
                if y >= stop:
                    continue
                supported = []
                for j in range(0, len(xs), 2):
                    left = (xs[j-1]+xs[j])/2 if j else xs[0]-gaps[0]/2
                    right = (xs[j+1]+xs[j+2])/2 if j+2 < len(xs) else grid_right
                    header_lines = [[w[3] for w in ln2 if left < w[1] < right]
                                    for yy, ln2 in band[:i] if 3 <= y-yy <= 25]
                    if any(_CONDITION.search(" ".join(tokens)) for tokens in header_lines):
                        supported.append(None)
                        continue
                    labels = {_dataset(token) or _GEOMETRY_DATASETS.get(token.casefold())
                              for tokens in header_lines for token in tokens}
                    labels.discard(None)
                    supported.append(next(iter(labels)) if len(labels) == 1 else None)
                # Conditional repeats cannot be represented as distinct dataset cells.
                valid = [d if d and supported.count(d) == 1 else None for d in supported]
                if sum(d is not None for d in valid) >= 2:
                    metadata = [w[1] for w in hdr if method[0] < w[1] < physical[0][0][1] - 12
                                and w[3].casefold() in {"venue", "year"}]
                    candidates.append((i, xs, gaps, method, valid, metadata, physical, target_slots, stop, region_end))
        if len(candidates) != 1:
            continue
        i, xs, gaps, method, valid, metadata, physical, target_slots, stop, region_end = candidates[0]
        if len(metadata) > 1:
            continue
        chosen = [(2 * pair + offset, TableColumn(label=metric, dataset=ds, raw=f"{ds} {metric}"))
                  for pair, ds in enumerate(valid) if ds
                  for offset, metric in enumerate(("PSNR", "SSIM"))]
        table = TableBlock(label=title.label, caption=title.text, columns=[c for _, c in chosen],
                           footnotes=_caption_footnotes(title.text))
        last = band[i][0]
        leftmost = max(0.0, method[0] - 25)
        centers = [w[1] for w, _ in physical]
        method_end = (method[1] + metadata[0])/2 if metadata else centers[0]-gaps[0]*0.55
        first = centers[0] - (centers[1] - centers[0]) / 2
        limit = min(region_end, centers[-1] + (centers[-1] - centers[-2]) / 2)

        for yy, ln in band[i+1:]:
            if yy >= stop:
                break
            ln = [w for w in ln if leftmost <= w[0] and w[1] < limit]
            if not ln:
                continue  # A line from the other page column.
            if yy-last > 27:
                break
            slots: list[list[str]] = [[] for _ in centers]
            centered_dashes: list[float] = []
            unassigned_number = False
            for word in ln:
                x = word[1]
                if not first < x < limit:
                    continue
                k = min(range(len(centers)), key=lambda j: abs(centers[j]-x))
                adjacent = [j for j in (k - 1, k + 1) if 0 <= j < len(centers)]
                local = min(abs(centers[k] - centers[j]) for j in adjacent)
                # A word crossing the boundary of an unexported metric is ambiguous.
                crosses_other_metric = any(
                    (k in target_slots) != (j in target_slots)
                    and word[0] < (centers[k] + centers[j]) / 2 < 2 * x - word[0]
                    for j in adjacent
                )
                if crosses_other_metric and _number(word[3]) is not None:
                    unassigned_number = True
                elif abs(centers[k]-x) <= local*0.34:
                    slots[k].append(word[3])
                elif word[3] in _CELL_DASHES:
                    centered_dashes.append(x)
                elif _number(word[3]) is not None:
                    unassigned_number = True
            nums = [slots[k] for k in target_slots]
            for x in centered_dashes:
                pair = [k for k in range(0, len(xs), 2)
                        if target_slots[k+1] == target_slots[k] + 1
                        and abs(x-(xs[k]+xs[k+1])/2) <= gaps[k]*0.18]
                if len(pair) == 1 and not nums[pair[0]] and not nums[pair[0]+1]:
                    nums[pair[0]] = nums[pair[0]+1] = ["-"]
                else:
                    unassigned_number = True

            # A centered dash only suppresses a complete metric pair. It never
            # shifts neighboring measurements or fills a half-populated pair.
            if unassigned_number or any(len(slot) != 1 for slot in nums):
                # A malformed row must not erase later coordinate-anchored
                # rows. The gap from the last accepted row still bounds us.
                if table.rows and sum(len(slot) == 1 for slot in nums) < len(xs) / 2:
                    break
                continue
            label_text = " ".join(w[3] for w in ln if leftmost <= w[0] and w[1] < method_end)
            name = _method(label_text)
            if not name or not re.fullmatch(r"[A-Za-z][A-Za-z0-9 ._+()/-]{0,48}", name):
                if table.rows:
                    break
                continue
            cells = [_parse_cell(slot[0], TableColumn(label="PSNR" if k%2 == 0 else "SSIM"))
                     for k, slot in enumerate(nums)]
            if any(c is None or (c.value is not None and
                   not ((0 < c.value <= 100) if k%2 == 0 else (-1 <= c.value <= 1)))
                   for k, c in enumerate(cells)):
                if table.rows:
                    break
                continue
            last = yy
            table.rows.append(TableRow(label=name, cells=[cells[k] for k, _ in chosen],
                                       marker=_method_marker(label_text)))
        if len(table.rows) >= 2 and len({r.label.casefold() for r in table.rows}) == len(table.rows):
            table.parse_notes.append("PSNR/SSIM rows recovered from PDF text coordinates")
            output.append(table)
    return output


_CELL_DASHES = {"-", "\u2013", "\u2014"}
_GEOMETRY_DATASETS = {
    "test100": "Test100", "test1200": "Test1200", "test2800": "Test2800",
    "lol-v1": "LOL-v1", "average": "Average",
}


@dataclass
class _PositionedGrid:
    left: float
    right: float
    top: float
    bottom: float
    table: TableBlock
    transposed: bool
    error_annotations: bool = False
    scope: str = ""
    caption_anchor: tuple[str, float] | None = None


_RELATIVE_ERROR_ANNOTATION = re.compile(r"\(\s*[+\-−]?\d+(?:\.\d+)?\s*%\s*\)")


def _word_right(word: tuple) -> float:
    return 2 * word[1] - word[0]


def _geometry_edges(centers: list[float]) -> list[float]:
    return [centers[0] - (centers[1] - centers[0]) / 2,
            *[(a + b) / 2 for a, b in zip(centers, centers[1:])],
            centers[-1] + (centers[-1] - centers[-2]) / 2]


def _metric_value_ok(value: float, label: str) -> bool:
    if label.startswith("PSNR"):
        return 0 < value <= 100
    return label != "SSIM" or -1 <= value <= 1


def _geometry_grid_cells(
    line: list[tuple], edges: list[float], columns: list[TableColumn], centers: list[float], *, sparse: bool = False,
    relative_errors: bool = False,
    left_aligned: bool = False,
    raw_pairs: bool = False,
) -> list[TableCell] | None:
    buckets = [[] for _ in columns]
    previous = None
    for word in line:
        if _word_right(word) <= edges[0] or word[0] >= edges[-1] or not _clean(word[3]):
            continue
        if word[0] < edges[0] and re.fullmatch(r"\[\d+(?:\s*,\s*\d+)*\]", word[3]):
            continue  # A method citation can slightly overhang the metric area.
        if relative_errors and _RELATIVE_ERROR_ANNOTATION.fullmatch(word[3]):
            if previous is None:
                return None
            i, value = previous
            if not 0 <= word[0] - _word_right(value) <= 8 or _word_right(word) > edges[i + 1] + 2:
                return None
            previous = None
            continue
        slots = [i for i, (a, b) in enumerate(zip(edges, edges[1:])) if a <= word[0] and _word_right(word) <= b]
        if len(slots) != 1 or buckets[slots[0]]:
            return None
        i = slots[0]
        if abs(word[0 if left_aligned else 1] - centers[i]) > (edges[i + 1] - edges[i]) * 0.32:
            return None
        buckets[i].append(word[3])
        number = _number(word[3])
        previous = (i, word) if number is not None and number[1] != "%" else None
    result = []
    for bucket, column in zip(buckets, columns):
        if raw_pairs:
            result.append(TableCell(text=bucket[0] if bucket else ""))
            continue
        cell = _parse_cell(bucket[0], column) if bucket else TableCell() if sparse else None
        if cell is None or cell.unit == "%" or (cell.value is not None and not _metric_value_ok(cell.value, column.label)):
            return None
        result.append(cell)
    return result


def _geometry_transposed_grid(
    header: list[tuple], top: float, lines: list[tuple[float, list[tuple]]],
) -> _PositionedGrid | None:
    names: list[tuple[str, float, float]] = []
    for word in header[1:]:
        token = _clean(word[3])
        if re.fullmatch(r"\[\d+(?:\s*,\s*\d+)*\]", token):
            continue
        if token.casefold() == "(ours)" and names and word[0] - names[-1][2] <= 5:
            name, left, _ = names.pop()
            names.append((f"{name} {token}", left, _word_right(word)))
            continue
        if not _TRANSPOSED_METHOD.fullmatch(_method(token)) or _canonical_metric(token):
            return None
        # Keep the marker in the source token for provenance.
        names.append((token, word[0], _word_right(word)))
    identities = {_geometry_method_key(name) for name, _, _ in names}
    if len(names) < 2 or len(names) != len(identities) or "" in identities:
        return None
    centers = [(left + right) / 2 for _, left, right in names]
    edges = _geometry_edges(centers)
    if any(b - a < 10 or b - a > 70 for a, b in zip(centers, centers[1:])):
        return None
    for i, ((_, _, right), (_, left, _)) in enumerate(zip(names, names[1:]), start=1):
        if left <= right:
            return None
        if not right < edges[i] < left:
            edges[i] = (right + left) / 2
    edges[0] = min(edges[0], names[0][1])
    edges[-1] = max(edges[-1], names[-1][2])
    if any(left < a or right > b for (_, left, right), a, b in zip(names, edges, edges[1:])):
        return None

    source_rows = []
    for y, words in lines:
        if y - top > 45:
            break
        local = [w for w in words if header[0][0] - 5 <= w[1] <= edges[-1]]
        if not local:
            continue
        if not source_rows and all(re.fullmatch(r"\[\d+(?:\s*,\s*\d+)*\]", w[3]) for w in local):
            continue
        if abs(local[0][0] - header[0][0]) > 8:
            return None
        labels = ("PSNR", "SSIM")
        label = labels[len(source_rows)]
        if _clean(local[0][3]).strip("_ ").upper() != label:
            return None
        if any(w[0] < edges[0] < _word_right(w) or w[0] < edges[-1] < _word_right(w) for w in words):
            return None
        column = TableColumn(label=label, raw=local[0][3])
        cells = _geometry_grid_cells(local[1:], edges, [column] * len(names), centers, sparse=True)
        if cells is None or not any(c.value is not None for c in cells):
            return None
        source_rows.append((y, column, cells))
        if len(source_rows) == 2:
            break
    if len(source_rows) != 2 or source_rows[1][0] - source_rows[0][0] > 18:
        return None
    table = TableBlock(label="", columns=[col for _, col, _ in source_rows])
    for i, (name, _, _) in enumerate(names):
        cells = [row[i] for _, _, row in source_rows]
        if any(c.value is not None for c in cells):
            table.rows.append(TableRow(label=_method(name), marker=_method_marker(name), cells=cells))
    return _PositionedGrid(header[0][0], edges[-1], top, source_rows[-1][0], table, transposed=True)


def _geometry_vertical_grid(
    header: list[tuple], top: float, previous: list[tuple[float, list[tuple]]],
    following: list[tuple[float, list[tuple]]],
) -> _PositionedGrid | None:
    metrics = [(w, _canonical_metric(w[3])) for w in header[1:] if _clean(w[3])]
    if not 4 <= len(metrics) <= 24 or [m for _, m in metrics] != ["PSNR", "SSIM"] * (len(metrics) // 2):
        return None
    centers = [w[1] for w, _ in metrics]
    edges = _geometry_edges(centers)
    if any(b - a < 11 or b - a > 64 for a, b in zip(edges, edges[1:])):
        return None
    if any(w[0] < a or _word_right(w) > b for (w, _), a, b in zip(metrics, edges, edges[1:])):
        return None
    groups = [(y, [w for w in ln if edges[0] <= w[1] < edges[-1]]) for y, ln in previous if y >= top - 18]
    groups = [(y, group) for y, group in groups if group]
    if len(groups) != 1:
        return None
    header_top, group = groups[0]
    columns = []
    datasets = set()
    for i in range(0, len(metrics), 2):
        words = [w for w in group if edges[i] <= w[1] < edges[i + 2]]
        if any(w[0] < edges[i] or _word_right(w) > edges[i + 2] for w in words):
            return None
        raw = " ".join(w[3] for w in words)
        dataset = _dataset_header(raw)
        if not dataset or dataset in datasets:
            return None
        datasets.add(dataset)
        columns.extend(TableColumn(label=label, dataset=dataset, raw=f"{raw} {label}") for label in ("PSNR", "SSIM"))

    rows = []
    bottom = top
    annotated_rows = 0
    for y, line in following:
        if y - bottom > 20:
            break
        local = [w for w in line if header[0][0] - 20 <= w[1] <= edges[-1]]
        if not local:
            continue
        prefix = " ".join(w[3] for w in local if _word_right(w) <= edges[0])
        inline_marker = _INLINE_METHOD_MARKER.search(prefix)
        name = _method(_INLINE_METHOD_MARKER.sub("", prefix))
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9 ._+()/'’&-]{0,64}", name):
            break
        if any(w[0] < edges[-1] < _word_right(w) for w in line):
            break
        cells = _geometry_grid_cells(local, edges, columns, centers, sparse=True, relative_errors=True)
        if cells is None or not any(cell.value is not None for cell in cells):
            break
        if any(_RELATIVE_ERROR_ANNOTATION.fullmatch(w[3]) for w in local):
            annotated_rows += 1
        rows.append(TableRow(label=name, marker=inline_marker[1] if inline_marker else _method_marker(prefix), cells=cells))
        bottom = y
    if len(rows) < 2 or len({(_geometry_method_key(row.label), row.marker) for row in rows}) != len(rows):
        return None
    return _PositionedGrid(header[0][0], edges[-1], header_top, bottom,
                           TableBlock(label="", columns=columns, rows=rows), transposed=False,
                           error_annotations=annotated_rows >= 2)


_DATASET_SIGMA_HEADER = re.compile(r"^(?:σ|𝜎|sigma|noise level)$", re.I)
_CAPTION_SINGLE_METRIC = re.compile(r"\(\s*(?:average\s+)?(PSNR(?:-Y)?|SSIM)\s*\)", re.I)
_TRAIN_TEST_DATASETS = {
    "its": "ITS", "ots": "OTS", "reside-6k": "RESIDE-6K", "rs-haze": "RS-Haze",
    "sots-mix": "SOTS-mix", "rs-haze-mix": "RS-Haze-mix", "nh-haze": "NH-HAZE",
}


def _geometry_rules(page) -> tuple[list[tuple], list[tuple]]:
    horizontal = set()
    vertical = set()
    for path in getattr(page, "get_drawings", lambda: [])():
        for item in path["items"]:
            if item[0] != "l":
                continue
            a, b = item[1:]
            if abs(a.y - b.y) <= .3 and abs(a.x - b.x) >= 20:
                horizontal.add((round((a.y + b.y) / 2, 2), min(a.x, b.x), max(a.x, b.x)))
            elif abs(a.x - b.x) <= .3 and abs(a.y - b.y) >= 15:
                vertical.add((round((a.x + b.x) / 2, 2), min(a.y, b.y), max(a.y, b.y)))
    return sorted(horizontal), sorted(vertical)


def _geometry_text_slots(words: list[tuple], edges: list[float]) -> list[str] | None:
    groups: list[list[str]] = [[] for _ in edges[1:]]
    for word in words:
        if _word_right(word) <= edges[0] or word[0] >= edges[-1]:
            continue
        slots = [i for i, (a, b) in enumerate(zip(edges, edges[1:])) if a < word[0] and _word_right(word) < b]
        if len(slots) != 1:
            return None
        groups[slots[0]].append(word[3])
    return [" ".join(group) for group in groups]


def _geometry_join_horizontal_rules(rules: list[tuple]) -> list[tuple]:
    joined = []
    for y, left, right in rules:
        if joined and abs(y - joined[-1][0]) <= .3 and left <= joined[-1][2] + 1:
            yy, start, end = joined[-1]
            joined[-1] = (yy, min(start, left), max(end, right))
        else:
            joined.append((y, left, right))
    return joined


def _geometry_noise_axes(header: list[tuple]) -> tuple[float, float] | None:
    datasets = [w for w in header if w[3].casefold() in {"dataset", "datasets"}]
    noise = [w for w in header if w[3].casefold() in {"σ", "𝜎", "sigma", "noise", "level"}]
    if len(datasets) != 1 or not _DATASET_SIGMA_HEADER.fullmatch(" ".join(w[3] for w in noise)):
        return None
    left = min(w[0] for w in noise)
    right = max(_word_right(w) for w in noise)
    if _word_right(datasets[0]) >= left or any(w not in noise and w[0] >= left and w[0] < right for w in header):
        return None
    if len(noise) == 2:
        first, second = noise
        # The label may be horizontal or stacked on two aligned baselines.
        if (abs(first[2] - second[2]) <= 2.1 and not 0 <= second[0] - _word_right(first) <= 7
                or abs(first[2] - second[2]) > 2.1 and abs(first[1] - second[1]) > 5):
            return None
    return (left + right) / 2, right


def _geometry_noise_centers(
    matrix: list[tuple], *, left_aligned: bool = False, ignore_singletons: bool = False, max_gap: float = 85,
) -> list[float] | None:
    groups = []
    for x, y in sorted((w[0 if left_aligned else 1], y) for y, _, _, values in matrix for w in values):
        if not groups or x - groups[-1][0][0] > 4:
            groups.append([])
        groups[-1].append((x, y))
    supported = [group for group in groups if len({y for _, y in group}) >= 2]
    if (not ignore_singletons and len(supported) != len(groups)) or not 2 <= len(supported) <= 30:
        return None
    centers = [sum(x for x, _ in group) / len(group) for group in supported]
    if any(b - a < 12 or b - a > max_gap for a, b in zip(centers, centers[1:])):
        return None
    return centers


def _geometry_noise_methods(
    header: list[tuple], edges: list[float], centers: list[float], *, left_aligned: bool = False,
) -> list[str] | None:
    slots: list[list[str]] = [[] for _ in centers]
    for word in header:
        if word[0] <= edges[0]:
            continue
        if re.fullmatch(r"\[\d+(?:\s*,\s*\d+)*\]", word[3]) or word[3].casefold() == "(ours)":
            close = [i for i, (a, b) in enumerate(zip(edges, edges[1:])) if a < word[0] and _word_right(word) < b]
        else:
            close = [i for i, x in enumerate(centers) if abs(word[0 if left_aligned else 1] - x) <= 9]
        if len(close) != 1:
            return None
        i = close[0]
        if ((i and word[0] <= centers[i - 1] + 4)
                or (i + 1 < len(centers) and _word_right(word) >= centers[i + 1] - 4)):
            return None
        slots[i].append(word[3])
    return [" ".join(slot) for slot in slots]


def _geometry_horizontal_sigma_grids(
    lines: list[tuple[float, list[tuple]]], horizontal: list[tuple], vertical: list[tuple],
) -> list[_PositionedGrid]:
    rules = _geometry_join_horizontal_rules(horizontal)
    result = []
    for i, (top, left, right) in enumerate(rules):
        if right - left < 100:
            continue
        cuts = [y for y, x0, x1 in rules[i + 1:] if y - top <= 260 and abs(x0 - left) <= 1.5 and abs(x1 - right) <= 1.5]
        if len(cuts) < 2 or not 9 <= cuts[0] - top <= 30:
            continue
        # Double header rules enclose no measurements.
        if cuts[1] - cuts[0] <= 4:
            cuts.pop(0)
        header = [w for y, line in lines if top < y < cuts[0] for w in line if left <= w[0] and _word_right(w) <= right]
        axes = _geometry_noise_axes(header)
        if not axes:
            continue
        noise_center, noise_right = axes
        dataset_right = noise_center - 7
        matrix = []
        seen = set()
        duplicate = False
        bottom = cuts[0]
        for y0, y1 in zip(cuts, cuts[1:]):
            if not 14 <= y1 - y0 <= 65:
                break
            local = [(y, [w for w in line if left <= w[0] and _word_right(w) <= right])
                     for y, line in lines if y0 < y < y1]
            group = [w for _, line in local for w in line if w[1] < dataset_right]
            group_text = " ".join(w[3] for w in group)
            dataset = _dataset_header(group_text)
            if group and (not dataset or dataset == "Average" or any(_word_right(w) >= dataset_right for w in group)):
                break
            if group and abs((min(w[2] for w in group) + max(w[2] for w in group)) / 2 - (y0 + y1) / 2) > (y1 - y0) * .24:
                break
            rows = []
            for y, line in local:
                noise = [w for w in line if dataset_right <= w[1] and w[0] <= noise_right + 1]
                values = [w for w in line if w[0] > noise_right + 1]
                if not noise and not values:
                    continue
                if (len(noise) > 1 or not values
                        or any(w[3] not in _CELL_DASHES and not re.fullmatch(_SCALAR_TOKEN, w[3], re.I)
                               and not _PAIR_TOKEN.fullmatch(w[3]) for w in values)
                        or any(abs(w[1] - noise_center) > 5 or not re.fullmatch(r"\d+(?:\.\d+)?", w[3]) for w in noise)):
                    rows = []
                    break
                sigma = _number(noise[0][3]) if noise else None
                column = None
                if dataset and sigma is not None:
                    key = dataset, sigma[0]
                    duplicate |= key in seen
                    seen.add(key)
                    column = TableColumn(label="", dataset=dataset, raw=f"{group_text} σ={noise[0][3]}", noise_sigma=sigma[0])
                rows.append((y, column, sigma, values))
            if len(rows) < 2 or sum(sigma is not None for _, _, sigma, _ in rows) == 0:
                break
            matrix.extend(rows)
            bottom = y1
        if not matrix or any(left - 1 <= x <= right + 1 and min(y1, bottom) - max(y0, cuts[0]) > 12
                             for x, y0, y1 in vertical):
            continue
        paired = any("/" in w[3] for _, _, _, values in matrix for w in values)
        grid = _PositionedGrid(left, right, top, bottom, TableBlock(label=""), False,
                               scope="sigma_horizontal_pair" if paired else "sigma_horizontal")
        result.append(grid)
        support = [(y, column, sigma, [w for w in values if w[3] in _CELL_DASHES or _PAIR_TOKEN.fullmatch(w[3])])
                   for y, column, sigma, values in matrix] if paired else matrix
        centers = _geometry_noise_centers(support, ignore_singletons=paired)
        if duplicate or centers is None:
            continue
        edges = _geometry_edges(centers)
        edges[0], edges[-1] = noise_right + 1, right
        raw = _geometry_noise_methods(header, edges, centers)
        if raw is None:
            continue
        names = {j: _method(name) for j, name in enumerate(raw) if name}
        if (len(names) < 2 or any(not _TRANSPOSED_METHOD.fullmatch(name) for name in names.values())
                or len({_geometry_method_key(name) for name in names.values()}) != len(names)):
            continue
        columns, cells_by_condition = [], []
        for _, column, _, values in matrix:
            if paired:
                # Detached fragments after glyph loss do not define a slot. An
                # explicit half-pair can still be placed by its complete bbox.
                half_pair = lambda token: _PAIR_TOKEN.fullmatch(token) and any(
                    part in _CELL_DASHES or not part for part in token.split("/")
                )
                values = [w for w in values if min(abs(w[1] - x) for x in centers) <= 4 or half_pair(w[3])]
            if column is None or (not paired and any(min(abs(w[1] - x) for x in centers) > 4 for w in values)):
                continue
            cells = _geometry_grid_cells(values, edges, [TableColumn(label="")] * len(centers), centers,
                                         sparse=True, raw_pairs=paired)
            if cells is not None:
                columns.append(column)
                cells_by_condition.append(cells)
        rows = [TableRow(label=name, marker=_method_marker(raw[j]), cells=[cells[j] for cells in cells_by_condition])
                for j, name in names.items() if any(
                    cells[j].value is not None or paired and _PAIR_TOKEN.fullmatch(cells[j].text) for cells in cells_by_condition
                )]
        if len(columns) >= 2 and len(rows) >= 2:
            grid.table = TableBlock(label="", columns=columns, rows=rows)
    return result


_CAPTION_NOISE_LEVELS = re.compile(
    r"\bnoise\s+levels\s*(?:(?:σ|𝜎|sigma)\s*=\s*)?"
    r"(\d+(?:\.\d+)?(?:\s*,\s*\d+(?:\.\d+)?)*\s*,?\s+and\s+\d+(?:\.\d+)?)"
    r"(?=\s+(?:on|for)\b|\s*\.|\s*$)", re.I,
)


def _geometry_repeated_sigma_grids(
    lines: list[tuple[float, list[tuple]]], captions: list[_GeometryCaption], horizontal: list[tuple], page,
) -> list[_PositionedGrid]:
    result = []
    for caption in captions:
        schedules = _CAPTION_NOISE_LEVELS.findall(caption.text)
        if len(schedules) != 1 or not re.match(_REPORTS_SINGLE_METRIC, caption.text, re.I):
            continue
        levels = tuple(float(x) for x in re.findall(r"\d+(?:\.\d+)?", schedules[0]))
        if not 2 <= len(levels) <= 8 or len(set(levels)) != len(levels) or not all(map(math.isfinite, levels)):
            continue
        end = caption.end_y or caption.y
        right = 2 * caption.center - caption.left + 10
        left = caption.left - 15
        headings = []
        for y, line in lines:
            if not end < y <= end + 35:
                continue
            local = [w for w in line if left <= w[0] and _word_right(w) <= right]
            if len(local) >= 4 and local[0][3].casefold() in {"dataset", "datasets"} and local[1][3].casefold() in {
                "noise", "noise level", "sigma", "σ", "𝜎",
            }:
                headings.append((y, local))
            elif local:
                break
        if len(headings) != 1:
            continue
        top, header = headings[0]
        anchor = header[0][0]
        noise = header[1]
        start = 3 if len(header) > 2 and noise[3].casefold() == "noise" and header[2][3].casefold() == "level" else 2
        method_left = _word_right(header[start - 1]) + 1
        if len(header) - start < 2 or header[start][0] <= method_left:
            continue

        # Bound the scan by the nearest overlapping caption or graphic.
        stop = min((c.y for c in captions if c.y > top and c.left < right and 2 * c.center - c.left > anchor),
                   default=top + 240)
        graphics = [item["bbox"] for item in getattr(page, "get_image_info", lambda: [])()]
        graphics.extend(getattr(page, "cluster_drawings", lambda: [])())
        for a, y, b, bottom in graphics:
            if top < y < stop and bottom - y > 5 and min(b, right) - max(a, anchor) > 12:
                stop = y
        body = []
        last = top
        for y, line in lines:
            if not top < y < stop:
                continue
            local = [w for w in line if anchor - 3 <= w[0] and _word_right(w) <= right]
            if not local:
                continue
            if y - last > 20 or _FIGURE_CAPTION.match(" ".join(w[3] for w in local)):
                break
            dataset_words = [w for w in local if w[0] < noise[0] - 6]
            dataset = " ".join(w[3] for w in dataset_words)
            sigma = [w[3] for w in local if abs(w[0] - noise[0]) <= 4]
            values = [w for w in local if w[0] > method_left]
            if (not values or len(sigma) > 1 or (sigma and not re.fullmatch(r"\d+(?:\.\d+)?", sigma[0]))
                    or len(dataset_words) + len(sigma) + len(values) != len(local)
                    or any(_word_right(w) >= noise[0] - 2 for w in dataset_words)
                    or any(w[3] not in _CELL_DASHES and not re.fullmatch(r"\d+(?:\.\d+)?", w[3]) for w in values)):
                break
            level = _number(sigma[0]) if sigma else None
            body.append((y, dataset, level[0] if level else None, values))
            last = y
        if len(body) < len(levels) or any(top < y < last and min(b, right) - max(a, anchor) > .65 * (right - anchor)
                                          for y, a, b in horizontal):
            continue

        grid = _PositionedGrid(anchor, right, top, last, TableBlock(label=""), False, scope="sigma_repeated",
                               caption_anchor=(caption.label, caption.y))
        result.append(grid)
        centers = _geometry_noise_centers(body, left_aligned=True)
        if centers is None:
            continue
        # Left-aligned numbers occupy the space to the right of their anchor.
        edges = [method_left, *(x - 4 for x in centers[1:]), right]
        raw = _geometry_noise_methods(header[start:], edges, centers, left_aligned=True)
        if raw is None:
            continue
        names = {j: _method(name) for j, name in enumerate(raw) if name}
        if (len(names) < 2 or any(not _TRANSPOSED_METHOD.fullmatch(name) for name in names.values())
                or len({_geometry_method_key(name) for name in names.values()}) != len(names)):
            continue
        columns, matrix = [], []
        seen = set()
        duplicate = False
        for i in range(len(body) - len(levels) + 1):
            group = body[i:i + len(levels)]
            raw_dataset = group[0][1]
            dataset = _dataset_header(raw_dataset)
            if not dataset or tuple(row[2] for row in group) != levels or any(row[1] for row in group[1:]):
                continue
            duplicate |= dataset in seen
            seen.add(dataset)
            for _, _, sigma, values in group:
                if any(min(abs(w[0] - x) for x in centers) > 4 for w in values):
                    continue
                cells = _geometry_grid_cells(values, edges, [TableColumn(label="")] * len(centers), centers,
                                             sparse=True, left_aligned=True)
                if cells is not None:
                    columns.append(TableColumn(label="", dataset=dataset, raw=f"{raw_dataset} σ={sigma:g}", noise_sigma=sigma))
                    matrix.append(cells)
        rows = [TableRow(label=name, marker=_method_marker(raw[j]), cells=[cells[j] for cells in matrix])
                for j, name in names.items() if any(cells[j].value is not None for cells in matrix)]
        if not duplicate and len(columns) >= 2 and len(rows) >= 2:
            grid.table = TableBlock(label="", columns=columns, rows=rows)
    return result


def _geometry_sigma_row_grids(
    lines: list[tuple[float, list[tuple]]], horizontal: list[tuple], vertical: list[tuple],
) -> list[_PositionedGrid]:
    frames: dict[tuple[float, float], list[float]] = {}
    for x, top, bottom in vertical:
        frames.setdefault((round(top, 1), round(bottom, 1)), []).append(x)

    grids = []
    for (body_top, body_bottom), edges in sorted(frames.items()):
        # The vertical rules must surround both condition fields and every method.
        edges = sorted(set(edges))
        if not 5 <= len(edges) <= 32 or min(b - a for a, b in zip(edges, edges[1:])) < 10:
            continue
        left, right = edges[0], edges[-1]
        rules = [y for y, x0, x1 in horizontal if abs(x0 - left) <= 2 and abs(x1 - right) <= 2]
        body = [y for y in rules if body_top - .6 <= y <= body_bottom + .6]
        if len(body) < 2 or abs(body[0] - body_top) > .6 or abs(body[-1] - body_bottom) > .6:
            continue
        if min(b - a for a, b in zip(body, body[1:])) < 6:
            continue
        header_top = next((y for y in rules if 9 <= body[0] - y <= 32), None)
        if header_top is None:
            continue
        header = _geometry_text_slots([w for y, line in lines if header_top < y < body[0] for w in line], edges)
        if not header or header[0].casefold() != "dataset" or not _DATASET_SIGMA_HEADER.fullmatch(header[1]):
            continue
        names = [_method(raw) for raw in header[2:]]
        if (any(not _TRANSPOSED_METHOD.fullmatch(name) for name in names)
                or len({_geometry_method_key(name) for name in names}) != len(names)):
            continue
        measures = [TableColumn(label="") for _ in names]
        centers = [(a + b) / 2 for a, b in zip(edges[2:], edges[3:])]
        columns = []
        matrix = []
        seen = set()
        duplicate = False
        for upper, lower in zip(body, body[1:]):
            local = [(y, line) for y, line in lines if upper < y < lower]
            group_words = [w for _, line in local for w in line if edges[0] < w[1] < edges[1]]
            group = _geometry_text_slots(group_words, edges[:2])
            dataset = _dataset_header(group[0]) if group else None
            if not dataset or dataset == "Average":
                continue
            center = (min(w[2] for w in group_words) + max(w[2] for w in group_words)) / 2
            if abs(center - (upper + lower) / 2) > (lower - upper) * .24:
                continue
            for _, line in local:
                noise = _geometry_text_slots([w for w in line if edges[1] <= w[1] < edges[2]], edges[1:3])
                if not noise or not re.fullmatch(r"\d+(?:\.\d+)?", noise[0]):
                    continue
                value = _number(noise[0])
                if value is None:
                    continue
                sigma = value[0]
                key = (dataset, sigma)
                duplicate |= key in seen
                seen.add((dataset, sigma))
                cells = _geometry_grid_cells(line, edges[2:], measures, centers, sparse=True)
                if cells is None or not any(cell.value is not None for cell in cells):
                    continue
                columns.append(TableColumn(label="", dataset=dataset, raw=f"{group[0]} σ={noise[0]}", noise_sigma=sigma))
                matrix.append(cells)
        if duplicate or len(columns) < 2:
            grids.append(_PositionedGrid(left, right, header_top, body[-1], TableBlock(label=""), False,
                                         scope="sigma_rows"))
            continue
        rows = [TableRow(label=name, marker=_method_marker(raw), cells=[cells[i] for cells in matrix])
                for i, (name, raw) in enumerate(zip(names, header[2:])) if any(cells[i].value is not None for cells in matrix)]
        if len(rows) >= 2:
            grids.append(_PositionedGrid(left, right, header_top, body[-1],
                                         TableBlock(label="", rows=rows, columns=columns), False, scope="sigma_rows"))
    return grids


def _geometry_train_test_grid(
    lines: list[tuple[float, list[tuple]]], i: int, method: tuple, horizontal: list[tuple],
    captions: list[_GeometryCaption],
) -> _PositionedGrid | None:
    header_y = lines[i][0]
    tiers = [(y, x0, x1) for y, x0, x1 in horizontal if header_y - 10 <= y < header_y and x0 > _word_right(method)]
    if len(tiers) != 1:
        return None
    split_y, first, last = tiers[0]
    top = [(y, x0, x1) for y, x0, x1 in horizontal if split_y - 20 <= y < split_y and x0 < method[0] and x1 >= last]
    if len(top) != 1:
        return None
    grid_top, grid_left, grid_right = top[0]
    matches = [(y, [w for w in line if first <= w[1] <= last])
               for y, line in lines[i + 1:i + 5] if header_y < y <= header_y + 20]
    matches = [(y, line) for y, line in matches if line and _canonical_metric(line[0][3]) == "PSNR"]
    if len(matches) != 1:
        return None
    metric_y, metrics = matches[0]
    labels = [m for w in metrics if _clean(w[3]) and (m := _canonical_metric(w[3]))]
    metrics = [w for w in metrics if _clean(w[3])]
    if not 4 <= len(metrics) <= 24 or labels != ["PSNR", "SSIM"] * (len(metrics) // 2):
        return None
    centers = [w[1] for w in metrics]
    edges = _geometry_edges(centers)
    if abs(first - edges[0]) > 5 or abs(last - edges[-1]) > 5:
        return None
    edges[0], edges[-1] = first, last
    if any(w[0] < a or _word_right(w) > b for w, a, b in zip(metrics, edges, edges[1:])):
        return None
    next_caption = min((c.y for c in captions if c.y > metric_y and grid_left <= c.center <= grid_right),
                       default=math.inf)
    bottom = next((y for y, x0, x1 in horizontal if metric_y + 20 < y <= metric_y + 250 and y < next_caption
                   and abs(x0 - grid_left) <= 2 and abs(x1 - grid_right) <= 2), None)
    if bottom is None:
        return None
    grid = _PositionedGrid(grid_left, grid_right, grid_top, bottom, TableBlock(label=""), False, scope="training_test")
    group_edges = edges[::2]
    training = _geometry_text_slots([w for y, line in lines if grid_top < y < split_y for w in line], group_edges)
    testing = _geometry_text_slots([w for w in lines[i][1]], group_edges)
    if not training or not testing:
        return grid
    columns = []
    seen = set()
    for raw_train, raw_test in zip(training, testing):
        train = _TRAIN_TEST_DATASETS.get(raw_train.casefold()) or _dataset_header(raw_train)
        test = _TRAIN_TEST_DATASETS.get(raw_test.casefold()) or _dataset_header(raw_test)
        if not train or not test or train == "Average" or test == "Average" or (train, test) in seen:
            return grid
        seen.add((train, test))
        columns.extend(TableColumn(label=metric, dataset=test, train_dataset=train,
                                   raw=f"{raw_train} {raw_test} {metric}") for metric in ("PSNR", "SSIM"))

    rows = []
    last_row = metric_y
    for y, line in lines:
        if not metric_y < y < bottom:
            continue
        if y - last_row > 22:
            break
        name_words = [w[3] for w in line if grid_left <= w[0] and _word_right(w) <= first]
        raw = " ".join(name_words)
        name = _method(re.sub(r"^\s*\((?:ours|[A-Za-z]+['’]\d{2,4})\)\s+", "", raw, flags=re.I))
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9 ._+()/&-]{0,64}", name):
            continue
        cells = _geometry_grid_cells(line, edges, columns, centers, sparse=True)
        if cells is not None and any(cell.value is not None for cell in cells):
            rows.append(TableRow(label=name, marker=_method_marker(raw), cells=cells))
            last_row = y
    if len(rows) >= 2 and bottom - last_row <= 16 and len({_geometry_method_key(r.label) for r in rows}) == len(rows):
        grid.table = TableBlock(label="", rows=rows, columns=columns)
    return grid


_GEOMETRY_HIGHLIGHT_NOTE = re.compile(
    # Accept a transposed conjunction within this fixed typography note.
    r"(?:the\s+)?best(?:\s*,\s*|\s+(?:and|nad)\s+)second[-\s]best\s+(?:results|scores)\s+"
    r"are\s+(?:marked|shown|highlighted)\s+in\s+bold\s+and\s+"
    r"(?:underline|underlined|underlining),\s+respectively\.",
    re.I,
)
_GEOMETRY_COLOR_NOTE = re.compile(
    r"(?:the\s+)?best\s+and\s+second[-\s]best\s+(?:results|scores)\s+are\s+highlighted\s+in\s+"
    r"(?:red|blue)\s+and\s+(?:red|blue)\s+colou?rs,\s+respectively\.", re.I,
)


def _geometry_noise_caption(
    caption: _GeometryCaption, grid: _PositionedGrid, lines: list[tuple[float, list[tuple]]],
) -> _GeometryCaption:
    """Complete a split denoising caption only from a local dataset clause."""
    if not re.match(_REPORTS_SINGLE_METRIC, caption.text, re.I):
        return caption
    tail = caption.end_y or caption.y
    if re.search(r"\bon\s+(?:the\s+)?widely-$", caption.text, re.I):
        clause = r"used\s+(.+?)\s+datasets?\."
    elif re.search(r"\bnoise\s+levels?\s+\d+(?:\s*,\s*\d+)*,?$", caption.text, re.I):
        clause = r"and\s+\d+\s+on\s+(.+?)\s+datasets?\."
    else:
        return caption
    fragments = []
    for y, line in lines:
        if not tail < y < grid.top:
            continue
        tokens = [w for w in line if grid.left <= w[0] and _word_right(w) <= grid.right + 1]
        if not tokens:
            continue
        if y - tail > 12 or any(w not in tokens and w[0] < _word_right(tokens[-1]) + 5
                                and _word_right(w) > tokens[0][0] - 5 for w in line):
            return caption
        fragments.append(" ".join(w[3] for w in tokens))
        tail = y
    text = " ".join(fragments)
    declaration = re.match(clause, text, re.I)
    if not declaration:
        return caption
    dataset_text = re.sub(r"\[\d+(?:\s*,\s*\d+)*\]", "", declaration[1])
    parts = [s.strip() for s in re.split(r"\band\b|,", dataset_text, flags=re.I) if s.strip()]
    names = {_dataset_header(part) for part in parts}
    if None in names or "Average" in names or not {c.dataset for c in grid.table.columns} <= names:
        return caption
    note = text[declaration.end():].strip()
    if note and not (_GEOMETRY_COLOR_NOTE.fullmatch(note) or _GEOMETRY_HIGHLIGHT_NOTE.fullmatch(note)):
        return caption
    combined = (caption.text + text) if caption.text.endswith("widely-") else f"{caption.text} {text}"
    return _GeometryCaption(caption.y, caption.left, caption.center, caption.label, combined, caption.standalone, tail)


def _bind_unit_qualified_pairs(table: TableBlock, caption: str) -> bool:
    declarations = _UNIT_QUALIFIED_PAIR.findall(caption)
    if len(declarations) != 1:
        return False
    labels = [text.split("(", 1)[0].strip().upper() for text in declarations[0]]
    if labels.count("SSIM") != 1:
        return False
    units = ["%" if label == "SSIM" else "dB" for label in labels]
    return _bind_ordered_pairs(table, labels, units, "/".join(declarations[0]))


def _bind_ordered_pairs(table: TableBlock, labels: list[str], units: list[str | None], raw_metrics: str) -> bool:
    for column in table.columns:
        column.label = "/".join(labels)
        column.raw += " " + raw_metrics
    found = False
    for row in table.rows:
        for cell in row.cells:
            if not _PAIR_TOKEN.fullmatch(cell.text):
                continue
            for raw, label, unit in zip(cell.text.split("/"), labels, units):
                parsed = _number(raw)
                if parsed is None:
                    continue  # A blank or unsupported numeric notation affects only this side.
                value, written_unit = parsed
                if written_unit not in {None, unit}:
                    continue
                if (-100 <= value <= 100 if unit == "%" else _metric_value_ok(value, label)):
                    cell.values.append(TableValue(label=label, unit=unit, value=value))
                    found = True
    return found


_PROTOCOL_DIRECTION = re.compile(
    r'the left side of the arrow\s+[“"‘\']?→[”"’\']?\s+indicates the (training|test) set,\s*'
    r'and the right side indicates the (training|test) set', re.I,
)
_DIRECTED_DATASETS = re.compile(r"^([^↔←→]+?)\s*→\s*([^↔←→]+)$")
_PROTOCOL_LOCAL_METRICS = re.compile(
    r"\b(PSNR(?:-Y)?\s*\(\s*dB\s*\)|SSIM)\s*/\s*(PSNR(?:-Y)?\s*\(\s*dB\s*\)|SSIM)(?=$|[\s.,;])", re.I,
)


def _geometry_protocol_grids(
    lines: list[tuple[float, list[tuple]]], horizontal: list[tuple], captions: list[_GeometryCaption],
) -> list[_PositionedGrid]:
    if not any(w[3].casefold() == "protocol" for _, line in lines for w in line):
        return []
    tables = []
    for top, left, right in horizontal:
        rules = [y for y, a, b in horizontal if top < y <= top + 200 and abs(a - left) <= 1 and abs(b - right) <= 1]
        if len(rules) < 3 or not 8 <= rules[0] - top <= 28:
            continue
        header = [[w for w in line if left <= w[0] and _word_right(w) <= right] for y, line in lines if top < y < rules[0]]
        header = [line for line in header if line]
        if len(header) != 1 or header[0][0][3].casefold() != "protocol":
            continue
        body = []
        bottom = rules[0]
        for upper, lower in zip(rules, rules[1:]):
            if not 8 <= lower - upper <= 35 or any(
                upper < c.y < lower and left < c.center < right for c in captions
            ):
                break
            band = [(y, [w for w in line if left <= w[0] and _word_right(w) <= right])
                    for y, line in lines if upper < y < lower]
            band = [(y, line) for y, line in band if line]
            if len(band) != 1:
                break
            y, line = band[0]
            values = [w for w in line if _PAIR_TOKEN.fullmatch(w[3]) or w[3] in _CELL_DASHES]
            if len(values) < 2 or any(w[0] >= values[0][0] and w not in values for w in line):
                break
            body.append((y, line, None, values))
            bottom = lower
        if len(body) < 2:
            continue
        grid = _PositionedGrid(left, right, top, bottom, TableBlock(label=""), False, scope="directed_protocol")
        tables.append(grid)
        centers = _geometry_noise_centers(body, max_gap=160)
        if not centers:
            continue
        edges = _geometry_edges(centers)
        if edges[0] <= _word_right(header[0][0]) or edges[-1] > right + 3:
            continue
        edges[-1] = right
        raw_headers = _geometry_text_slots(header[0][1:], edges)
        if not raw_headers:
            continue
        methods = {i: _method(raw) for i, raw in enumerate(raw_headers) if raw}
        if (len(methods) < 2 or any(not _TRANSPOSED_METHOD.fullmatch(m) for m in methods.values())
                or len({_geometry_method_key(m) for m in methods.values()}) != len(methods)):
            continue
        columns, rows_by_protocol = [], []
        seen = set()
        duplicate = False
        for _, line, _, values in body:
            label = " ".join(w[3] for w in line if _word_right(w) < edges[0])
            role = _DIRECTED_DATASETS.fullmatch(label)
            if not role:
                continue
            train, test = (_TRAIN_TEST_DATASETS.get(text.strip().casefold()) or _dataset_header(text) for text in role.groups())
            if not train or not test or "Average" in {train, test}:
                continue
            duplicate |= (train, test) in seen
            seen.add((train, test))
            cells = _geometry_grid_cells(values, edges, [TableColumn(label="")] * len(centers), centers,
                                         sparse=True, raw_pairs=True)
            if cells is not None:
                columns.append(TableColumn(label="", raw=label, dataset=test, train_dataset=train))
                rows_by_protocol.append(cells)
        if not duplicate and columns:
            grid.table = TableBlock(label="", columns=columns, rows=[
                TableRow(label=name, marker=_method_marker(raw_headers[i]), cells=[cells[i] for cells in rows_by_protocol])
                for i, name in methods.items()
            ])
    return tables


def _geometry_referenced_protocol_metrics(caption: _GeometryCaption, next_page) -> bool:
    if next_page is None:
        return False
    reference = re.compile(rf"\bas shown in\s+{re.escape(caption.label)}\s*,?\s*", re.I)
    blocks = sorted((b for b in next_page.get_text("blocks") if b[6] == 0), key=lambda b: (b[1], b[0]))
    anchors = []
    for i, block in enumerate(blocks):
        text = " ".join(block[4].split())
        for found in reference.finditer(text):
            if direction := _PROTOCOL_DIRECTION.match(text[found.end():]):
                anchors.append((i, tuple(s.casefold() for s in direction.groups())))
    if len(anchors) != 1 or anchors[0][1] != ("training", "test"):
        return False
    i = anchors[0][0]
    block = blocks[i]
    nearby = [b for b in blocks[i + 1:] if 0 <= b[1] - block[3] <= 16 and abs(b[0] - block[0]) <= 12]
    if len(nearby) != 1:
        return False
    text = _clean(nearby[0][4])
    return bool(re.search(r"\bPSNR\s+and\s+SSIM\b", text, re.I)
                and not re.search(r"\bSSIM\s+and\s+PSNR\b", text, re.I)
                and re.search(r"\b\d+(?:\.\d+)?\s+dB\s*/\s*\d+(?:\.\d+)?(?![\d.]|\s*(?:%|dB\b))", text, re.I))


def _geometry_positioned_tables(
    words: list[tuple], *, page=None, next_page=None, rejected_labels: set[str] | None = None,
) -> list[TableBlock]:
    lines = _geometry_lines(words)
    captions = _geometry_native_captions(lines, page)
    horizontal, vertical = _geometry_rules(page)
    grids = _geometry_sigma_row_grids(lines, horizontal, vertical) if vertical else []
    grids.extend(_geometry_horizontal_sigma_grids(lines, horizontal, vertical))
    grids.extend(_geometry_repeated_sigma_grids(lines, captions, horizontal, page))
    grids.extend(_geometry_protocol_grids(lines, horizontal, captions))
    for i, (y, line) in enumerate(lines):
        for j, method in enumerate(line):
            if method[3].casefold() not in {"method", "methods"}:
                continue
            if horizontal and (layered := _geometry_train_test_grid(lines, i, method, horizontal, captions)):
                grids.append(layered)
                continue
            header = [method]
            for word in line[j + 1:]:
                max_gap = 65 if len(header) == 1 and _clean(word[3]).upper() == "PSNR" else 37
                if word[3].casefold() in {"method", "methods"} or word[0] - _word_right(header[-1]) > max_gap:
                    break
                header.append(word)
            if len(header) < 3:
                continue
            following = lines[i + 1:]
            if _canonical_metric(header[1][3]):
                grid = _geometry_vertical_grid(header, y, lines[max(0, i - 12):i], following)
            else:
                grid = _geometry_transposed_grid(header, y, following)
            if grid is not None:
                grids.append(grid)

    # Match geometrically before interpreting the caption. Even a caption that
    # cannot supply scope can be the nearest caption for a grid.
    links = []
    local_captions = {}
    obstacles = None
    for gi, grid in enumerate(grids):
        for ci, caption in enumerate(captions):
            if grid.caption_anchor is not None and grid.caption_anchor != (caption.label, caption.y):
                continue
            above = caption.y < grid.top
            # These structures require an upper caption. A closer lower title
            # cannot compete. Plain vertical grids still compete on both sides
            # because another extraction path can bind their upper caption.
            if not above and (grid.transposed or grid.scope):
                continue
            right = 2 * caption.center - caption.left
            if abs(caption.left - grid.left) > 20:
                overlap = min(right, grid.right) - max(caption.left, grid.left)
                inset = (grid.scope == "directed_protocol" and grid.left <= caption.left < right <= grid.right
                         and overlap >= .6 * (grid.right - grid.left))
                if not inset and (overlap < 0.4 * (grid.right - grid.left)
                                  or abs(caption.center - (grid.left + grid.right) / 2) > 22):
                    continue
            original_upper = caption.end_y or caption.y
            if above and grid.scope == "sigma_horizontal":
                caption = _geometry_noise_caption(caption, grid, lines)
            upper, lower = ((caption.end_y or caption.y, grid.top) if above else (grid.bottom, caption.y))
            if not 0 < lower - upper <= 35:
                continue
            intervening = [(y, line) for y, line in lines if upper < y < lower
                           and any(grid.left - 8 < w[1] < grid.right for w in line)]
            if intervening:
                if not above or len(intervening) != 1:
                    continue
                y, baseline = intervening[0]
                line = [w for w in baseline if grid.left - 8 < w[1] < grid.right]
                left, right = line[0][0], _word_right(line[-1])
                if (y - upper > 14 or not (grid.left <= left <= right <= grid.right)
                        or right - left < .35 * (grid.right - grid.left)
                        or abs((left + right) / 2 - (grid.left + grid.right) / 2) > 22
                        or any(w not in line and w[0] < right + 10 and _word_right(w) > left - 10 for w in baseline)
                        or not _GEOMETRY_HIGHLIGHT_NOTE.fullmatch(" ".join(w[3] for w in line))):
                    continue
            if page is not None:
                if obstacles is None:
                    images = getattr(page, "get_image_info", lambda: [])()
                    drawings = getattr(page, "cluster_drawings", lambda: [])()
                    obstacles = [(tuple(item["bbox"]), True) for item in images] + [(tuple(rect), False) for rect in drawings]
                obstacle_top = original_upper if above else upper
                if any(y1 - y0 > 5 and min(x1, grid.right) - max(x0, grid.left) > 10
                       and (obstacle_top + 1 < (y0 + y1) / 2 < lower - 1 if image else obstacle_top < y0 < y1 < lower)
                       for (x0, y0, x1, y1), image in obstacles):
                    continue
            links.append((gi, ci, lower - upper))
            local_captions[gi, ci] = caption

    tables = []
    for gi, ci, gap in links:
        grid, caption = grids[gi], local_captions[gi, ci]
        competitors = [(c, distance) for g, c, distance in links if (g == gi or c == ci) and (g, c) != (gi, ci)]
        if any(distance < gap - 2.1 for _, distance in competitors):
            continue
        ties = [c for c, distance in competitors if distance <= gap + 2.1]
        if ties:
            if rejected_labels is not None:
                rejected_labels.update(captions[c].label.casefold() for c in [ci, *ties])
            continue
        above = caption.y < grid.top
        if not caption.text or (above and not (grid.transposed or grid.error_annotations or grid.scope)):
            continue
        if sum(c.label.casefold() == caption.label.casefold() for c in captions) != 1:
            continue
        names = {_dataset_header(token) for token in re.findall(r"[A-Za-z][A-Za-z0-9-]*", caption.text)}
        names -= {None, "Average"}
        table = grid.table
        if grid.scope and not table.rows:
            if rejected_labels is not None:
                rejected_labels.add(caption.label.casefold())
            continue
        if grid.scope == "directed_protocol":
            page_text = " ".join(getattr(page, "get_text", lambda: "")().split())
            directions = {tuple(s.casefold() for s in match) for match in _PROTOCOL_DIRECTION.findall(page_text)}
            declared = _PROTOCOL_LOCAL_METRICS.findall(caption.text)
            source = "caption"
            if not declared and _geometry_referenced_protocol_metrics(caption, next_page):
                declared = [("PSNR (dB)", "SSIM")]
                source = "explicit next-page reference"
            labels = [text.split("(", 1)[0].strip().upper() for text in declared[0]] if len(declared) == 1 else []
            if (directions != {("training", "test")} or labels.count("SSIM") != 1 or not _bind_ordered_pairs(
                table, labels, [None if label == "SSIM" else "dB" for label in labels], "/".join(declared[0])
            )):
                if rejected_labels is not None:
                    rejected_labels.add(caption.label.casefold())
                continue
            table.parse_notes.append(f"Directed training/test protocols bound by row geometry; metric order from {source}")
        elif grid.scope == "sigma_horizontal_pair":
            if not _bind_unit_qualified_pairs(table, caption.text):
                if rejected_labels is not None:
                    rejected_labels.add(caption.label.casefold())
                continue
        elif grid.scope in {"sigma_rows", "sigma_horizontal", "sigma_repeated"}:
            metric = _CAPTION_SINGLE_METRIC.findall(caption.text)
            declared = re.match(_REPORTS_SINGLE_METRIC, caption.text, re.I) if grid.scope != "sigma_rows" else None
            if not metric and declared:
                metric = [declared[1]]
            if len(metric) != 1 or (grid.scope == "sigma_horizontal" and _UNIT_QUALIFIED_PAIR.search(caption.text)):
                if rejected_labels is not None:
                    rejected_labels.add(caption.label.casefold())
                continue
            label = metric[0].upper()
            if any(cell.value is not None and not _metric_value_ok(cell.value, label)
                   for row in table.rows for cell in row.cells):
                if rejected_labels is not None:
                    rejected_labels.add(caption.label.casefold())
                continue
            for column in table.columns:
                column.label = label
                column.raw += f" {label}"
                if declared and declared[1].upper() == label and label.startswith("PSNR") and declared[2]:
                    column.unit = "dB"
        elif grid.scope == "training_test":
            if not re.search(r"\btrain(?:ed|ing)\s+on\b", caption.text, re.I):
                if rejected_labels is not None:
                    rejected_labels.add(caption.label.casefold())
                continue
        elif grid.transposed:
            if len(names) != 1:
                continue
            dataset = next(iter(names))
            for column in table.columns:
                column.dataset = dataset
        elif not above and (not names or not names <= {column.dataset for column in table.columns}):
            continue
        notes = _caption_footnotes(caption.text)
        duplicates = {name for name, count in Counter(_geometry_method_key(r.label) for r in table.rows).items()
                      if count > 1}
        if any(r.marker and r.marker not in notes for r in table.rows
               if _geometry_method_key(r.label) in duplicates or (grid.error_annotations and r.marker == "‡")):
            continue
        table.label = caption.label
        table.caption = caption.text
        table.footnotes = notes
        if grid.scope == "sigma_rows":
            table.parse_notes.append("Dataset groups and row-level sigma bound by table rules")
        elif grid.scope == "sigma_horizontal":
            table.parse_notes.append("Dataset groups bound by horizontal rules and methods aligned to repeated numeric positions")
        elif grid.scope == "sigma_horizontal_pair":
            table.parse_notes.append("Paired metrics assigned by the caption's explicit order and units")
        elif grid.scope == "sigma_repeated":
            table.parse_notes.append("Dataset labels bound to complete caption-declared noise sequences and physical method slots")
        elif grid.scope == "training_test":
            table.parse_notes.append("Training and test datasets bound to separate metric spans")
        elif grid.transposed:
            table.parse_notes.append("Method columns bound to local numeric slots")
        elif grid.scope != "directed_protocol":
            table.parse_notes.append("Grid bound to its caption; attached percentages excluded from metric cells" if above
                                     else "Grid bound to its uniquely adjacent caption below")
        tables.append(table)
    return tables


def _geometry_sigma_slots(line: list[tuple], edges: list[float]) -> dict[int, tuple[str, float]] | None:
    """Read complete sigma expressions, including PDF words split at '='."""
    text = " ".join(w[3] for w in line)
    spans = list(re.finditer(r"\S+", text))
    if len(spans) != len(line):
        return None
    result = {}
    for match in _CONDITION.finditer(text):
        raw = match[0].lstrip()
        level = _number(match[1])
        if level is None:
            return None
        start = match.end() - len(raw)
        words = [line[i] for i, span in enumerate(spans) if span.end() > start and span.start() < match.end()]
        if not words or " ".join(w[3] for w in words).strip() != match[0].strip():
            return None
        left, right = words[0][0], 2 * words[-1][1] - words[-1][0]
        slots = [i for i, (a, b) in enumerate(zip(edges, edges[1:])) if a < left <= right < b]
        if len(slots) != 1 or slots[0] in result:
            return None
        result[slots[0]] = (raw, level[0])
    return result


def _geometry_composite_columns(
    headers: list[list[tuple]], sigma_line: list[tuple], edges: list[float], composite: list[bool]
) -> list[TableColumn | None] | None:
    conditions = _geometry_sigma_slots(sigma_line, edges)
    if not conditions or any(not composite[i] for i in conditions):
        return None

    def heading(left: float, right: float, lines: list[list[tuple]]) -> str:
        words = [w for line in lines for w in line if left < w[1] < right]
        if any(w[0] < left or 2 * w[1] - w[0] > right for w in words):
            return ""
        return " ".join(w[3] for w in words)

    # A reset starts another dataset only when the entire noise sequence repeats.
    groups: list[list[int]] = []
    for slot, (_, level) in conditions.items():
        if not groups or slot != groups[-1][-1] + 1 or level <= conditions[groups[-1][-1]][1]:
            groups.append([])
        groups[-1].append(slot)
    levels = [tuple(conditions[i][1] for i in group) for group in groups]
    if len(levels[0]) < 2 or len(set(levels)) != 1:
        return None

    columns = [None] * (len(edges) - 1)
    names = set()
    for group in groups:
        raw = heading(edges[group[0]], edges[group[-1] + 1], headers)
        dataset = _dataset_header(raw)
        if not dataset or dataset == "Average" or dataset in names:
            return None
        names.add(dataset)
        for i in group:
            columns[i] = TableColumn(label="PSNR/SSIM", dataset=dataset, raw=f"{raw} {conditions[i][0]}")
    for i, (left, right) in enumerate(zip(edges, edges[1:])):
        if i in conditions:
            continue
        raw = heading(left, right, [*headers, sigma_line])
        if composite[i]:
            dataset = _dataset_header(raw)
            if dataset and dataset not in names:
                columns[i] = TableColumn(label="PSNR/SSIM", dataset=dataset, raw=raw)
                names.add(dataset)
        else:
            metric = _canonical_metric(raw)
            if metric in {"Params", "Time", "Memory", "FLOPs", "GMACs", "MADDs"}:
                columns[i] = TableColumn(label=metric, unit=_unit(raw), raw=raw)
    return columns


_GEOMETRY_PROTOCOL = re.compile(r"\b(?:single[- ]task|single[- ]degradation|all[- ]in[- ]one) setting\b", re.I)
_GEOMETRY_NOISE_GAIN = re.compile(
    r"(?:[σ𝜎]|\bsigma)\s*=\s*(?P<level>\d+(?:\.\d+)?)\s+on\s+(?P<dataset>[A-Za-z0-9-]+)"
    r"(?:\s*\[[0-9, ]+\])?\s*,\s*(?:our\s+)?(?P<method>[A-Za-z][\w.+/-]*)\s+"
    r"(?:obtains|achieves|yields|provides)\s+(?P<gain>\d+(?:\.\d+)?)\s+dB\s+(?:gain|improvement)\s+"
    r"(?:compared to|over)\s+(?P<baseline>[A-Za-z][\w.+/-]*)",
    re.I,
)


def _geometry_method_key(name: str) -> str:
    return re.sub(r"\s*\(ours?\)$", "", _method(name).casefold())


def _geometry_pair_references(
    lines: list[tuple[float, list[tuple]]], captions: list[_GeometryCaption], index: int,
    right: float, local_caption: str,
) -> set[str]:
    """Corroborate an implicit pair with two labeled tables in the same setting."""
    protocol = _GEOMETRY_PROTOCOL.search(local_caption)
    if not protocol or index < 2 or not re.search(r"\bdB\b", local_caption, re.I):
        return set()
    if any(_METRICS[m.group(0).casefold()] not in {"PSNR", "SSIM"} for m in _METRIC_TOKEN.finditer(local_caption)):
        return set()

    title = captions[index]
    methods = []
    for j in range(index - 2, index):
        reference, next_title = captions[j:j + 2]
        setting = _GEOMETRY_PROTOCOL.search(reference.text)
        if (not setting or setting[0].casefold().replace("-", " ") != protocol[0].casefold().replace("-", " ")
                or abs(reference.left - title.left) > 15 or title.y - reference.y > 180):
            return set()
        region = [(y, [w for w in line if reference.left - 5 <= w[0] and 2 * w[1] - w[0] <= right + 8])
                  for y, line in lines if reference.y < y < next_title.y]
        headers = [(k, y, line) for k, (y, line) in enumerate(region) if line
                   and line[0][3].casefold() in {"method", "methods"} and abs(line[0][0] - reference.left) <= 15]
        if len(headers) != 1:
            return set()
        k, y, header = headers[0]
        metric_rows = [(yy, line) for yy, line in region[k + 1:] if line][:2]
        if (len(metric_rows) != 2 or metric_rows[-1][0] - y > 30
                or [row[0][3].upper() for _, row in metric_rows] != ["PSNR", "SSIM"]):
            return set()
        pairs = [[(w[1], _number(w[3])) for w in row[1:] if _clean(w[3])]
                 for _, row in metric_rows]
        if (len(pairs[0]) != len(pairs[1]) or len(pairs[0]) < 3
                or any(abs(x - other_x) > 4 or psnr is None or ssim is None
                       or not 1 < psnr[0] <= 100 or not -1 <= ssim[0] <= 1
                       for (x, psnr), (other_x, ssim) in zip(*pairs))):
            return set()
        names = {_geometry_method_key(w[3]) for w in header[1:]}
        methods.append({name for name in names if re.fullmatch(r"[a-z][a-z0-9_.+/\-]*", name)})
    return methods[0] & methods[1]


def _geometry_matches_caption_gain(table: TableBlock, reference_methods: set[str]) -> bool:
    gains = list(_GEOMETRY_NOISE_GAIN.finditer(table.caption))
    if len(gains) != 1:
        return False
    gain = gains[0]
    dataset = _dataset(gain["dataset"])
    level = float(gain["level"])
    columns = [i for i, column in enumerate(table.columns) if column.dataset == dataset
               and (condition := _CONDITION.search(column.raw)) and float(condition[1]) == level]
    model, baseline = gain["method"].casefold(), gain["baseline"].rstrip(".").casefold()
    if len(columns) != 1 or model == baseline or not {model, baseline} <= reference_methods:
        return False
    values = {}
    for name in (model, baseline):
        matches = [r.cells[columns[0]].value for r in table.rows if _geometry_method_key(r.label) == name]
        if len(matches) != 1 or matches[0] is None:
            return False
        values[name] = matches[0]
    return math.isclose(values[model] - values[baseline], float(gain["gain"]), rel_tol=0, abs_tol=0.011)


def _geometry_sigma_tables(words: list[tuple]) -> list[TableBlock]:
    """Bind composite measurements to explicit, local noise-level headers."""
    lines = _geometry_lines(words)
    captions = _geometry_captions(lines)
    result = []
    for index, title in enumerate(captions):
        if not re.search(r"\b(?:comparisons?|results?|evaluations?|performance|benchmark)\b", title.text, re.I):
            continue
        labels = re.findall(r"\b(?:PSNR(?:-Y)?|SSIM)\b", title.text, re.I)
        explicit_pair = [label.upper() for label in labels[:2]] == ["PSNR", "SSIM"]
        if labels and not explicit_pair:
            continue
        if sum(c.label == title.label for c in captions) != 1:
            continue
        stop = min((c.y for c in captions if c.y > title.y), default=math.inf)
        band = [(y, line) for y, line in lines if title.y < y < stop]
        recovered = []
        for n, (y, sigma_line) in enumerate(band[:-1]):
            if y - title.y > 75:
                break
            if len(_CONDITION.findall(" ".join(w[3] for w in sigma_line))) < 2:
                continue
            headers = [line for yy, line in band[:n] if y - yy <= 18]
            left_headers = [w for line in [*headers, sigma_line] for w in line]
            methods = [w for w in left_headers if w[3].casefold() in {"method", "methods"}]
            types = [w for w in left_headers if w[3].casefold() == "types"]
            if len(methods) != 1 or len(types) > 1:
                continue
            method = methods[0]
            if types and types[0][1] >= method[1]:
                continue
            anchor = types[0] if types else method
            if abs(title.left - anchor[0]) > 25:
                continue
            first_y, first_row = band[n + 1]
            if first_y - y > 20:
                continue
            metric = TableColumn(label="PSNR/SSIM")
            scalar = TableColumn(label="")
            measured = []
            for word in first_row:
                if word[0] <= method[1] + 15:
                    continue
                paired = "/" in word[3]
                cell = _parse_cell(word[3], metric if paired else scalar)
                if cell and cell.value is not None:
                    measured.append((word[1], paired))
            centers = [x for x, _ in measured]
            composite = [paired for _, paired in measured]
            if len(centers) < 2:
                continue
            gaps = [b - a for a, b in zip(centers, centers[1:])]
            if min(gaps) < 20 or max(gaps) > 75 or max(gaps) > 1.5 * min(gaps):
                continue
            edges = [centers[0] - gaps[0] / 2, *[(a + b) / 2 for a, b in zip(centers, centers[1:])],
                     centers[-1] + gaps[-1] / 2]
            local_caption = title.text
            reference_methods = set()
            if not explicit_pair:
                previous = title.y
                for yy, line in band[:n]:
                    if yy - previous > 14 or yy - title.y > 30:
                        break
                    local = [w for w in line if title.left - 5 <= w[0] and 2 * w[1] - w[0] <= edges[-1] + 8]
                    if not local or abs(local[0][0] - title.left) > 8:
                        break
                    local_caption += " " + " ".join(w[3] for w in local)
                    previous = yy
                reference_methods = _geometry_pair_references(lines, captions, index, edges[-1], local_caption)
                if len(reference_methods) < 2:
                    continue
            columns = _geometry_composite_columns(headers, sigma_line, edges, composite)
            if columns is None:
                continue
            chosen = [(i, col) for i, col in enumerate(columns) if col is not None]
            table = TableBlock(label=title.label, caption=local_caption, columns=[col for _, col in chosen],
                               footnotes=_caption_footnotes(local_caption))
            method_left = 2 * anchor[1] - anchor[0] + 2 if types else min(title.left, method[0]) - 5
            last = y
            for yy, line in band[n + 1:]:
                if yy - last > 22:
                    break
                label_text = " ".join(w[3] for w in line if method_left <= w[0] and 2 * w[1] - w[0] < edges[0])
                inline_marker = _INLINE_METHOD_MARKER.search(label_text)
                name = _method(_INLINE_METHOD_MARKER.sub("", label_text))
                if not re.fullmatch(r"[A-Za-z][A-Za-z0-9 ._+()/'’&-]{0,64}", name):
                    continue
                tokens = [w for w in line if edges[0] < w[1] < edges[-1]]
                buckets = [[w[3] for w in tokens if a < w[0] and 2 * w[1] - w[0] < b]
                           for a, b in zip(edges, edges[1:])]
                if sum(map(len, buckets)) != len(tokens):
                    continue
                cells = [_parse_cell(" ".join(bucket), metric if paired else scalar) if bucket else None
                         for bucket, paired in zip(buckets, composite)]
                if any(c is None or (paired and c.value is not None and not (
                    0 < c.values[0].value <= 100 and -1 <= c.values[1].value <= 1
                )) for c, paired in zip(cells, composite)):
                    continue
                last = yy
                table.rows.append(TableRow(label=name, cells=[cells[i] for i, _ in chosen],
                                           marker=inline_marker[1] if inline_marker else _method_marker(label_text)))
            if len(table.rows) >= 2 and len({r.label.casefold() for r in table.rows}) == len(table.rows):
                if not explicit_pair:
                    if not _geometry_matches_caption_gain(table, reference_methods):
                        continue
                    table.parse_notes.append("PSNR/SSIM order corroborated by local labeled tables and the caption's dB comparison")
                table.parse_notes.append("PSNR/SSIM with local noise-level headers recovered from PDF text coordinates")
                recovered.append(table)
        if len(recovered) == 1:
            result.append(recovered[0])
    return result


def _column_scope(column: TableColumn) -> tuple[str | None, str | None, float | None] | None:
    found = _CONDITION.findall(column.raw)
    literal = _number(found[0]) if len(found) == 1 else None
    if found and (literal is None or (column.noise_sigma is not None and column.noise_sigma != literal[0])):
        return None
    sigma = column.noise_sigma if column.noise_sigma is not None else literal[0] if literal else None
    return column.dataset, column.train_dataset, sigma


def _merge_geometry(existing: TableBlock, recovered: TableBlock) -> TableBlock:
    if not any(cell.value is not None or cell.values for row in existing.rows for cell in row.cells):
        return recovered.model_copy(update={
            "caption": existing.caption or recovered.caption,
            "section": existing.section,
            "footnotes": {**recovered.footnotes, **existing.footnotes},
        })
    scoped = any(c.train_dataset or c.noise_sigma is not None or _CONDITION.search(c.raw) for c in recovered.columns)
    if not scoped and (any(c.dataset or c.train_dataset or c.noise_sigma is not None or _CONDITION.search(c.raw)
                           for c in existing.columns) or {c.label for c in existing.columns} != {"PSNR", "SSIM"}):
        return existing
    conflict = existing.model_copy(update={
        "rows": [],
        "parse_notes": [*existing.parse_notes, "Markdown and geometry do not uniquely agree on scoped measurements"],
    }) if scoped else existing
    if any(len(row.cells) != len(existing.columns) for row in existing.rows):
        return conflict
    old_scopes = [_column_scope(c) for c in existing.columns]
    new_scopes = [_column_scope(c) for c in recovered.columns]
    if scoped and (None in old_scopes or None in new_scopes):
        return conflict

    def row_key(row: TableRow) -> tuple[str, str | None]:
        return (_geometry_method_key(row.label) if scoped else row.label.casefold(), row.marker)

    old_rows = {row_key(row): row for row in existing.rows}
    recovered_rows = {row_key(row): row for row in recovered.rows}
    if len(old_rows) != len(existing.rows) or len(recovered_rows) != len(recovered.rows):
        return conflict
    shared = old_rows.keys() & recovered_rows.keys()
    if not shared:
        return conflict

    mapping: dict[int, int] = {}
    for i, column in enumerate(existing.columns):
        old_cells = [row.cells[i] for row in existing.rows]
        if not any(cell.value is not None or cell.values or cell.marker for cell in old_cells) and not column.unit:
            continue  # The renderer can create empty columns with fragments of the header.
        observed = [(name, old_rows[name].cells[i]) for name in shared if old_rows[name].cells[i].value is not None]
        if not observed or any(cell.values for cell in old_cells):
            return conflict
        matches = []
        for j, candidate in enumerate(recovered.columns):
            if candidate.label != column.label:
                continue
            if scoped and any(old is not None and old != new for old, new in zip(old_scopes[i], new_scopes[j])):
                continue
            pairs = [(cell, recovered_rows[name].cells[j]) for name, cell in observed]
            if all(a.value == b.value and (
                not (column.unit or a.unit) or not (candidate.unit or b.unit)
                or (column.unit or a.unit) == (candidate.unit or b.unit)
            ) for a, b in pairs):
                matches.append(j)
        if len(matches) != 1 or matches[0] in mapping:
            return conflict
        mapping[matches[0]] = i

    mapped_positions = sorted(mapping)
    if not mapping or [mapping[j] for j in mapped_positions] != sorted(mapping.values()):
        return conflict
    if (not scoped and [c.label for c in existing.columns] == [c.label for c in recovered.columns]
            and all(j == i for j, i in mapping.items())):
        mapping = {j: j for j in range(len(recovered.columns))}
    columns = list(recovered.columns)
    for j, i in mapping.items():
        old, new = existing.columns[i], columns[j]
        if scoped:
            columns[j] = new.model_copy(update={"unit": old.unit or new.unit})
        else:
            columns[j] = old.model_copy(update={"dataset": new.dataset})
    rows = []
    for name, row in old_rows.items():
        match = recovered_rows.get(name)
        cells = list(match.cells) if match else [TableCell() for _ in columns]
        for j, i in mapping.items():
            cell = row.cells[i]
            if scoped and match is None and cell.value is not None and old_scopes[i] != new_scopes[j]:
                return conflict
            if not scoped or cell.value is not None or cell.values or cell.marker:
                cells[j] = cell
        rows.append(row.model_copy(update={"label": match.label if scoped and match else row.label, "cells": cells}))
    rows.extend(row for name, row in recovered_rows.items() if name not in old_rows)
    return existing.model_copy(update={
        "columns": columns, "rows": rows,
        "caption": existing.caption or recovered.caption,
        "footnotes": {**recovered.footnotes, **existing.footnotes},
        "parse_notes": [*existing.parse_notes, *recovered.parse_notes],
    })


def _geometry_fallback(path: str, tables: list[PdfTable]) -> list[PdfTable]:
    try:
        import pymupdf
        with pymupdf.open(path) as pdf:
            for pi, page in enumerate(pdf):
                txt = page.get_text()
                protocol = "protocol" in txt.casefold()
                if "table" not in txt.casefold() or (not protocol and "PSNR" not in txt and "SSIM" not in txt):
                    continue
                words = page.get_text("words")
                conditioned = _geometry_sigma_tables(words) if _CONDITION.search(txt) else []
                rejected_labels: set[str] = set()
                next_page = pdf[pi + 1] if protocol and pi + 1 < len(pdf) else None
                positioned = _geometry_positioned_tables(words, page=page, next_page=next_page, rejected_labels=rejected_labels)
                for existing in tables:
                    if existing.page_index == pi and existing.table.label.casefold() in rejected_labels:
                        existing.table = existing.table.model_copy(update={
                            "rows": [],
                            "parse_notes": [*existing.table.parse_notes, "caption and grid are not unique near neighbors"],
                        })
                for block in [*positioned, *_geometry_tables(words), *conditioned]:
                    if block.label.casefold() in rejected_labels:
                        continue
                    old = [n for n, item in enumerate(tables)
                           if item.page_index == pi and item.table.label.casefold() == block.label.casefold()]
                    item = PdfTable(pi, f"p.{pi+1}", block)
                    if not old:
                        tables.append(item)
                    elif len(old) == 1:
                        existing = tables[old[0]].table
                        merged = _merge_geometry(existing, block)
                        if merged is not existing:
                            tables[old[0]] = PdfTable(pi, tables[old[0]].page_label, merged)
                            if existing.rows and not merged.rows:
                                rejected_labels.add(block.label.casefold())
    except (ImportError, OSError, RuntimeError, ValueError):
        pass  # Keep Markdown output if coordinate fallback cannot read the PDF.
    return tables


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

    table = TableBlock(label=label, caption=caption, footnotes=_caption_footnotes(caption))
    if not caption:
        table.parse_notes.append("no caption")
    transposed = _parse_transposed_methods(header, body, table)
    if transposed is not None:
        return transposed
    if not any(_canonical_metric(cell) or _dataset_header(cell) for cell in header):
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


_TRANSPOSED_METRIC = re.compile(r"(PSNR(?:-Y)?|SSIM|LPIPS)(?:\s*\((dB)\))?", re.I)
_TRANSPOSED_METHOD = re.compile(r"[A-Za-z][A-Za-z0-9_.+/\- ]{0,44}(?:\s*\(Ours\))?", re.I)


def _parse_transposed_methods(
    header: list[str], body: list[list[str]], table: TableBlock
) -> TableBlock | None:
    """Rotate only an explicit, rectangular Method × metric grid.

    Distinguish it from the usual vertical layout by exact metric names at
    the start of body rows, never by the density of the numbers.
    """
    if len(header) < 3 or _clean(header[0]).casefold() not in {"method", "methods"}:
        return None
    if not any(row and _TRANSPOSED_METRIC.fullmatch(_clean(row[0]).strip("_ ")) for row in body):
        return None

    def reject() -> TableBlock:
        table.parse_notes.append("ambiguous transposed method table; table skipped")
        return table

    methods = [_method(cell) for cell in header[1:]]
    identities = [re.sub(r"\s*\(ours\)$", "", name.casefold()) for name in methods]
    if (len(set(identities)) != len(methods)
        or any(not _TRANSPOSED_METHOD.fullmatch(name) or _canonical_metric(name) or _dataset(name)
               for name in methods)):
        return reject()

    columns: list[TableColumn] = []
    matrix: list[list[TableCell]] = []
    seen: set[str] = set()
    for row in body:
        if len(row) != len(header):
            return reject()
        metric = _TRANSPOSED_METRIC.fullmatch(_clean(row[0]).strip("_ "))
        if not metric:
            return reject()
        label = metric.group(1).upper()
        if label in seen or (metric.group(2) and not label.startswith("PSNR")):
            return reject()
        seen.add(label)
        column = TableColumn(label=label, raw=row[0], unit="dB" if metric.group(2) else None)
        cells: list[TableCell] = []
        for raw in row[1:]:
            cell = _parse_cell(raw, column)
            if cell is None:
                return reject()
            cells.append(cell)
        columns.append(column)
        matrix.append(cells)

    table.columns = columns
    for n, (name, raw) in enumerate(zip(methods, header[1:])):
        marker = _METHOD_MARKER.search(_clean(raw).replace("_", " "))
        table.rows.append(TableRow(
            label=name,
            cells=[row[n] for row in matrix],
            marker=(marker.group(1) or marker.group(2)) if marker else None,
        ))
    table.parse_notes.append("normalized explicit methods-in-columns grid")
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
        dataset = _dataset_header(raw)
        if metric is None and caption_metric and dataset:
            metric = caption_metric
            columns.append(
                TableColumn(
                    label=metric,
                    unit=None,
                    raw=raw,
                    dataset=dataset,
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
        direct = _dataset_header(fragment)
        if direct:
            spans[index] = direct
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
    return TableRow(label=method, cells=row_cells, marker=_method_marker(raw_method))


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


def _method_marker(raw: str) -> str | None:
    match = _METHOD_MARKER.search(_clean(raw).replace("_", " "))
    return (match.group(1) or match.group(2)) if match else None


def _caption_footnotes(caption: str) -> dict[str, str]:
    footnotes = {}
    ambiguous = set()
    for sentence in re.split(r"(?<=[.!?])\s+", caption):
        note = re.match(r"^_?(?:\(([†‡*∗])\)|([†‡*∗]))_?\s+(?:denotes?|indicates?|marks?|means?)\b", sentence, re.I)
        reverse = re.search(r"\b(?:denoted|marked|indicated)\s+(?:by|with)\s+(?:the\s+)?(?:symbol\s+)?"
                            r"_?\(?([†‡*∗])\)?_?(?=[\s.,;:]|$)", sentence, re.I)
        marker = (note[1] or note[2]) if note else reverse[1] if reverse else None
        if not marker or marker in ambiguous:
            continue
        definition = sentence.replace("_", "").strip()
        if marker in footnotes and footnotes[marker] != definition:
            ambiguous.add(marker)
            del footnotes[marker]
        else:
            footnotes[marker] = definition
    return footnotes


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
    if re.search(r"\bms\b", text):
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


_TASK_DATASET_HEADER = re.compile(
    r"(?:(?:dehazing|deraining|denoising|deblurring|desnowing|low-light enh(?:ancement|\.))\s+)?"
    r"on\s+(.+?)(?:\s+(?:dataset|benchmark))?",
    re.IGNORECASE,
)
_COMPOSITE_DATASET_NAMES = {"house": "House", "barbara": "Barbara", "snow100k": "Snow100K"}


def _dataset_header(raw: str) -> str | None:
    text = _clean(raw)
    match = _TASK_DATASET_HEADER.fullmatch(text)
    name = re.sub(r"\[\d+(?:\s*,\s*\d+)*\]", "", match.group(1) if match else text).strip()
    return _dataset(name) or _GEOMETRY_DATASETS.get(name.casefold()) or _COMPOSITE_DATASET_NAMES.get(name.casefold())

"""HTML table parsing: caption, columns, rows, units and footnote markers.

Why a second parser instead of teaching `html.py` about tables: a table is not a
block of prose. Flattening `<td>` cells into text loses which number belongs to
which method and metric — the exact relation a question like "is A faster than B
on PSNR-Y?" needs. This module keeps the grid; `html.py` keeps the prose.

Only real HTML tables are handled (no PDF): a PDF's table is a drawing, and
guessing its grid from glyph positions is a different, much larger problem.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from html import unescape
from html.parser import HTMLParser

from research_os.domain.models import TableBlock, TableCell, TableColumn, TableRow, TableValue

_HEADING_TAGS = frozenset({"h1", "h2", "h3", "h4", "h5", "h6"})
_SKIP_TAGS = frozenset({"script", "style", "noscript", "svg", "annotation"})
_FOOTNOTE_MARKERS = "†‡*∗"
_MARKER_RE = re.compile(rf"([{re.escape(_FOOTNOTE_MARKERS)}])")
# A number must start at a token boundary: "Snow100K" is a dataset name, not
# the value 100. The lookbehind rejects a digit glued to a preceding letter.
_NUMBER = re.compile(r"(?<![\w.])[−-]?(\d+(?:,\d{3})*(?:\.\d+)?)")
_RANGE = re.compile(r"\d\s*(?:[-–—]|to)\s*\d")
_UNIT_PAREN = re.compile(r"^(?P<label>.+?)\s*\(\s*(?P<unit>[^()]+?)\s*\)\s*$")
_TABLE_LABEL = re.compile(r"^(?:table|tab\.?)\s*([0-9]+[A-Za-z]?(?:\.\d+)?)\s*[:.]?\s*(.*)$", re.IGNORECASE)
_ARROW = re.compile(r"[\^↑↓→←]+")


@dataclass
class _Cell:
    text: str = ""
    marker: str = ""
    is_header: bool = False
    colspan: int = 1
    # A colspan slot filled by repeating the spanning cell's text. Headers need
    # that repetition to name every sub-column; a data row must not emit the
    # same value once per slot.
    virtual: bool = False


@dataclass
class ParsedTables:
    tables: list[TableBlock] = field(default_factory=list)
    # (start, end) character spans of every outermost <table> element, used to
    # keep the prose parser from turning cells into fake evidence.
    spans: list[tuple[int, int]] = field(default_factory=list)


def _collapse(text: str) -> str:
    return " ".join(unescape(text).split())


def _split_unit(raw: str) -> tuple[str, str | None]:
    """`Runtime (ms)` -> ("Runtime", "ms"); `PSNR-Y↑` -> ("PSNR-Y", None)."""
    text = _ARROW.sub("", _collapse(raw)).strip()
    match = _UNIT_PAREN.match(text)
    if match:
        return match.group("label").strip(), match.group("unit").strip()
    return text, None


_DECIMAL = re.compile(r"\d+\.\d+")


def _has_decimal(text: str) -> bool:
    """A measurement usually has a decimal; header labels rarely do.

    Using `_cell_value` alone read "RTX 4090" and "360p" as numbers, so a
    two-level header looked like the first data row.
    """
    return bool(_DECIMAL.search(text))


def _cell_value(text: str) -> tuple[float | None, str]:
    """One number, or no number. A range and a dash are not measurements."""
    cleaned = text.replace("−", "-").replace("–", "-").strip()
    if not cleaned or cleaned in {"—", "-", "N/A", "n/a"}:
        return None, cleaned
    # `↓ 80%` is a relative change, not a measurement. Keeping the 80 would let
    # the "Ours vs. baseline" row become a result row.
    if "↓" in cleaned or "↑" in cleaned:
        return None, cleaned
    # `31.11 ± 0.2` is a value plus an uncertainty, not the number 31.11. Keeping
    # the first half would make an error bar look like a measurement.
    if "±" in cleaned:
        return None, cleaned
    if _RANGE.search(cleaned):
        return None, cleaned
    match = _NUMBER.search(cleaned)
    if not match:
        return None, cleaned
    try:
        return float(match.group(1).replace(",", "")), cleaned
    except ValueError:
        return None, cleaned


def _row_marker(text: str) -> tuple[str, str]:
    """Separate a leading/trailing footnote marker from the row label."""
    match = _MARKER_RE.search(text)
    if not match:
        return text.strip(), ""
    marker = match.group(1)
    return _MARKER_RE.sub("", text).strip(), marker


def _composite_values(text: str, column_label: str, caption: str) -> list[TableValue]:
    """Split a multi-number cell whose sub-metrics are named by the caption.

    Recognised shapes (both from the FReSH-IR Table 1):
      - "3.46/8.32/11.42" under "Computational Cost" -> Params M, MACs G, Runtime ms
      - "31.11/0.90" under a dataset column, caption "PSNR-Y (dB) / SSIM" ->
        PSNR-Y dB, SSIM
    Anything else stays unsplit: inventing a metric for the second number would
    be worse than leaving it out.
    """
    parts = [part.strip() for part in text.split("/")]
    if len(parts) < 2:
        return []
    numbers = [_cell_value(part)[0] for part in parts]
    if any(number is None for number in numbers):
        return []

    lower_caption = caption.lower()
    lower_column = column_label.lower()
    if ("computational cost" in lower_column or ("params" in lower_caption and "macs" in lower_caption)) and len(parts) == 3:
        return [
            TableValue(label="Params", value=numbers[0], unit="M"),
            TableValue(label="MACs", value=numbers[1], unit="G"),
            TableValue(label="Runtime", value=numbers[2], unit="ms"),
        ]
    if "psnr" in lower_caption and "ssim" in lower_caption and len(parts) == 2:
        unit = "dB" if "db" in lower_caption else None
        return [
            TableValue(label="PSNR-Y", value=numbers[0], unit=unit),
            TableValue(label="SSIM", value=numbers[1]),
        ]
    return []


def _classes(attrs: list[tuple[str, str | None]]) -> set[str]:
    raw = dict(attrs).get("class", "") or ""
    return set(raw.split())


def _is_tabular_container(tag: str, classes: set[str]) -> bool:
    """`<table>` and LaTeXML's `<span class="ltx_tabular">` are both tables.

    LaTeXML emits a bare `tabular` environment as a span, not a table: several
    real papers therefore kept their result tables out of the evidence chain
    while Table 1 (a float) came through. The grid is the same; only the tag
    differs.
    """
    return tag == "table" or "ltx_tabular" in classes


def _is_row(tag: str, classes: set[str]) -> bool:
    return tag == "tr" or "ltx_tr" in classes


def _is_cell(tag: str, classes: set[str]) -> bool:
    return tag in ("td", "th") or "ltx_td" in classes or "ltx_th" in classes


def _cell_is_header(tag: str, classes: set[str]) -> bool:
    return tag == "th" or "ltx_th" in classes


# HTML void elements never get an end tag. Pushing one onto the table stack
# would leave `</table>` unable to match the container, and the table would
# swallow the rest of the document.
_VOID_TAGS = {
    "area",
    "base",
    "br",
    "col",
    "embed",
    "hr",
    "img",
    "input",
    "link",
    "meta",
    "param",
    "source",
    "track",
    "wbr",
}


class _TableParser(HTMLParser):
    """Collects outermost tables, headings (for section) and footnote notes."""

    def __init__(self, raw: str) -> None:
        super().__init__(convert_charrefs=True)
        self.raw = raw
        self._line_starts = [0] + [i + 1 for i, ch in enumerate(raw) if ch == "\n"]
        self._skip_depth = 0
        self._heading_depth = 0
        self._heading_buffer: list[str] = []
        self._section: str | None = None
        self._last_caption = ""
        self._caption_stack: list[str] = []
        self._caption_buffer: list[str] = []
        # A LaTeXML table often puts its caption *after* </table>, inside the
        # enclosing <figure>. Wait for the next figcaption and attach only if it
        # names a table; otherwise it is a figure caption for the prose pass.
        self._caption_wait_table: TableBlock | None = None
        self._caption_target: TableBlock | None = None
        self._meta_table: TableBlock | None = None
        self._skip_table = False

        self._table_start = 0
        # Open elements inside a table, with the role each plays. End tags in
        # HTML carry no attributes, so a span-based LaTeXML table cannot tell a
        # cell's closing </span> from its row's except by the stack that opened
        # them.
        self._elements: list[tuple[str, str]] = []
        self._tables: list[TableBlock] = []
        self._spans: list[tuple[int, int]] = []
        self._caption: list[str] = []
        self._in_caption = False
        self._rows: list[list[_Cell]] = []
        self._row: list[_Cell] = []
        self._cell: _Cell | None = None
        self._in_sup = False
        self._marker_buffer: list[str] = []
        self._outside_text = ""
        self._footnote_from = 0
        self._footnote_table: TableBlock | None = None
        self._pending: list[TableBlock] = []

    # -- positions -----------------------------------------------------------
    def _offset(self) -> int:
        line, column = self.getpos()
        if 1 <= line <= len(self._line_starts):
            return min(self._line_starts[line - 1] + column, len(self.raw))
        return len(self.raw)

    # -- parser hooks --------------------------------------------------------
    def handle_starttag(self, tag: str, attrs) -> None:
        if tag in _SKIP_TAGS:
            self._skip_depth += 1
            return
        classes = _classes(attrs)
        if (
            self._caption_wait_table is not None
            and not _is_tabular_container(tag, classes)
            and tag not in ("figcaption", "div")
            and not any("caption" in name.lower() for name in classes)
        ):
            # Prose began before a caption did; this table has no trailing caption.
            self._caption_wait_table = None
        if not self._elements and _is_tabular_container(tag, classes):
            self._flush_footnotes()
            self._flush_table_meta()
            self._begin_table(attrs)
            self._elements.append((tag, "container"))
            return
        if self._elements:
            if tag in _VOID_TAGS:
                self._table_tag_start(tag, attrs, classes, "other")
                return
            if _is_row(tag, classes):
                role = "row"
            elif _is_cell(tag, classes):
                role = "cell"
            else:
                role = "other"
            self._elements.append((tag, role))
            self._table_tag_start(tag, attrs, classes, role)
            return
        if tag in _HEADING_TAGS:
            self._heading_depth += 1
            self._heading_buffer = []
            return
        if tag == "figcaption" or any("caption" in name.lower() for name in classes):
            if self._caption_wait_table is not None:
                self._caption_target = self._caption_wait_table
                self._caption_wait_table = None
            self._caption_stack.append(tag)
            self._caption_buffer = []

    def handle_endtag(self, tag: str) -> None:
        if tag in _SKIP_TAGS:
            self._skip_depth = max(0, self._skip_depth - 1)
            return
        if self._elements:
            if self._elements[-1][0] == tag:
                _, role = self._elements.pop()
            else:
                # A stray end tag inside a table must not tear the table down.
                role = "other"
            self._table_tag_end(tag, role)
            return
        if tag in _HEADING_TAGS and self._heading_depth:
            self._heading_depth = max(0, self._heading_depth - 1)
            text = _collapse("".join(self._heading_buffer))
            if text:
                self._section = text
            self._heading_buffer = []
            return
        if self._caption_stack and tag == self._caption_stack[-1]:
            self._caption_stack.pop()
            text = _collapse("".join(self._caption_buffer))
            target = self._caption_target
            self._caption_target = None
            if text:
                # A trailing caption belongs to the table that just closed. If it
                # also stayed in `_last_caption`, the next layout table would
                # inherit "Table 5" and appear as a duplicate table 5.
                if target is not None:
                    if _TABLE_LABEL.match(text):
                        target.caption = text
                        target.parse_notes = [
                            note for note in target.parse_notes if note != "no caption"
                        ]
                else:
                    self._last_caption = text
            self._caption_buffer = []

    def handle_data(self, data: str) -> None:
        if self._skip_depth:
            return
        if self._elements:
            if self._in_sup:
                self._marker_buffer.append(data)
            elif self._in_caption:
                self._caption.append(data)
            elif self._cell is not None:
                self._cell.text += data
            return
        if self._heading_depth:
            self._heading_buffer.append(data)
            return
        if self._caption_stack:
            self._caption_buffer.append(data)
            return
        self._outside_text += data

    # -- table internals -----------------------------------------------------
    def _begin_table(self, attrs: list[tuple[str, str | None]]) -> None:
        self._table_start = self._offset()
        self._caption = []
        self._in_caption = False
        self._rows = []
        self._row = []
        self._cell = None
        classes = dict(attrs).get("class", "") or ""
        # LaTeXML represents an equation as a table. It has no rows to read and
        # its equation number "(1)" is not a measurement.
        self._skip_table = "ltx_equation" in classes or "ltx_eqn_table" in classes
        caption = self._last_caption if self._looks_like_table_caption(self._last_caption) else ""
        self._last_caption = ""
        self._pending.append(TableBlock(label="", caption=caption, section=self._section))

    def _table_tag_start(
        self, tag: str, attrs, classes: set[str], role: str
    ) -> None:
        if role == "row":
            self._flush_cell()
            self._flush_row()
        elif role == "cell":
            self._flush_cell()
            colspan = 1
            for name, value in attrs:
                if name == "colspan" and value and value.isdigit():
                    colspan = max(1, int(value))
            self._cell = _Cell(
                is_header=_cell_is_header(tag, classes), colspan=colspan
            )
        elif tag == "caption":
            self._flush_cell()
            self._in_caption = True
            self._caption = []
        elif tag == "sup":
            self._in_sup = True
            self._marker_buffer = []
        elif tag == "br" and self._cell is not None:
            self._cell.text += " "

    def _table_tag_end(self, tag: str, role: str) -> None:
        if role == "cell":
            self._flush_cell()
        elif role == "row":
            self._flush_cell()
            self._flush_row()
        elif role == "container":
            self._end_table()
        elif tag == "caption":
            self._in_caption = False
        elif tag == "sup":
            self._in_sup = False
            marker = _collapse("".join(self._marker_buffer))
            if marker:
                if self._cell is not None:
                    self._cell.marker = (self._cell.marker + marker).strip()
                else:
                    self._caption.append(f" {marker}")

    def _flush_cell(self) -> None:
        if self._cell is None:
            return
        self._cell.text = _collapse(self._cell.text)
        # Keep an explicitly opened but empty cell: a blank top-left corner in a
        # two-level header is a column position, not something to drop. Dropping
        # it shifts every following header one column left.
        self._row.append(self._cell)
        self._cell = None

    def _flush_row(self) -> None:
        if self._row:
            self._rows.append(self._row)
        self._row = []

    def _end_table(self) -> None:
        table = self._pending.pop() if self._pending else TableBlock(label="")
        skip = self._skip_table
        self._skip_table = False
        self._flush_cell()
        self._flush_row()
        table.caption = table.caption or _collapse("".join(self._caption))
        end = self._offset()
        close = self.raw.find(">", end)
        self._spans.append((self._table_start, (close + 1) if close >= 0 else end))
        if skip:
            return
        self._build_grid(table)
        # A <table> used to lay out a teaser image or an equation is not a data
        # table. It has no caption and no number; keeping it would create a
        # phantom "Table 1" before the paper's real Table 1.
        has_number = any(
            cell.value is not None for row in table.rows for cell in row.cells
        )
        if not table.caption and not has_number:
            return
        self._tables.append(table)
        self._meta_table = table
        # Footnotes arrive *after* the table, so they cannot be read here: settle
        # them when the next table starts or when the document ends.
        self._footnote_table = table
        self._footnote_from = len(self._outside_text)
        # A LaTeXML caption also arrives after </table>. Wait for it before
        # assigning a label, otherwise the real "Table 1: ..." is never read.
        self._caption_wait_table = table

    def _flush_footnotes(self) -> None:
        table = self._footnote_table
        if table is None:
            return
        tail = self._outside_text[self._footnote_from :]
        for line in tail.splitlines():
            stripped = line.strip()
            if not stripped or stripped[0] not in _FOOTNOTE_MARKERS:
                continue
            marker = stripped[0]
            note = _collapse(stripped[1:]).lstrip(":.- ")
            if note and marker not in table.footnotes:
                table.footnotes[marker] = note
        self._footnote_table = None

    def _looks_like_table_caption(self, text: str) -> bool:
        return bool(_TABLE_LABEL.match(text))

    def _apply_caption(self, table: TableBlock) -> None:
        caption = table.caption
        match = _TABLE_LABEL.match(caption)
        if match:
            table.label = f"Table {match.group(1)}"
            table.caption = match.group(2).strip()
        else:
            table.label = f"Table {len(self._tables)}"
            if caption:
                table.parse_notes.append("caption did not name a table number; label inferred")
            else:
                table.parse_notes.append("no caption")
        self._assign_composite_values(table)

    def _assign_composite_values(self, table: TableBlock) -> None:
        """Split `31.11/0.90` into PSNR-Y and SSIM using the caption.

        The caption is the only place that says what the slashes mean. Without
        it the second number has no metric and must not become one.
        """
        caption = table.caption.lower()
        for row in table.rows:
            for index, cell in enumerate(row.cells):
                # `TableRow.cells` already excludes the row label, so cell 0 is
                # metric column 0 (not column 1).
                column_label = table.columns[index].label if index < len(table.columns) else ""
                values = _composite_values(cell.text, column_label, caption)
                if values:
                    cell.values = values
                    cell.value = values[0].value
                    cell.unit = values[0].unit

    def _build_grid(self, table: TableBlock) -> None:
        rows = [row for row in self._rows if any(cell.text or cell.marker for cell in row)]
        if not rows:
            table.parse_notes.append("table has no rows")
            return

        # A colspan cell occupies several logical slots. Expand it before header
        # detection and row/column lookup; otherwise every cell after it shifts
        # one column left and its value is attached to the wrong metric.
        expanded: list[list[_Cell]] = []
        has_colspan = False
        for row in rows:
            logical: list[_Cell] = []
            for cell in row:
                has_colspan = has_colspan or cell.colspan > 1
                logical.append(cell)
                for _ in range(max(cell.colspan, 1) - 1):
                    logical.append(
                        _Cell(
                            text=cell.text,
                            is_header=cell.is_header,
                            virtual=True,
                        )
                    )
            expanded.append(logical)
        rows = expanded
        if has_colspan:
            table.parse_notes.append("colspan cells expanded before column lookup")

        header_rows: list[list[_Cell]] = []
        for position, row in enumerate(rows):
            non_empty = [cell for cell in row if cell.text]
            if not non_empty:
                break
            if all(cell.is_header for cell in non_empty):
                header_rows.append(row)
                continue
            # LaTeXML often emits <td> for header rows, and a two-level header
            # puts the group name ("RTX 4090", colspan 5) above the per-column
            # labels ("360p", "720p", ...). Both rows carry no numbers, so read
            # them as headers instead of treating the group row as the only one.
            has_number = any(_has_decimal(cell.text) for cell in row if cell.text)
            later_number = any(
                _has_decimal(cell.text)
                for later in rows[position + 1 :]
                for cell in later
                if cell.text
            )
            if not has_number and later_number:
                header_rows.append(row)
                continue
            break

        width = max(len(row) for row in rows)
        columns: list[TableColumn] = []
        for index in range(1, width):
            parts: list[str] = []
            for header in header_rows:
                if index < len(header) and header[index].text:
                    text = header[index].text.strip()
                    if text and (not parts or parts[-1] != text):
                        parts.append(text)
            raw = " ".join(parts)
            label, unit = _split_unit(raw) if raw else ("", None)
            if not label:
                label = f"Column {index}"
                table.parse_notes.append(f"column {index} has no header")
            columns.append(TableColumn(label=label, unit=unit, raw=raw or label))
        table.columns = columns

        body = rows[len(header_rows):] if header_rows else rows
        previous_label = ""
        for row_index, row in enumerate(body):
            if not row:
                continue
            label = row[0].text or previous_label
            marker = row[0].marker
            label, inline_marker = _row_marker(label)
            # LaTeXML leaves the citation in the row label ("AdaIR† [10]").
            # It is provenance for the method name, not part of the method name.
            label = re.sub(r"\s*\[\d+\]\s*", " ", label).strip()
            marker = marker or inline_marker
            if not label:
                table.parse_notes.append(f"row {row_index} has no label; skipped")
                continue
            previous_label = label
            if marker:
                label = f"{label}{marker}"

            # A row whose only content is a marker-led note is a footnote, not a
            # method. Treating it as a row would emit "† Data from [18] | 11.42".
            if len([cell for cell in row if cell.text]) == 1 and row[0].text.strip().startswith(tuple(_FOOTNOTE_MARKERS)):
                continue

            cells: list[TableCell] = []
            for column_index, column in enumerate(columns, start=1):
                cell = row[column_index] if column_index < len(row) else _Cell()
                if cell.virtual:
                    # Keep the slot so later cells stay on their column, but do
                    # not repeat the spanning value as a second measurement.
                    cells.append(TableCell(text="", value=None, unit=None))
                    continue
                value, text = _cell_value(cell.text) if cell.text else (None, "")
                unit = None
                if value is not None:
                    if column.unit:
                        unit = column.unit
                    elif "%" in text:
                        unit = "%"
                cells.append(
                    TableCell(
                        text=text,
                        value=value,
                        unit=unit,
                        marker=cell.marker or None,
                        colspan=cell.colspan,
                    )
                )
            table.rows.append(TableRow(label=label, cells=cells, marker=marker or None))

        if not any(cell.value is not None for row in table.rows for cell in row.cells):
            table.parse_notes.append("no numeric cell in any data row")

    def _flush_table_meta(self) -> None:
        table = self._meta_table
        if table is None:
            return
        self._meta_table = None
        self._apply_caption(table)

    # -- entry point ---------------------------------------------------------
    def parse(self) -> ParsedTables:
        self.feed(self.raw)
        self.close()
        if self._elements:
            self._end_table()
        self._flush_footnotes()
        self._flush_table_meta()
        return ParsedTables(tables=self._tables, spans=self._spans)


def parse_tables(raw_html: str) -> ParsedTables:
    return _TableParser(raw_html).parse()


def strip_tables(raw_html: str, spans: list[tuple[int, int]]) -> str:
    """Blank out every table span, preserving line breaks and offsets.

    The prose parser must not see `<td>` text: one real table otherwise becomes
    dozens of fake one-word blocks, and those blocks are exactly what evidence
    extraction used to turn into claims.
    """
    if not spans:
        return raw_html
    chars = list(raw_html)
    for start, end in spans:
        for index in range(max(0, start), min(len(chars), end)):
            if chars[index] != "\n":
                chars[index] = " "
    return "".join(chars)

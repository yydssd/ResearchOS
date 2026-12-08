"""Opt-in visual evidence briefing. No parser, OCR, or prose fallback."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import re
from urllib.parse import quote, urlsplit

import pymupdf


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _box(raw: object) -> pymupdf.Rect:
    if not isinstance(raw, list) or len(raw) != 4 or any(
        type(n) not in (int, float) or not math.isfinite(n) for n in raw
    ):
        raise ValueError("Invalid evidence rectangle.")
    box = pymupdf.Rect(raw)
    if box.is_empty:
        raise ValueError("Empty evidence rectangle.")
    return box


def _label(s: str) -> str:
    return re.sub(r"([\\\x60*_\[\]<>|!])", r"\\\1", " ".join(s.split()))


def _source_link(source, physical_page: int) -> str:
    url = source.pdf_url or source.url or ""
    try:
        parsed = urlsplit(url)
    except ValueError:
        return ""
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return ""
    safe = quote(url.split("#")[0], safe=":/?&=%+@.,;~-_")
    return f" · [Source](<{safe}#page={physical_page}>)"


def _read_cell(page, table_box, row: dict) -> str | None:
    """Verify the reviewed visual reading using only the declared table region."""
    cell_box = _box(row["pdf_rect"])
    center = (cell_box.tl + cell_box.br) / 2
    if center not in table_box:
        raise ValueError("Referenced cell is outside its table.")
    cell_box &= table_box  # A tolerance window can graze the crop edge.
    # The coordinates describe glyph centers, not a glyph clipping window.
    raw = " ".join(
        w[4]
        for w in page.get_text("words", clip=table_box, sort=True)
        if pymupdf.Point((w[0] + w[2]) / 2, (w[1] + w[3]) / 2) in cell_box
    )
    if raw != row["shown"]:
        return None
    if raw in {"", "-", "–", "—", "−"}:
        return "not reported"
    return raw if re.fullmatch(r"[+−-]?(?:\d+(?:\.\d+)?|\.\d+)%?", raw) else None


def _selector(raw: str) -> tuple[str, str, str, str, str]:
    parts = tuple(s.strip().casefold() for s in raw.split(":"))
    if len(parts) == 4:
        parts += ("",)
    if len(parts) != 5 or not all(parts[:4]):
        raise ValueError("Cell must be CARD:METHOD:DATASET:METRIC[:CONDITION].")
    return parts


def build_visual_brief(graph, manifest_path: Path, output: Path, cells: list[str]) -> str:
    """Build a Markdown briefing and PNG assets from a reviewed crop manifest.

    Manifest paths and prose are never read. Each crop is regenerated from the
    exact local PDF registered on this run and verified against the manifest.
    No numbers are transcribed unless the caller requests an unambiguous cell.
    """
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    cards = manifest["cards"]
    if not isinstance(cards, list) or not cards:
        raise ValueError("The screenshot manifest needs at least one table.")
    requested = dict.fromkeys(map(_selector, cells))
    seen = set()
    matched = set()
    rendered_assets = {}
    source_index = {}
    needed = {card["source_sha256"] for card in cards}
    for source in graph.sources:
        if not source.local_path:
            continue
        path = Path(source.local_path)
        if path.suffix.casefold() != ".pdf" or not path.is_file():
            continue
        data = path.read_bytes()
        digest = _sha(data)
        if digest in needed and digest not in source_index:
            source_index[digest] = (source, data)

    table_lines = ["# Original Table Evidence", "", f"Research question: {_label(graph.question_text)}", "",
                   "Screenshots use reviewed table regions. No values are taken from the paper body.", ""]
    cell_lines = []
    for card in cards:
        name, digest = card["id"], card["source_sha256"]
        if not isinstance(name, str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]*", name) or name in seen:
            raise ValueError("Each screenshot card needs a unique lowercase ID.")
        seen.add(name)
        if digest not in source_index:
            raise ValueError(f"{name}: original PDF hash does not match a local source in this run.")
        source, data = source_index[digest]
        page_num, table = card["page"], card["table"]
        if type(page_num) is not int or page_num < 1 or type(table) is not int or table < 1:
            raise ValueError(f"{name}: invalid physical page or table number.")
        box = _box(card["crop_points"])
        with pymupdf.open(stream=data, filetype="pdf") as doc:
            if page_num > len(doc):
                raise ValueError(f"{name}: PDF page out of range.")
            page = doc[page_num - 1]
            if page.rotation != 0 or box not in page.rect:
                raise ValueError(f"{name}: crop is not in the unrotated page.")
            png = page.get_pixmap(matrix=pymupdf.Matrix(3, 3), clip=box, alpha=False, annots=False).tobytes("png")
            image_hash = _sha(png)
            if image_hash != card["image_sha256"]:
                raise ValueError(f"{name}: regenerated screenshot does not match the reviewed image.")
            filename = f"{image_hash}.png"
            rendered_assets[filename] = png
            table_lines.extend([
                f"## Table {table} · {_label(source.title)}",
                "",
                f"PDF page {page_num} · Source ID: {_label(source.id)}{_source_link(source, page_num)}",
                "",
                f"![Original Table {table} on PDF page {page_num}](table-assets/{filename})",
                "",
            ])
            for key in requested:
                if key[0] != name:
                    continue
                matches = [
                    row for row in card.get("cells", [])
                    if tuple((row[f] or "").casefold()
                             for f in ("method", "dataset", "metric", "condition_raw")) == key[1:]
                ]
                if len(matches) != 1:
                    continue
                row = matches[0]
                value = _read_cell(page, box, row)
                if value is not None:
                    matched.add(key)
                    where = " · ".join(_label(row[f]) for f in
                                       ("method", "dataset", "condition_raw", "metric") if row[f])
                    cell_lines.append(f"- {where}: **{value}** ({name}, PDF page {page_num}).")
    if requested:
        table_lines.extend(["## Requested cells", "", *cell_lines])
        for key in requested:
            if key not in matched:
                what = " · ".join(_label(part) for part in key if part)
                table_lines.append(f"- {what}: not verified in one reviewed cell.")
        table_lines.append("")
    assets = output.parent / "table-assets"
    assets.mkdir(parents=True, exist_ok=True)
    for filename, data in rendered_assets.items():
        path = assets / filename
        try:
            with path.open("xb") as f:
                f.write(data)
        except FileExistsError:
            if path.read_bytes() != data:
                raise ValueError(f"Existing screenshot has unexpected bytes: {filename}")
    return "\n".join(table_lines)

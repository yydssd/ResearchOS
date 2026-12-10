"""Find review candidates from existing, reviewed visual table cards.

This is opt-in retrieval and pairing, not the contradiction assessor. Use the project CLI command
table-candidates with an existing manifest and PDF assets. It never
promotes table numbers to prose claims and never writes to a research run.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from decimal import Decimal
from itertools import combinations
from pathlib import Path
import re

import pymupdf

from .table_manifest import load_manifest
from .visual_tables import _box, _sha

_NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)%?")


def _key(value: str) -> str:
    return " ".join(value.split()).casefold()


def _cell_value(raw: str, row: dict, card: dict) -> tuple[Decimal, str] | None:
    if raw != row["shown"]:
        return None
    tokens = [p.strip() for p in raw.split("/")]
    if not all(_NUMBER.fullmatch(p) for p in tokens):
        return None
    if len(tokens) == 1:
        token = tokens[0]
    else:
        order = card.get("metric_order")
        if not isinstance(order, list) or len(order) != len(tokens) or not all(isinstance(m, str) for m in order):
            return None
        keys = [_key(m) for m in order]
        metric = _key(row["metric"])
        if len(set(keys)) != len(keys) or metric not in keys:
            return None
        token = tokens[keys.index(metric)]
    return Decimal(token.rstrip("%")), "%" if token.endswith("%") else ""


def _checked_rows(card: dict, base: Path, counts: Counter) -> list[tuple[tuple, dict]]:
    source = card.get("source_path")
    work = card.get("work_id")
    if not isinstance(source, str) or not source.strip() or not isinstance(work, str) or not work.strip():
        raise ValueError(f"{card['id']}: a reviewed PDF card needs source_path and canonical work_id.")
    path = (base / source).resolve()
    if Path(source).is_absolute() or not path.is_relative_to(base) or path.suffix.casefold() != ".pdf":
        raise ValueError(f"{card['id']}: source_path must be a PDF inside the manifest directory.")
    data = path.read_bytes()
    if _sha(data) != card["source_sha256"]:
        raise ValueError(f"{card['id']}: original PDF hash mismatch.")
    table = _box(card["crop_points"])
    verified = []
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        if card["page"] > len(doc):
            raise ValueError(f"{card['id']}: page out of range.")
        page = doc[card["page"] - 1]
        if page.rotation or table not in page.rect:
            raise ValueError(f"{card['id']}: crop not contained in the unrotated page.")
        png = page.get_pixmap(matrix=pymupdf.Matrix(3, 3), clip=table, alpha=False, annots=False).tobytes("png")
        if _sha(png) != card["image_sha256"]:
            raise ValueError(f"{card['id']}: reviewed screenshot hash mismatch.")
        words = page.get_text("words", clip=table, sort=True)
        cells = [(
            tuple(_key(row[k]) for k in ("method", "dataset", "metric", "condition_raw")), row,
        ) for row in card.get("cells", [])]
        multiplicity = Counter(binding for binding, _ in cells)
        counts["ambiguous_method"] += sum(n > 1 for n in multiplicity.values())
        for (method, dataset, metric, condition), row in cells:
            if multiplicity[(method, dataset, metric, condition)] > 1:
                continue
            if not all((method, dataset, metric, condition)):
                counts["missing_binding"] += 1
                continue
            rect = _box(row["pdf_rect"])
            if rect not in table:
                counts["outside_table"] += 1
                continue
            raw = " ".join(w[4] for w in words if pymupdf.Point((w[0]+w[2])/2, (w[1]+w[3])/2) in rect)
            value = _cell_value(raw, row, card)
            if value is None:
                counts["unverified_value"] += 1
                continue
            score, unit = value
            verified.append(((dataset, metric, condition, unit, method), {
                "method": row["method"], "shown": raw, "value": str(score), "pdf_rect": row["pdf_rect"],
            }))
    return verified


def find_table_candidates(manifest_path: Path) -> dict:
    """Pair opposite rankings; require both methods to be located in each table."""
    path = manifest_path.resolve()
    manifest = load_manifest(path)
    counts: Counter = Counter()
    groups: dict = defaultdict(list)
    if len(manifest["cards"]) > 64:
        raise ValueError("Split this manifest into batches of at most 64 cards.")
    for card in sorted(manifest["cards"], key=lambda c: c["id"]):
        if card["source_kind"] != "pdf_page" or card["authority"] != "primary" or card["review"]["state"] != "reviewed":
            counts["skipped_ineligible_card"] += 1
            continue
        if len(card.get("cells", [])) > 128:
            raise ValueError(f"{card['id']}: more than 128 cells; narrow the reviewed scope.")
        rows = _checked_rows(card, path.parent, counts)
        counts["cards_checked"] += 1
        counts["cells_verified"] += len(rows)
        same_table: dict = defaultdict(lambda: defaultdict(list))
        for (*scope, method), row in rows:
            same_table[tuple(scope)][method].append(row)
        for scope, methods in same_table.items():
            counts["ambiguous_method"] += sum(len(rs) > 1 for rs in methods.values())
            eligible = sorted(key for key, rs in methods.items() if len(rs) == 1)
            for a, b in combinations(eligible, 2):
                first, second = methods[a][0], methods[b][0]
                if first["pdf_rect"] == second["pdf_rect"]:
                    counts["shared_cell"] += 1
                    continue
                delta = Decimal(first["value"]) - Decimal(second["value"])
                if delta == 0:
                    continue
                groups[(*scope, a, b)].append((delta, {
                    "card_id": card["id"], "work_id": card["work_id"], "source_sha256": card["source_sha256"],
                    "source_path": card["source_path"], "page": card["page"], "table": card["table_label"],
                    "crop_points": card["crop_points"], "image_sha256": card["image_sha256"],
                    "cells": [first, second], "delta_left_minus_right": str(delta),
                }))
    candidates = []
    for (dataset, metric, condition, unit, a, b), sides in sorted(groups.items()):
        for (dl, x), (dr, y) in combinations(sides, 2):
            if x["source_sha256"] == y["source_sha256"] or _key(x["work_id"]) == _key(y["work_id"]):
                continue
            counts["cross_source_pairs_checked"] += 1
            if counts["cross_source_pairs_checked"] > 250_000:
                raise ValueError("More than 250000 comparisons; narrow the reviewed scope.")
            if (dl > 0) == (dr > 0):
                continue
            if len(candidates) == 2000:
                raise ValueError("More than 2000 candidates; narrow the reviewed scope.")
            candidates.append({
                "status": "CANDIDATE_REVIEW_REQUIRED", "dataset": dataset, "metric": metric,
                "condition": condition, "unit_suffix": unit, "methods": [a, b],
                "comparability": "not_assessed", "evidence": [x, y],
            })
    return {"run_id": manifest["run_id"], "scope": "reviewed_pdf_cells_only",
            "counts": dict(sorted(counts.items())), "candidates": candidates}

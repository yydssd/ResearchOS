"""Read-only audit of the six-paper P8 method-acquisition seed (P2 closure).

This entry is strictly separate from the full 40-paper domain audit: the seed
label file is passed on the command line (``--labels``), its ``corpus`` field
is pinned to the seed corpus, and the loader refuses anything else. L3 is
CONFIG_GATED (describer=none): it is reported per layer but never enters the
cells denominator.

Examples
--------
python scripts/audit_seed_methods.py --labels <seed-labels> --out <report>
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

EXPECTED_CORPUS = "p8_seed_6_papers"
EXPECTED_CELL_COUNT = 24
EXPECTED_PAPER_COUNT = 6
LAYERS = ("L1", "L2", "L3", "L4")
MEASURABLE_LAYERS = ("L1", "L2", "L4")
LOCATOR_KEYS = {"quote", "char_start", "char_end"}


def load_seed_labels(path: str | Path) -> dict[str, Any]:
    """Validate the frozen seed schema and return the parsed payload.

    Raises ``ValueError`` on any mismatch: wrong corpus, wrong cell count,
    duplicate ``(paper_key, layer)`` pair, L3 not all absent, non-PROVISIONAL
    status, or a locator missing quote/offset fields. The seed is a
    PROVISIONAL model-annotated set, not frozen ground truth.
    """
    path = Path(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read seed labels from {path}: {exc}") from exc

    if not isinstance(data, dict):
        raise ValueError("seed labels payload must be a JSON object")
    if data.get("corpus") != EXPECTED_CORPUS:
        raise ValueError(f"not the seed corpus: {data.get('corpus')!r}")
    if data.get("annotation_status") != "PROVISIONAL":
        raise ValueError(
            f"annotation_status must be PROVISIONAL, got {data.get('annotation_status')!r}"
        )
    if not data.get("annotator"):
        raise ValueError("seed labels must declare an annotator")

    cells = data.get("cells")
    if not isinstance(cells, list):
        raise ValueError("seed labels must carry a cells list")
    if data.get("count") != EXPECTED_CELL_COUNT or len(cells) != EXPECTED_CELL_COUNT:
        raise ValueError(
            f"seed labels must hold {EXPECTED_CELL_COUNT} cells, "
            f"got count={data.get('count')!r} cells={len(cells)}"
        )

    keys: list[tuple[str, str]] = []
    for cell in cells:
        if not isinstance(cell, dict):
            raise ValueError("each cell must be an object")
        paper_key = cell.get("paper_key")
        layer = cell.get("layer")
        if not paper_key or layer not in LAYERS:
            raise ValueError(f"cell missing paper_key or unknown layer: {cell!r}")
        keys.append((paper_key, layer))
        locator = cell.get("locator") or {}
        if not LOCATOR_KEYS <= set(locator):
            raise ValueError(
                f"{paper_key}/{layer}: locator must carry quote/char_start/char_end"
            )
    if len(set(keys)) != len(keys):
        raise ValueError("duplicate (paper_key, layer) pair in seed labels")

    papers = {paper_key for paper_key, _ in keys}
    if len(papers) != EXPECTED_PAPER_COUNT:
        raise ValueError(
            f"seed labels must cover {EXPECTED_PAPER_COUNT} papers, got {len(papers)}"
        )

    l3_cells = [cell for cell in cells if cell["layer"] == "L3"]
    if len(l3_cells) != EXPECTED_PAPER_COUNT or any(
        cell["state"] != "absent" for cell in l3_cells
    ):
        raise ValueError("L3 cells must all be absent (CONFIG_GATED, describer=none)")

    return data


def audit(labels: dict[str, Any]) -> dict[str, Any]:
    """Count present/absent per layer and over the measurable cells.

    L1/L2/L4 form the cells denominator (one cell per paper per layer). L3 is
    CONFIG_GATED: its six absent cells are listed under ``layers.L3`` for
    transparency but are excluded from the cells denominator, because a
    describer was never enabled for the seed.
    """
    cells = labels["cells"]

    layers_out: dict[str, dict[str, Any]] = {}
    for layer in LAYERS:
        layer_cells = [cell for cell in cells if cell["layer"] == layer]
        present = sum(1 for cell in layer_cells if cell["state"] == "present")
        absent = sum(1 for cell in layer_cells if cell["state"] == "absent")
        ambiguous = sum(1 for cell in layer_cells if cell["state"] == "ambiguous")
        entry: dict[str, Any] = {
            "present": present,
            "absent": absent,
            "ambiguous": ambiguous,
            "denominator": len(layer_cells),
            "included_in_cells": layer in MEASURABLE_LAYERS,
        }
        if layer == "L3":
            entry["status"] = labels.get("l3_status")
        layers_out[layer] = entry

    measurable = [cell for cell in cells if cell["layer"] in MEASURABLE_LAYERS]
    cells_present = sum(1 for cell in measurable if cell["state"] == "present")

    papers_out = [
        {key: paper[key] for key in ("paper_key", "arxiv_id", "local_path") if key in paper}
        for paper in labels.get("papers", [])
    ]

    return {
        "corpus": labels["corpus"],
        "annotation_status": labels["annotation_status"],
        "annotator": labels["annotator"],
        "l3_status": labels.get("l3_status"),
        "layers": layers_out,
        "cells": {"present": cells_present, "denominator": len(measurable)},
        "papers": papers_out,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Audit the six-paper P8 method-acquisition seed labels."
    )
    parser.add_argument("--labels", type=Path, required=True, help="seed label file")
    parser.add_argument("--out", type=Path, required=True, help="report output path")
    args = parser.parse_args()

    labels = load_seed_labels(args.labels)
    report = audit(labels)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(
        f"seed audit: {report['cells']['present']}/{report['cells']['denominator']} "
        f"measurable cells; layers: "
        + ", ".join(
            f"{layer}={layers_out['present']}/{layers_out['denominator']}"
            for layer, layers_out in report["layers"].items()
        )
        + f"; output: {args.out}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

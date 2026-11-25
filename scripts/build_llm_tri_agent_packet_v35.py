#!/usr/bin/env python
"""Build the 88-row packet for the v3.5 LLM tri-annotator run.

The packet is a thin adapter over the frozen, de-identified blind sheet. It
contains no labels, no layer tags and no gold. Each agent receives the same
claim/evidence/excerpt payload; the coordinator-only mapping is generated
separately with the blind-sheet builder.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SHEET = ROOT / "docs" / "evaluation" / "p3c_heldout_v35" / "human_blind_sheet_v35.csv"
DEFAULT_OUT = ROOT / "docs" / "evaluation" / "p3c_heldout_v35" / "work" / "llm_tri_agent" / "packet"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(sheet: Path, out_dir: Path) -> dict[str, Any]:
    rows = list(csv.DictReader(sheet.open(encoding="utf-8", newline="")))
    if len(rows) != 88:
        raise ValueError(f"expected 88 blind rows, got {len(rows)}")
    claims: list[dict[str, Any]] = []
    for row in rows:
        blind_id = row["blind_id"].strip()
        claims.append(
            {
                "claim_id": blind_id,
                "task_id": blind_id,
                "run_id": "v35-llm-tri-agent",
                "claim_text": row["claim_text"],
                "evidence_text": row["evidence_text"],
                "source_title": row["source_title"],
                "section": row["section"],
                "source_excerpt": row["source_excerpt"],
            }
        )
    out_dir.mkdir(parents=True, exist_ok=True)
    packet = {
        "schema": "p3c_v35_llm_tri_agent_packet_v1",
        "source_sheet": str(sheet),
        "source_sheet_sha256": sha256_file(sheet),
        "claims": claims,
    }
    (out_dir / "judge_A.json").write_text(
        json.dumps(packet, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    ids = [claim["claim_id"] for claim in claims]
    (out_dir / "judge_split.json").write_text(
        json.dumps(
            {
                "schema": "p3c_v35_llm_tri_agent_split_v1",
                "double": [],
                "single": ids,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    (out_dir / "contrast_pairs.json").write_text(
        json.dumps({"schema": "p3c_v35_llm_tri_agent_contrast_v1", "pairs": []}, ensure_ascii=False, indent=2)
        + "\n",
        encoding="utf-8",
    )
    manifest = {
        "schema": "p3c_v35_llm_tri_agent_packet_manifest_v1",
        "source_sheet": str(sheet),
        "source_sheet_sha256": sha256_file(sheet),
        "claims": len(claims),
        "packet_sha256": sha256_file(out_dir / "judge_A.json"),
        "split_sha256": sha256_file(out_dir / "judge_split.json"),
        "contrast_sha256": sha256_file(out_dir / "contrast_pairs.json"),
        "labels_included": False,
        "mapping_included": False,
    }
    (out_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sheet", type=Path, default=DEFAULT_SHEET)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    manifest = build(args.sheet, args.out)
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

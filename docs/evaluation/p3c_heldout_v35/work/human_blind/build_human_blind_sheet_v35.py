#!/usr/bin/env python
"""Build a labeled-free, identifier-blind review sheet for v3.5 N-layer claims.

The script reads the frozen packet and emits:
  - human_blind_sheet_v35.csv: 80 unique N claims + 8 hidden duplicates.
  - human_blind_manifest_v35.json: seed, counts, hashes; no mapping.

Original claim ids are removed. A coordinator can optionally write the sealed
mapping outside the repository with --write-mapping; raters must never receive it.

Frozen-target guard (R2, 2026-12-02): the sheet and manifest under docs/ are
frozen review material. A rebuild that would change either byte-wise is refused
unless --force is passed, and created_at is inherited from the existing manifest
so an idempotent rebuild never drifts on the timestamp alone.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import random
import re
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any

BATCH_DIR = Path(__file__).resolve().parents[2]
PACKET_PATH = BATCH_DIR / "packet.json"
SHEET_PATH = BATCH_DIR / "human_blind_sheet_v35.csv"
MANIFEST_PATH = BATCH_DIR / "human_blind_manifest_v35.json"

SEED = 20261123
N_UNIQUE = 80
N_DUPLICATES = 8
COLUMNS = [
    "blind_id",
    "claim_text",
    "evidence_text",
    "source_title",
    "section",
    "source_excerpt",
    "label",
    "notes",
]


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def norm_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def select_duplicates(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Select 8 hidden repeats across strata: 3 natural + 3 P + 1 U + 1 alias."""
    rng = random.Random(SEED + 1)
    natural = [x for x in items if x.get("slice") == "natural"]
    hardcase = [x for x in items if x.get("slice") == "hardcase"]
    p_items = [x for x in hardcase if x.get("hardcase_type") not in (None, "alias_control", "u_absent_number")]
    u_items = [x for x in hardcase if x.get("hardcase_type") == "u_absent_number"]
    alias_items = [x for x in hardcase if x.get("hardcase_type") == "alias_control"]

    if not (len(natural) >= 3 and len(p_items) >= 3 and len(u_items) >= 1 and len(alias_items) >= 1):
        raise RuntimeError("packet strata are too small for the planned duplicate selection")

    picked = []
    picked.extend(rng.sample(natural, 3))
    picked.extend(rng.sample(p_items, 3))
    picked.append(rng.choice(u_items))
    picked.append(rng.choice(alias_items))
    return picked


def build_rows(items: list[dict[str, Any]]) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    unique_items = [x for x in items if x.get("layer") == "N"]
    if len(unique_items) != N_UNIQUE:
        raise RuntimeError(f"expected {N_UNIQUE} N claims, got {len(unique_items)}")

    duplicates = select_duplicates(unique_items)
    work: list[tuple[dict[str, Any], bool]] = [(x, False) for x in unique_items]
    work.extend((x, True) for x in duplicates)

    rng = random.Random(SEED)
    rng.shuffle(work)

    rows: list[dict[str, str]] = []
    mapping: list[dict[str, str]] = []
    for index, (item, is_duplicate) in enumerate(work, start=1):
        blind_id = f"HB-{index:03d}"
        row = {
            "blind_id": blind_id,
            "claim_text": norm_text(str(item["claim_text"])),
            "evidence_text": norm_text(str(item["evidence_text"])),
            "source_title": norm_text(str(item["source_title"])),
            "section": norm_text(str(item.get("section") or "")),
            "source_excerpt": norm_text(str(item.get("source_excerpt") or "")),
            "label": "",
            "notes": "",
        }
        rows.append(row)
        mapping.append(
            {
                "blind_id": blind_id,
                "claim_id": str(item["claim_id"]),
                "is_duplicate": "true" if is_duplicate else "false",
                "slice": str(item.get("slice") or ""),
                "hardcase_type": str(item.get("hardcase_type") or ""),
            }
        )
    return rows, mapping


def render_csv(rows: list[dict[str, str]]) -> bytes:
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue().encode("utf-8")


class FrozenTargetError(RuntimeError):
    """Raised when a rebuild would overwrite frozen review material without --force."""


def load_prev_created_at() -> str:
    """Keep the original creation date so an idempotent rebuild is byte-stable."""
    if MANIFEST_PATH.exists():
        try:
            previous = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return date.today().isoformat()
        value = previous.get("created_at")
        if isinstance(value, str) and value:
            return value
    return date.today().isoformat()


def guard_frozen_targets(sheet_bytes: bytes, manifest_text: str, force: bool) -> tuple[bool, bool]:
    """Refuse silent overwrite of an existing sheet/manifest whose bytes would change.

    A first-time build (neither file exists) is allowed. An idempotent rebuild is
    allowed. Anything else needs an explicit --force after the coordinator records
    the current sha256.
    """
    existed = SHEET_PATH.exists() or MANIFEST_PATH.exists()
    sheet_changed = (not SHEET_PATH.exists()) or SHEET_PATH.read_bytes() != sheet_bytes
    manifest_changed = (not MANIFEST_PATH.exists()) or MANIFEST_PATH.read_text(encoding="utf-8") != manifest_text
    if existed and (sheet_changed or manifest_changed) and not force:
        raise FrozenTargetError(
            "refusing to overwrite frozen sheet/manifest without --force "
            f"(sheet_changed={sheet_changed}, manifest_changed={manifest_changed}); "
            "run --check to verify, or record the current sha256 and pass --force"
        )
    return sheet_changed, manifest_changed


def build(write_mapping: Path | None, force: bool = False) -> int:
    packet_bytes = PACKET_PATH.read_bytes()
    packet = json.loads(packet_bytes.decode("utf-8"))
    items = packet.get("claims")
    if not isinstance(items, list):
        raise RuntimeError("packet.claims is not a list")

    rows, mapping = build_rows(items)
    csv_bytes = render_csv(rows)

    strata = Counter(row["slice"] for row in mapping)
    hardcase = Counter(row["hardcase_type"] for row in mapping if row["hardcase_type"])
    manifest = {
        "schema": "p3c_v35_human_blind_sheet_manifest_v1",
        "created_at": load_prev_created_at(),
        "source_packet": str(PACKET_PATH.relative_to(BATCH_DIR.parents[2])).replace("\\", "/"),
        "source_packet_sha256": sha256_bytes(packet_bytes),
        "source_packet_claims": len(items),
        "n_layer_unique": N_UNIQUE,
        "duplicates": N_DUPLICATES,
        "total_rows": len(rows),
        "seed": SEED,
        "sheet": str(SHEET_PATH.relative_to(BATCH_DIR.parents[2])).replace("\\", "/"),
        "sheet_sha256": sha256_bytes(csv_bytes),
        "columns": COLUMNS,
        "strata_counts_with_duplicates": dict(sorted(strata.items())),
        "hardcase_type_counts_with_duplicates": dict(sorted(hardcase.items())),
        "mapping_included": False,
        "mapping_note": "Original ids are omitted from the sheet. Regenerate the mapping with --write-mapping to a coordinator-only path outside the repository; never give it to raters.",
        "label_fields": ["label", "notes"],
        "allowed_labels": ["supported", "partial", "unsupported"],
    }
    manifest_text = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    sheet_changed, manifest_changed = guard_frozen_targets(csv_bytes, manifest_text, force)

    if sheet_changed:
        SHEET_PATH.write_bytes(csv_bytes)
    if manifest_changed:
        MANIFEST_PATH.write_text(manifest_text, encoding="utf-8", newline="\n")

    if write_mapping is not None:
        write_mapping.write_text(
            json.dumps(
                {
                    "schema": "p3c_v35_human_blind_mapping_v1",
                    "sheet_sha256": sha256_bytes(csv_bytes),
                    "items": mapping,
                },
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

    print(
        json.dumps(
            {
                "sheet": str(SHEET_PATH),
                "sheet_sha256": sha256_bytes(csv_bytes),
                "rows": len(rows),
                "duplicates": N_DUPLICATES,
                "seed": SEED,
                "manifest": str(MANIFEST_PATH),
                "mapping_written": bool(write_mapping),
                "forced": bool(force),
                "sheet_changed": sheet_changed,
                "manifest_changed": manifest_changed,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def check() -> int:
    if not SHEET_PATH.exists() or not MANIFEST_PATH.exists():
        print("missing sheet or manifest")
        return 1
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    rows = list(csv.DictReader(SHEET_PATH.open(encoding="utf-8", newline="")))
    errors = []
    if len(rows) != N_UNIQUE + N_DUPLICATES:
        errors.append(f"rows {len(rows)} != {N_UNIQUE + N_DUPLICATES}")
    if list(rows[0].keys()) != COLUMNS:
        errors.append("columns mismatch")
    if sha256_file(SHEET_PATH) != manifest.get("sheet_sha256"):
        errors.append("sheet sha mismatch")
    if any((row.get("label") or "").strip() for row in rows):
        errors.append("sheet contains prefilled labels")
    print(
        json.dumps(
            {
                "passed": not errors,
                "errors": errors,
                "rows": len(rows),
                "sheet_sha256": sha256_file(SHEET_PATH),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if not errors else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify the existing sheet and manifest")
    parser.add_argument("--write-mapping", type=Path, default=None, help="coordinator-only mapping path outside the repo")
    parser.add_argument(
        "--force",
        action="store_true",
        help="allow a rebuild that changes the frozen sheet/manifest (record the current sha256 first)",
    )
    args = parser.parse_args()
    if args.check:
        return check()
    try:
        return build(args.write_mapping, force=args.force)
    except FrozenTargetError as exc:
        print(f"error: {exc}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

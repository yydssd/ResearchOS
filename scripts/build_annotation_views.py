"""Build display-cleaned annotation views from the frozen blind annotation pack.

Reads the audit-version ``annotation_pack.json`` (never modified) and writes
three cleaned views to the output directory:

* ``annotation_pack_clean.json`` -- cleaned claim/evidence alongside the raw
  originals, with per-field rule-id notes;
* ``annotation_sheet_clean.csv`` -- single-line rows with empty ``label`` /
  ``reason``;
* ``annotation_review.md`` -- per-task review checklist for human filling.

No API access and no judge / score / calibration artifact is touched.  The
cleaning rules live in ``research_os.reporting.display_clean`` and follow the
frozen order: ligature -> sigma_dup -> digit_pair_dup -> hyphen_join ->
whitespace.
"""

from __future__ import annotations

import argparse
import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from research_os.reporting.display_clean import RULE_ORDER, clean_display_text

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PACK = (
    REPO_ROOT / "docs" / "evaluation" / "report-support-full" / "p3c" / "annotation_pack.json"
)
DEFAULT_OUT = DEFAULT_PACK.parent

CLEAN_SCHEMA = "p3c-annotation-blind-clean-v1"
CSV_HEADER = [
    "task_id",
    "claim_id",
    "claim_text",
    "evidence_text",
    "source_title",
    "label",
    "reason",
]
REVIEW_TASK_ORDER = ["aioir_001", "aioir_002", "aioir_003", "aioir_004", "aioir_005"]
EXPECTED_TASK_COUNTS: dict[str, int] = {
    "aioir_001": 5,
    "aioir_002": 7,
    "aioir_003": 7,
    "aioir_004": 8,
    "aioir_005": 8,
}


def _task_id(claim_id: str) -> str:
    parts = claim_id.split(":")
    return parts[1] if len(parts) >= 2 else claim_id


def _build_item(raw: dict[str, Any]) -> dict[str, Any]:
    claim_clean, claim_rules = clean_display_text(raw["claim_text"])
    evidence_clean, evidence_rules = clean_display_text(raw["evidence_text"])
    return {
        "task_id": _task_id(raw["claim_id"]),
        "claim_id": raw["claim_id"],
        "claim_text": claim_clean,
        "claim_text_original": raw["claim_text"],
        "claim_display_note": claim_rules,
        "evidence_text": evidence_clean,
        "original_evidence_text": raw["evidence_text"],
        "evidence_display_note": evidence_rules,
        "source_title": raw["source_title"],
    }


def _write_pack_clean(items: list[dict[str, Any]], pack_path: Path, out_dir: Path) -> None:
    pack = {
        "schema": CLEAN_SCHEMA,
        "source_pack": str(pack_path),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "clean_rules": list(RULE_ORDER),
        "items": items,
    }
    (out_dir / "annotation_pack_clean.json").write_text(
        json.dumps(pack, ensure_ascii=False, indent=2, sort_keys=False) + "\n",
        encoding="utf-8",
    )


def _write_sheet_clean(items: list[dict[str, Any]], out_dir: Path) -> None:
    with (out_dir / "annotation_sheet_clean.csv").open(
        "w", encoding="utf-8", newline=""
    ) as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(CSV_HEADER)
        for item in items:
            writer.writerow(
                [
                    item["task_id"],
                    item["claim_id"],
                    item["claim_text"],
                    item["evidence_text"],
                    item["source_title"],
                    "",
                    "",
                ]
            )


def _render_review_md(items: list[dict[str, Any]]) -> str:
    by_task: dict[str, list[dict[str, Any]]] = {task: [] for task in REVIEW_TASK_ORDER}
    for item in items:
        by_task.setdefault(item["task_id"], []).append(item)

    lines: list[str] = [
        "# P3c 标注复核表（展示层清洗版）",
        "",
        "> 由 `scripts/build_annotation_views.py` 从冻结版 `annotation_pack.json` 离线生成。",
        "> claim / evidence 为清洗后展示文本；原文保留在 `annotation_pack_clean.json` 的",
        "> `claim_text_original` / `original_evidence_text` 字段。",
        "> 标签取值：`supported` / `partial` / `unsupported` / `unclear`。",
        "",
    ]
    for task in REVIEW_TASK_ORDER:
        task_items = by_task.get(task, [])
        lines += [f"## {task}（{len(task_items)}）", ""]
        for item in task_items:
            lines += [
                f"### {item['claim_id']}",
                "",
                f"- claim: {item['claim_text']}",
                f"- evidence: {item['evidence_text']}",
                f"- source_title: {item['source_title']}",
                "- label:",
                "- reason:",
                "",
            ]
    return "\n".join(lines)


def build_views(pack_path: Path, out_dir: Path) -> dict[str, Any]:
    pack = json.loads(pack_path.read_text(encoding="utf-8"))
    raw_items = pack.get("items", [])
    if not raw_items:
        raise SystemExit(f"{pack_path}: no items found; refusing to write an empty view pack")

    items = [_build_item(raw) for raw in raw_items]

    counts: dict[str, int] = {}
    for item in items:
        counts[item["task_id"]] = counts.get(item["task_id"], 0) + 1
    for task, expected in EXPECTED_TASK_COUNTS.items():
        if counts.get(task, 0) != expected:
            raise SystemExit(
                f"task {task}: expected {expected} claims, found {counts.get(task, 0)}"
            )

    out_dir.mkdir(parents=True, exist_ok=True)
    _write_pack_clean(items, pack_path, out_dir)
    _write_sheet_clean(items, out_dir)
    review_md = _render_review_md(items)
    (out_dir / "annotation_review.md").write_text(review_md, encoding="utf-8")

    cleaned_claims = sum(1 for i in items if i["claim_display_note"])
    cleaned_evidence = sum(1 for i in items if i["evidence_display_note"])
    return {
        "schema": CLEAN_SCHEMA,
        "items": len(items),
        "cleaned_claims": cleaned_claims,
        "cleaned_evidence": cleaned_evidence,
        "task_counts": counts,
        "out": str(out_dir),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pack", type=Path, default=DEFAULT_PACK)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    summary = build_views(args.pack, args.out)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

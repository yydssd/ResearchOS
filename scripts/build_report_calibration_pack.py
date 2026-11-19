"""Build a blinded independent-annotator calibration pack for report claims.

Reads the frozen 35-item ``calibration_subset.json`` and writes a blind pack to
``docs/evaluation/report-support-full/p3c/``:

* ``annotation_pack.json`` -- claim / evidence / source text only, no answer
  trail;
* ``annotation_sheet.csv`` -- same fields with empty ``label`` / ``reason``;
* ``README.md`` -- label definitions and blind-annotation discipline.

The pack deliberately contains no prior judge labels, no comparator file
names, and no score/calibration artifact references.  No network access and
no provider configuration are read here.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SUBSET = (
    REPO_ROOT / "docs" / "evaluation" / "report-support-full" / "calibration_subset.json"
)
DEFAULT_OUT = REPO_ROOT / "docs" / "evaluation" / "report-support-full" / "p3c"

LABELS: tuple[str, ...] = ("supported", "partial", "unsupported", "unclear")

LABEL_DEFINITIONS: dict[str, str] = {
    "supported": (
        "The cited evidence directly entails the claim as written, including "
        "its key quantitative value and any stated condition or qualifier."
    ),
    "partial": (
        "The cited evidence supports only part of the claim, a weaker version, "
        "or supports the statement while one added condition, qualifier, or "
        "comparison is not covered."
    ),
    "unsupported": (
        "The cited evidence contradicts the claim, is unrelated to it, or does "
        "not provide the facts the claim asserts."
    ),
    "unclear": (
        "The cited evidence is ambiguous, incomplete, truncated, or otherwise "
        "insufficient for a confident support judgment; use this only when the "
        "evidence itself cannot be read clearly, not when you dislike the claim."
    ),
}

INSTRUCTIONS = (
    "Read each claim_text together with its cited evidence_text and "
    "source_excerpt. Assign exactly one label per claim_id from "
    "labels_allowed. Judge only whether the cited evidence supports the claim "
    "as written. Do not use outside knowledge, do not look up the source "
    "elsewhere, and do not infer the answer from the claim id or ordering. "
    "Leave reason empty unless the label is partial, unsupported, or unclear; "
    "the reason must cite the specific evidence gap."
)

README_TEMPLATE = """# P3c 盲标标注包（独立标注者）

本包由 `build_report_calibration_pack.py` 从冻结的 35 条子集离线生成，**不包含任何既有标注结果**。

## 标注说明

{instructions}

## 标签定义

{definitions}

## 盲标纪律

1. **只看本包**：仅依据本条 claim 的 `claim_text`、`evidence_text`、`source_excerpt` 判定；禁止查阅外部资料、原文 PDF/网页或本包之外的任何评测产物。
2. **不看既有结果**：禁止对照或引用任何既有模型标注者的标签、对照实验结果、汇总评分或既有校准结论；本包不附带、也不应去寻找这类文件。
3. **逐条独立判定**：不要沿用前一条的标签，不要因为多条 claim 来自同一报告而集中给同一标签。
4. **`unclear` 的使用条件**：仅当所给证据本身含糊、残缺、截断或无法读懂时才使用；证据清楚而结论不喜欢，应判 `unsupported` 或 `partial`，不要用 `unclear` 回避。
5. **理由栏**：`supported` 可留空；其余标签必须在 `reason` 中写明证据与 claim 的具体差距（缺数字、缺条件、实体不符、范围不符等）。

## 输出格式

- JSON：每条 `{"claim_id": ..., "label": ..., "reason": ...}`，标签必须取 `labels_allowed` 之一。
- CSV：在 `annotation_sheet.csv` 的空 `label` / `reason` 列上填写，保持其余列不变。

## 口径边界

本包只做报告句与所印引文之间的支持性判定；共享主题词不等于支持，未被证据覆盖的限定条件应按 `partial` 处理。本标注结果是筛查性证据，不构成人类校准结论。
"""


def _definitions_block() -> str:
    return "\n".join(
        f"- **`{label}`**：{LABEL_DEFINITIONS[label]}" for label in LABELS
    )


def _items_from_subset(subset: dict[str, Any]) -> list[dict[str, Any]]:
    packed: list[dict[str, Any]] = []
    for item in subset.get("items", []):
        packed.append(
            {
                "claim_id": item["claim_id"],
                "claim_text": item["claim_text"],
                "evidence_text": item["evidence_text"],
                "source_title": item["source_title"],
                "source_excerpt": item["source_excerpt"],
            }
        )
    return packed


def build_pack(subset_path: Path, out_dir: Path) -> dict[str, Any]:
    subset = json.loads(subset_path.read_text(encoding="utf-8"))
    labels_allowed = list(subset.get("labels_allowed") or LABELS)
    items = _items_from_subset(subset)
    if not items:
        raise SystemExit(f"{subset_path}: no items found; refusing to write an empty pack")

    out_dir.mkdir(parents=True, exist_ok=True)

    pack = {
        "schema": "p3c-annotation-blind-v1",
        "annotator": "independent",
        "blind_to_judge": True,
        "labels_allowed": labels_allowed,
        "instructions": INSTRUCTIONS,
        "items": items,
    }
    (out_dir / "annotation_pack.json").write_text(
        json.dumps(pack, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    with (out_dir / "annotation_sheet.csv").open(
        "w", encoding="utf-8", newline=""
    ) as handle:
        writer = csv.writer(handle)
        writer.writerow(
            [
                "claim_id",
                "claim_text",
                "evidence_text",
                "source_title",
                "source_excerpt",
                "label",
                "reason",
            ]
        )
        for item in items:
            writer.writerow(
                [
                    item["claim_id"],
                    item["claim_text"],
                    item["evidence_text"],
                    item["source_title"],
                    item["source_excerpt"],
                    "",
                    "",
                ]
            )

    readme = (
        README_TEMPLATE.replace("{instructions}", INSTRUCTIONS)
        .replace("{definitions}", _definitions_block())
    )
    (out_dir / "README.md").write_text(readme, encoding="utf-8")

    return {"schema": pack["schema"], "items": len(items), "out": str(out_dir)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--subset", type=Path, default=DEFAULT_SUBSET)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    summary = build_pack(args.subset, args.out)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Build a blinded review pack for the current P5 contradiction verdicts.

The 20-paper corpus yields a small number of real assessments and zero
`TRUE_CONTRADICTION`. This pack freezes every verdict the current code emits so
a reviewer can label the relation without seeing the system label. It measures
precision on the emitted pairs; it cannot measure `TRUE_CONTRADICTION` recall
unless the reviewer labels at least one pair as a true contradiction.

    python scripts/build_contradiction_review.py
    python scripts/build_contradiction_review.py --out-dir reports/contradiction-review

The pack, private key and blank template are written under `reports/` (ignored
by git). Do not show `private_key.json` to the reviewer.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from research_os.documents.chunks import chunk_pages
from research_os.documents.html import load_html
from research_os.research.claim_builder import HeuristicClaimBuilder
from research_os.research.contradiction import (
    HeuristicContradictionAssessor,
    _buckets,
    _conditions,
    _datasets,
    _directions,
    _metrics,
    _subject,
    _task,
)
from research_os.research.evidence_extractor import HeuristicEvidenceExtractor
from research_os.research.quantitative import HeuristicQuantitativeExtractor

REPO = Path(__file__).resolve().parents[1]
DEFAULT_IDS = REPO / "docs" / "evaluation" / "holdout-ids-2026-11-12.txt"
DEFAULT_CACHE = REPO / ".holdout_cache"
DEFAULT_OUT = REPO / "reports" / "contradiction-review"
SEED = "2026-12-05-contradiction-review"
LABELS = (
    "TRUE_CONTRADICTION",
    "SCOPE_DIFFERENCE",
    "EXPERIMENTAL_INCOMPATIBILITY",
    "COMPLEMENTARY",
    "INSUFFICIENT_EVIDENCE",
    "NOT_A_PAIR",
)
RUBRIC = """\
- `TRUE_CONTRADICTION`：同一数据集、同一指标、同一实验条件，两侧方向相反。
- `SCOPE_DIFFERENCE`：数据集或条件不同，结论不同。
- `EXPERIMENTAL_INCOMPATIBILITY`：同范围、同方向，但报告值不能同时成立。
- `COMPLEMENTARY`：数据集或条件不同，结论相同。
- `INSUFFICIENT_EVIDENCE`：缺数据集/指标/方向/条件，无法确认是否可比。
- `NOT_A_PAIR`：两侧不是可比较的结果句（重复句、章节标题、方法描述、表格残片等）。
"""


def _ids(path: Path) -> list[str]:
    return [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _key(a: str, b: str) -> str:
    return hashlib.sha256((SEED + "\n" + a + "\n" + b).encode("utf-8")).hexdigest()


def _source_label(version_id: str) -> str:
    return version_id.removeprefix("sv_")


def _claim_line(claim, source: str, excerpt: str) -> list[str]:
    conditions = "; ".join(_conditions(claim)) or "unspecified"
    buckets = "; ".join(_buckets(claim)) or "none"
    return [
        f"**Claim**: {claim.text}",
        "",
        f"- Source: `{_source_label(source)}`",
        f"- Subject/task: {_subject(claim) or '?'} / {_task(claim) or '?'}",
        f"- Dataset: {', '.join(sorted(_datasets(claim))) or 'unspecified'}",
        f"- Metric: {', '.join(sorted(_metrics(claim))) or 'unspecified'}",
        f"- Direction: {_directions(claim) or 'none'}",
        f"- Values: {buckets}",
        f"- Conditions: {conditions}",
        "",
        f"**Evidence**: {excerpt}",
        "",
    ]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ids-file", type=Path, default=DEFAULT_IDS)
    parser.add_argument("--cache", type=Path, default=DEFAULT_CACHE)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)

    claims_all = []
    source_of: dict[str, str] = {}
    excerpt_of: dict[str, str] = {}
    for arxiv_id in _ids(args.ids_file):
        path = args.cache / f"{arxiv_id}.html"
        if not path.exists():
            raise SystemExit(f"missing cache page: {path}")
        chunks = chunk_pages(load_html(path), f"sv_{arxiv_id}")
        evidence = HeuristicEvidenceExtractor().extract(chunks)
        quantitative = HeuristicQuantitativeExtractor().extract(evidence)
        claims, relations = HeuristicClaimBuilder().build(
            evidence, quantitative=quantitative, chunks=chunks
        )
        by_evidence = {item.id: item for item in evidence}
        for claim in claims:
            claims_all.append(claim)
            relation = next((r for r in relations if r.claim_id == claim.id), None)
            if relation is not None:
                item = by_evidence.get(relation.evidence_id)
                source_of[claim.id] = item.source_version_id if item else "unknown"
                excerpt_of[claim.id] = item.text[:700] if item else ""
            else:
                source_of[claim.id] = "unknown"
                excerpt_of[claim.id] = ""

    assessments, stats = HeuristicContradictionAssessor().assess(claims_all)
    by_id = {claim.id: claim for claim in claims_all}
    rows = []
    for assessment in assessments:
        a = by_id[assessment.claim_a_id]
        b = by_id[assessment.claim_b_id]
        rows.append(
            {
                "stable_key": _key(a.text, b.text),
                "claim_a_id": a.id,
                "claim_b_id": b.id,
                "relationship": assessment.relationship.value,
                "explanation": assessment.explanation,
                "confidence": assessment.confidence_label.value,
                "a": a,
                "b": b,
            }
        )
    rows.sort(key=lambda row: row["stable_key"])
    for index, row in enumerate(rows, start=1):
        row["review_id"] = f"CP-{index:02d}"

    args.out_dir.mkdir(parents=True, exist_ok=True)
    private_key = {
        row["review_id"]: {
            "claim_a_id": row["claim_a_id"],
            "claim_b_id": row["claim_b_id"],
            "system_relation": row["relationship"],
            "system_confidence": row["confidence"],
            "system_explanation": row["explanation"],
        }
        for row in rows
    }
    (args.out_dir / "private_key.json").write_text(
        json.dumps(private_key, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (args.out_dir / "labels_template.json").write_text(
        json.dumps({row["review_id"]: None for row in rows}, ensure_ascii=False, indent=2)
        + "\n",
        encoding="utf-8",
    )

    lines = [
        "# P5 矛盾判定盲审包",
        "",
        "本包包含当前 20 篇留出集上系统实际输出的全部判定。"
        "请只看两侧 claim/evidence，独立判断它们的关系，不要看系统标签或置信度。",
        "",
        "标签（必选其一）：`TRUE_CONTRADICTION` / `SCOPE_DIFFERENCE` / "
        "`EXPERIMENTAL_INCOMPATIBILITY` / `COMPLEMENTARY` / `INSUFFICIENT_EVIDENCE` / "
        "`NOT_A_PAIR`。",
        "",
        RUBRIC,
        "",
        f"共 {len(rows)} 对；系统统计：assessments={len(assessments)}，"
        f"candidate_pairs={stats.evaluated}。",
        "本包只覆盖系统已经判定的对，不能用于估计召回率；"
        "只有当人工标签中出现 `TRUE_CONTRADICTION` 时，才能计算该类的召回分母。",
        "",
        "回填 `labels_template.json`，或按 `CP-01: SCOPE_DIFFERENCE` 的格式回复。",
        "",
    ]
    for row in rows:
        lines.extend(
            [
                f"## {row['review_id']}",
                "",
                "### A",
                "",
                *_claim_line(
                    row["a"], source_of[row["a"].id], excerpt_of[row["a"].id]
                ),
                "### B",
                "",
                *_claim_line(
                    row["b"], source_of[row["b"].id], excerpt_of[row["b"].id]
                ),
                "**Label**: ______",
                "",
            ]
        )
    (args.out_dir / "review_pack.md").write_text("\n".join(lines), encoding="utf-8")
    manifest = {
        "papers": len(_ids(args.ids_file)),
        "claims": len(claims_all),
        "candidate_pairs": stats.evaluated,
        "assessments": len(assessments),
        "items": len(rows),
        "relations": {row["relationship"]: 0 for row in rows},
    }
    for row in rows:
        manifest["relations"][row["relationship"]] += 1
    (args.out_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"wrote {len(rows)} items to {args.out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

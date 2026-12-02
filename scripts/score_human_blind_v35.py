#!/usr/bin/env python
"""Score two independent human annotations for the v3.5 N-layer blind review.

The script is deliberately read-only with respect to the frozen packet, AI gold,
prompt, score and gate. It validates 88/88 rows, measures each annotator's
self-consistency on the 8 hidden repeats, computes inter-annotator agreement on
the 80 unique claims, and writes an adjudication template for every disagreement.

It never invents human labels. Without two completed annotation files and a
coordinator-only mapping, the correct outcome is a validation failure, not a
score.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SHEET = ROOT / "docs" / "evaluation" / "p3c_heldout_v35" / "human_blind_sheet_v35.csv"
DEFAULT_MANIFEST = ROOT / "docs" / "evaluation" / "p3c_heldout_v35" / "human_blind_manifest_v35.json"
DEFAULT_OUT = ROOT / "reports" / "p3c-human-blind-v35"

LABELS = ("supported", "partial", "unsupported")
N_UNIQUE = 80
N_DUPLICATES = 8
TOTAL_ROWS = 88


class BlindScoreError(ValueError):
    """Raised when the annotation inputs cannot support an honest score."""


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _percentile(values: list[float], q: float) -> float:
    ordered = sorted(values)
    if not ordered:
        raise BlindScoreError("empty bootstrap sample")
    index = min(len(ordered) - 1, max(0, int(round((len(ordered) - 1) * q))))
    return ordered[index]


def cohens_kappa(pairs: list[tuple[str, str]]) -> float:
    """Unweighted 3-class Cohen's kappa over paired labels."""
    if not pairs:
        raise BlindScoreError("kappa needs at least one pair")
    n = len(pairs)
    observed = sum(1 for left, right in pairs if left == right) / n
    left_counts = Counter(left for left, _ in pairs)
    right_counts = Counter(right for _, right in pairs)
    chance = sum(left_counts[label] * right_counts[label] for label in LABELS) / (n * n)
    if chance >= 1.0:
        return 1.0 if observed >= 1.0 else 0.0
    return (observed - chance) / (1 - chance)


def pabak(pairs: list[tuple[str, str]]) -> float:
    """PABAK = 2 * observed agreement - 1 for a 3-class problem."""
    if not pairs:
        raise BlindScoreError("PABAK needs at least one pair")
    observed = sum(1 for left, right in pairs if left == right) / len(pairs)
    return 2.0 * observed - 1.0


def bootstrap_intervals(
    pairs: list[tuple[str, str]], *, iterations: int, seed: int
) -> dict[str, list[float]]:
    rng = random.Random(seed)
    observed_values: list[float] = []
    kappa_values: list[float] = []
    pabak_values: list[float] = []
    n = len(pairs)
    for _ in range(iterations):
        sample = [pairs[rng.randrange(n)] for _ in range(n)]
        observed_values.append(sum(1 for left, right in sample if left == right) / n)
        kappa_values.append(cohens_kappa(sample))
        pabak_values.append(pabak(sample))
    return {
        "observed_agreement": [
            _percentile(observed_values, 0.025),
            _percentile(observed_values, 0.975),
        ],
        "kappa": [_percentile(kappa_values, 0.025), _percentile(kappa_values, 0.975)],
        "pabak": [_percentile(pabak_values, 0.025), _percentile(pabak_values, 0.975)],
    }


def _validate_sheet(sheet_path: Path, manifest_path: Path) -> list[dict[str, str]]:
    rows = read_csv(sheet_path)
    if len(rows) != TOTAL_ROWS:
        raise BlindScoreError(f"sheet rows {len(rows)} != {TOTAL_ROWS}")
    if list(rows[0].keys()) != [
        "blind_id",
        "claim_text",
        "evidence_text",
        "source_title",
        "section",
        "source_excerpt",
        "label",
        "notes",
    ]:
        raise BlindScoreError("sheet columns do not match the frozen blind sheet")
    ids = [row["blind_id"] for row in rows]
    if len(set(ids)) != TOTAL_ROWS:
        raise BlindScoreError("sheet contains duplicate blind_id values")
    manifest = read_json(manifest_path)
    if manifest.get("sheet_sha256") != sha256_file(sheet_path):
        raise BlindScoreError("sheet sha256 does not match the manifest")
    return rows


def _load_annotations(
    path: Path, expected_ids: set[str], annotator: str
) -> tuple[dict[str, str], dict[str, str]]:
    rows = read_csv(path)
    if len(rows) != TOTAL_ROWS:
        raise BlindScoreError(f"{annotator}: rows {len(rows)} != {TOTAL_ROWS}")
    labels: dict[str, str] = {}
    notes: dict[str, str] = {}
    for row in rows:
        blind_id = (row.get("blind_id") or "").strip()
        if blind_id not in expected_ids:
            raise BlindScoreError(f"{annotator}: unknown blind_id {blind_id!r}")
        label = (row.get("label") or "").strip()
        if label not in LABELS:
            raise BlindScoreError(f"{annotator}: {blind_id} has invalid label {label!r}")
        if blind_id in labels:
            raise BlindScoreError(f"{annotator}: duplicate row {blind_id}")
        labels[blind_id] = label
        notes[blind_id] = (row.get("notes") or "").strip()
    missing = expected_ids - set(labels)
    if missing:
        raise BlindScoreError(f"{annotator}: missing rows {sorted(missing)}")
    return labels, notes


def _load_mapping(path: Path, sheet_path: Path, required_ids: set[str]) -> dict[str, Any]:
    mapping = read_json(path)
    if mapping.get("schema") != "p3c_v35_human_blind_mapping_v1":
        raise BlindScoreError("mapping schema mismatch")
    if mapping.get("sheet_sha256") != sha256_file(sheet_path):
        raise BlindScoreError("mapping sheet sha256 does not match the blind sheet")
    items = mapping.get("items")
    if not isinstance(items, list) or len(items) != TOTAL_ROWS:
        raise BlindScoreError("mapping must contain 88 items")
    blind_ids: set[str] = set()
    for index, item in enumerate(items):
        raw_id = item.get("blind_id") if isinstance(item, dict) else None
        if raw_id is None or str(raw_id).strip() == "":
            raise BlindScoreError(
                f"mapping item #{index} is missing blind_id (mapping file problem)"
            )
        blind_ids.add(str(raw_id))
    if blind_ids != required_ids:
        raise BlindScoreError("mapping blind_ids do not match the sheet")

    unique_ids: list[str] = []
    groups: dict[str, list[str]] = defaultdict(list)
    for item in items:
        blind_id = str(item["blind_id"])
        claim_id = str(item.get("claim_id") or "")
        if not claim_id:
            raise BlindScoreError(f"mapping {blind_id} has no claim_id")
        groups[claim_id].append(blind_id)
        if str(item.get("is_duplicate")) == "false":
            unique_ids.append(blind_id)
    if len(unique_ids) != N_UNIQUE:
        raise BlindScoreError(f"mapping unique rows {len(unique_ids)} != {N_UNIQUE}")
    duplicate_pairs: list[tuple[str, str]] = []
    for claim_id, group in groups.items():
        if len(group) == 1:
            continue
        if len(group) != 2:
            raise BlindScoreError(f"claim {claim_id} has {len(group)} rows, expected 2")
        duplicate_pairs.append((group[0], group[1]))
    if len(duplicate_pairs) != N_DUPLICATES:
        raise BlindScoreError(f"mapping duplicate pairs {len(duplicate_pairs)} != {N_DUPLICATES}")
    return {
        "unique_ids": unique_ids,
        "duplicate_pairs": duplicate_pairs,
        "claim_ids": {str(item["blind_id"]): str(item["claim_id"]) for item in items},
    }


def _duplicate_consistency(
    labels: dict[str, str], pairs: list[tuple[str, str]]
) -> dict[str, Any]:
    details = [
        {
            "left": left,
            "right": right,
            "left_label": labels[left],
            "right_label": labels[right],
            "match": labels[left] == labels[right],
        }
        for left, right in pairs
    ]
    matches = sum(1 for item in details if item["match"])
    return {
        "matches": matches,
        "total": len(pairs),
        "rate": matches / len(pairs) if pairs else 0.0,
        "passed": matches >= 7,
        "details": details,
    }


def _load_adjudication(
    path: Path | None, disagreement_ids: set[str]
) -> tuple[dict[str, dict[str, str]], bool, list[str]]:
    if path is None:
        return {}, not disagreement_ids, []
    raw = read_json(path)
    items = raw.get("items")
    if isinstance(items, list):
        entries = {
            str(item.get("blind_id")): item
            for item in items
            if isinstance(item, dict) and item.get("blind_id")
        }
    elif isinstance(items, dict):
        entries = {str(key): value for key, value in items.items() if isinstance(value, dict)}
    else:
        raise BlindScoreError("adjudication.items must be a list or object")

    labels: dict[str, dict[str, str]] = {}
    missing_reason: list[str] = []
    for blind_id in disagreement_ids:
        entry = entries.get(blind_id)
        if entry is None:
            continue
        label = str(entry.get("label") or "").strip()
        if label not in LABELS:
            raise BlindScoreError(f"adjudication {blind_id} has invalid label {label!r}")
        reason = str(entry.get("notes") or "").strip()
        if not reason:
            # §7.5: every disagreement must carry a written reason. A blank
            # reason is treated as an incomplete adjudication, not a pass.
            missing_reason.append(blind_id)
            continue
        labels[blind_id] = {"label": label, "notes": reason}
    return labels, disagreement_ids.issubset(labels), missing_reason


def _uncertain_count(notes: dict[str, str]) -> int:
    pattern = re.compile(r"cannot[_ ]determine|unclear|无法判断", re.IGNORECASE)
    return sum(1 for value in notes.values() if pattern.search(value))


def _confusion(pairs: list[tuple[str, str]]) -> list[dict[str, Any]]:
    counts = Counter(pairs)
    rows = [
        {"annotator_a": left, "annotator_b": right, "count": count}
        for (left, right), count in sorted(counts.items())
    ]
    return rows


def score(
    *,
    sheet_path: Path,
    manifest_path: Path,
    mapping_path: Path,
    annotator_a_path: Path,
    annotator_b_path: Path,
    adjudication_path: Path | None,
    bootstrap_iterations: int,
    bootstrap_seed: int,
    out_dir: Path,
) -> dict[str, Any]:
    if bootstrap_iterations <= 0:
        raise BlindScoreError("bootstrap iterations must be positive")
    sheet_rows = _validate_sheet(sheet_path, manifest_path)
    expected_ids = {row["blind_id"] for row in sheet_rows}
    mapping = _load_mapping(mapping_path, sheet_path, expected_ids)
    labels_a, notes_a = _load_annotations(annotator_a_path, expected_ids, "annotator_a")
    labels_b, notes_b = _load_annotations(annotator_b_path, expected_ids, "annotator_b")

    duplicate_a = _duplicate_consistency(labels_a, mapping["duplicate_pairs"])
    duplicate_b = _duplicate_consistency(labels_b, mapping["duplicate_pairs"])
    duplicate_total_matches = duplicate_a["matches"] + duplicate_b["matches"]
    duplicate_total = duplicate_a["total"] + duplicate_b["total"]
    duplicate_total_rate = duplicate_total_matches / duplicate_total if duplicate_total else 0.0
    duplicate_passed = (
        duplicate_a["matches"] >= 7
        and duplicate_b["matches"] >= 7
        and duplicate_total_matches >= 14
    )

    unique_ids = mapping["unique_ids"]
    pairs = [(labels_a[blind_id], labels_b[blind_id]) for blind_id in unique_ids]
    observed = sum(1 for left, right in pairs if left == right) / len(pairs)
    kappa = cohens_kappa(pairs)
    pabak_value = pabak(pairs)
    intervals = bootstrap_intervals(
        pairs, iterations=bootstrap_iterations, seed=bootstrap_seed
    )
    disagreements = [
        {
            "blind_id": blind_id,
            "a_label": labels_a[blind_id],
            "b_label": labels_b[blind_id],
            "a_notes": notes_a[blind_id],
            "b_notes": notes_b[blind_id],
            "claim_text": next(row["claim_text"] for row in sheet_rows if row["blind_id"] == blind_id),
            "evidence_text": next(row["evidence_text"] for row in sheet_rows if row["blind_id"] == blind_id),
            "source_title": next(row["source_title"] for row in sheet_rows if row["blind_id"] == blind_id),
            "section": next(row["section"] for row in sheet_rows if row["blind_id"] == blind_id),
            "source_excerpt": next(row["source_excerpt"] for row in sheet_rows if row["blind_id"] == blind_id),
        }
        for blind_id in unique_ids
        if labels_a[blind_id] != labels_b[blind_id]
    ]
    disagreement_ids = {item["blind_id"] for item in disagreements}
    adjudication_labels, adjudication_complete, adjudication_missing_reason = (
        _load_adjudication(adjudication_path, disagreement_ids)
    )

    uncertain_a = _uncertain_count(notes_a)
    uncertain_b = _uncertain_count(notes_b)
    checks = {
        "rows_complete": len(labels_a) == TOTAL_ROWS and len(labels_b) == TOTAL_ROWS,
        "duplicate_consistency": duplicate_passed,
        "observed_agreement": observed >= 0.85,
        "kappa": kappa >= 0.60,
        "pabak_fallback": pabak_value >= 0.80,
        "uncertain": max(uncertain_a, uncertain_b) <= 8,
    }
    base_passed = all(
        checks[key]
        for key in ("rows_complete", "duplicate_consistency", "observed_agreement", "uncertain")
    )
    if not base_passed:
        status = "BLIND_REVIEW_FAILED"
    elif not adjudication_complete:
        status = "AWAITING_ADJUDICATION"
    elif checks["kappa"]:
        status = "BLIND_CONSENSUS_CANDIDATE"
    elif checks["pabak_fallback"]:
        status = "ADJUDICATED_HUMAN_GOLD_CANDIDATE"
    else:
        status = "BLIND_REVIEW_FAILED"

    final_labels: dict[str, str] = {}
    if adjudication_complete:
        for blind_id in unique_ids:
            a_label = labels_a[blind_id]
            b_label = labels_b[blind_id]
            final_labels[blind_id] = (
                a_label if a_label == b_label else adjudication_labels[blind_id]["label"]
            )

    report = {
        "schema": "p3c_v35_human_blind_score_v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "sheet": str(sheet_path),
        "sheet_sha256": sha256_file(sheet_path),
        "manifest": str(manifest_path),
        "manifest_sha256": sha256_file(manifest_path),
        "mapping": str(mapping_path),
        "mapping_sha256": sha256_file(mapping_path),
        "annotator_a": {
            "path": str(annotator_a_path),
            "sha256": sha256_file(annotator_a_path),
        },
        "annotator_b": {
            "path": str(annotator_b_path),
            "sha256": sha256_file(annotator_b_path),
        },
        "adjudication": (
            {
                "path": str(adjudication_path),
                "sha256": sha256_file(adjudication_path),
                "complete": adjudication_complete,
                "missing_reason": adjudication_missing_reason,
            }
            if adjudication_path is not None
            else None
        ),
        "n_rows": TOTAL_ROWS,
        "n_unique": N_UNIQUE,
        "n_duplicate_pairs": N_DUPLICATES,
        "label_distributions": {
            "annotator_a": dict(Counter(labels_a[blind_id] for blind_id in mapping["unique_ids"])),
            "annotator_b": dict(Counter(labels_b[blind_id] for blind_id in mapping["unique_ids"])),
        },
        "self_consistency": {
            "annotator_a": duplicate_a,
            "annotator_b": duplicate_b,
            "total": {
                "matches": duplicate_total_matches,
                "total": duplicate_total,
                "rate": duplicate_total_rate,
                "passed": duplicate_total_matches >= 14,
            },
        },
        "inter_annotator": {
            "n": len(pairs),
            "observed_agreement": observed,
            "kappa": kappa,
            "pabak": pabak_value,
            "bootstrap_iterations": bootstrap_iterations,
            "bootstrap_seed": bootstrap_seed,
            "bootstrap_95ci": intervals,
            "confusion": _confusion(pairs),
            "disagreement_count": len(disagreements),
            "disagreement_ids": [item["blind_id"] for item in disagreements],
        },
        "uncertain": {
            "annotator_a": uncertain_a,
            "annotator_b": uncertain_b,
            "threshold": 8,
        },
        "gate": {
            "checks": checks,
            "base_passed": base_passed,
            "adjudication_complete": adjudication_complete,
            "adjudication_reason_complete": not adjudication_missing_reason,
            "passed": status in ("BLIND_CONSENSUS_CANDIDATE", "ADJUDICATED_HUMAN_GOLD_CANDIDATE"),
        },
        "status": status,
        "status_suggestion": (
            "PENDING_V_LAYER_AND_USER_ACCEPTANCE"
            if status in ("BLIND_CONSENSUS_CANDIDATE", "ADJUDICATED_HUMAN_GOLD_CANDIDATE")
            else status
        ),
        "human_blind": True,
        "annotator_count": 2,
        "adjudicator_count": 1 if adjudication_complete else 0,
        "blind_to_ai_gold": True,
        "effective": False,
        "v_layer": {
            "status": "NOT_CHECKED_BY_THIS_SCRIPT",
            "required": "V100 identity + 20/20 human supported spot check",
        },
        "final_labels": final_labels,
        "notes": [
            "Two annotator files and a coordinator-only mapping are required; this script never fabricates labels.",
            "effective=false until the V-layer checks and explicit user acceptance are recorded.",
            "The AI gold is never overwritten by this score.",
        ],
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "human_blind_score_v35.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (out_dir / "human_blind_score_v35.md").write_text(
        render_markdown(report), encoding="utf-8"
    )
    (out_dir / "human_blind_adjudication_template_v35.json").write_text(
        json.dumps(
            {
                "schema": "p3c_v35_human_blind_adjudication_v1",
                "sheet_sha256": report["sheet_sha256"],
                "annotator_a_sha256": report["annotator_a"]["sha256"],
                "annotator_b_sha256": report["annotator_b"]["sha256"],
                "instructions": "For every item, fill label with supported/partial/unsupported and notes with a reason. Do not consult AI gold or judge outputs.",
                "items": [
                    {
                        "blind_id": item["blind_id"],
                        "claim_text": item["claim_text"],
                        "evidence_text": item["evidence_text"],
                        "source_title": item["source_title"],
                        "section": item["section"],
                        "source_excerpt": item["source_excerpt"],
                        "a_label": item["a_label"],
                        "b_label": item["b_label"],
                        "a_notes": item["a_notes"],
                        "b_notes": item["b_notes"],
                        "label": "",
                        "notes": "",
                    }
                    for item in disagreements
                ],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return report


def render_markdown(report: dict[str, Any]) -> str:
    checks = report["gate"]["checks"]
    lines = [
        "# v3.5 人工盲标评分（N80）",
        "",
        f"- 状态：**{report['status']}**",
        f"- 建议：`{report['status_suggestion']}`；`effective=false`",
        f"- 80 条唯一 claim；88 行含 8 对隐藏重复",
        f"- 两人 observed agreement：**{report['inter_annotator']['observed_agreement']:.4f}**",
        f"- 3 类 Cohen's κ：**{report['inter_annotator']['kappa']:.4f}**",
        f"- PABAK：**{report['inter_annotator']['pabak']:.4f}**",
        f"- 分歧：**{report['inter_annotator']['disagreement_count']}** 条；"
        f"裁决完成：**{report['gate']['adjudication_complete']}**",
        "",
        "## 自身一致性（8 对隐藏重复）",
        "",
        "| 标注者 | 一致 | 合计 | 结果 |",
        "|---|---:|---:|---|",
    ]
    for key in ("annotator_a", "annotator_b"):
        item = report["self_consistency"][key]
        lines.append(
            f"| {key} | {item['matches']} | {item['total']} | {'PASS' if item['passed'] else 'FAIL'} |"
        )
    total = report["self_consistency"]["total"]
    lines.append(
        f"| 合计 | {total['matches']} | {total['total']} | {'PASS' if total['passed'] else 'FAIL'} |"
    )
    lines.extend(
        [
            "",
            "## 门禁检查",
            "",
            "| 检查 | 结果 |",
            "|---|---|",
        ]
    )
    for key, value in checks.items():
        lines.append(f"| `{key}` | {'PASS' if value else 'FAIL'} |")
    intervals = report["inter_annotator"]["bootstrap_95ci"]
    lines.extend(
        [
            "",
            "## 95% bootstrap CI",
            "",
            f"- agreement：[{intervals['observed_agreement'][0]:.4f}, {intervals['observed_agreement'][1]:.4f}]",
            f"- κ：[{intervals['kappa'][0]:.4f}, {intervals['kappa'][1]:.4f}]",
            f"- PABAK：[{intervals['pabak'][0]:.4f}, {intervals['pabak'][1]:.4f}]",
            "",
            "## 边界",
            "",
            "- 本脚本只读两名标注者的 CSV 与协调人 mapping；不生成人工标签。",
            "- `effective=false`；V 层 100/100 等式与 20/20 抽检需另行完成并经用户验收。",
            "- 分歧必须 100% 经第三名人工裁决；裁决模板已写入 `human_blind_adjudication_template_v35.json`。",
            "- 不覆盖 v3.5 的 AI gold、packet、prompt、score 或 gate。",
            "",
        ]
    )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sheet", type=Path, default=DEFAULT_SHEET)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--mapping", type=Path, required=True)
    parser.add_argument("--annotator-a", type=Path, required=True)
    parser.add_argument("--annotator-b", type=Path, required=True)
    parser.add_argument("--adjudication", type=Path, default=None)
    parser.add_argument("--bootstrap", type=int, default=10_000)
    parser.add_argument("--seed", type=int, default=20261124)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)

    report = score(
        sheet_path=args.sheet,
        manifest_path=args.manifest,
        mapping_path=args.mapping,
        annotator_a_path=args.annotator_a,
        annotator_b_path=args.annotator_b,
        adjudication_path=args.adjudication,
        bootstrap_iterations=args.bootstrap,
        bootstrap_seed=args.seed,
        out_dir=args.out,
    )
    print(
        json.dumps(
            {
                "status": report["status"],
                "observed_agreement": report["inter_annotator"]["observed_agreement"],
                "kappa": report["inter_annotator"]["kappa"],
                "pabak": report["inter_annotator"]["pabak"],
                "disagreements": report["inter_annotator"]["disagreement_count"],
                "out": str(args.out),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

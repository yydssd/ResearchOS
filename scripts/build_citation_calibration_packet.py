"""Build a blinded 50-claim citation calibration packet from round3.

The packet deliberately hides the original judge labels.  A separate private
gold file is written for the comparison step and must not be shown to the
annotator.  Does not call any API.
"""

from __future__ import annotations

import argparse
import json
import random
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

DEFAULT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = DEFAULT_ROOT / "reports" / "bench-p8-round3" / "final2-a" / "bench.db"
DEFAULT_SCORECARD = DEFAULT_ROOT / "reports" / "bench-p8-round3" / "final2-a" / "scorecard.json"
DEFAULT_LABELS = DEFAULT_ROOT / "docs" / "evaluation" / "citation-support-full" / "judge_A_labels.json"
DEFAULT_OUT_DIR = DEFAULT_ROOT / "docs" / "evaluation" / "citation-calibration-50"

# Per-task quotas for the 50-item packet.  Totals: 30 supported, 8 partial,
# 7 unclear, 5 unsupported.  The distribution follows the observed label
# availability per round3 task (aioir_002/005 have very few partials).
_QUOTAS: dict[int, dict[str, int]] = {
    0: {"supported": 6, "partial": 3, "unclear": 1, "unsupported": 1},
    1: {"supported": 6, "partial": 1, "unclear": 2, "unsupported": 1},
    2: {"supported": 6, "partial": 2, "unclear": 1, "unsupported": 1},
    3: {"supported": 6, "partial": 1, "unclear": 2, "unsupported": 1},
    4: {"supported": 6, "partial": 1, "unclear": 1, "unsupported": 1},
}

LABEL_DEFINITIONS = {
    "supported": "The evidence directly entails the claim as written, including its key quantitative value or condition.",
    "partial": "The evidence supports only part of the claim, a weaker version, or a claim whose added condition is not supported.",
    "unclear": "The evidence is ambiguous, incomplete, or insufficient for a confident support judgment.",
    "unsupported": "The evidence contradicts the claim, is unrelated, or does not support the claim.",
}


def _load_task_map(scorecard_path: Path) -> dict[str, str]:
    data = json.loads(scorecard_path.read_text(encoding="utf-8"))
    task_map: dict[str, str] = {}
    for result in data.get("results", []):
        sc = result.get("scorecard", {})
        if sc.get("variant") != "researchos":
            continue
        if result.get("run_id") and result.get("task_id"):
            task_map[result["run_id"]] = result["task_id"]
    return task_map


def _load_claims(db_path: Path) -> dict[str, dict[str, Any]]:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            """
            SELECT c.id AS claim_id, c.run_id, c.text AS claim_text,
                   c.scope, c.conditions,
                   e.id AS evidence_id, e.text AS evidence_text,
                   e.source_version_id, e.section, e.page_label,
                   e.char_start, e.char_end
            FROM claims c
            JOIN claim_evidence_relations r ON r.claim_id = c.id
            JOIN evidence e ON e.id = r.evidence_id
            WHERE c.status = 'SUPPORTED'
              AND r.relation = 'SUPPORTS'
            ORDER BY c.id, e.id
            """
        ).fetchall()
    finally:
        conn.close()

    # Keep the smallest evidence id per claim, matching the production
    # aggregation convention.
    by_claim: dict[str, dict[str, Any]] = {}
    for row in rows:
        claim_id = row["claim_id"]
        if claim_id not in by_claim:
            by_claim[claim_id] = dict(row)
    return by_claim


def _select(claims: dict[str, dict[str, Any]], labels: dict[str, str], task_map: dict[str, str], seed: int) -> list[dict[str, Any]]:
    rng = random.Random(seed)
    by_task_label: dict[tuple[str, str], list[str]] = defaultdict(list)
    for claim_id, claim in claims.items():
        task_id = task_map.get(claim["run_id"])
        label = labels.get(claim_id)
        if task_id and label in LABEL_DEFINITIONS:
            by_task_label[(task_id, label)].append(claim_id)

    task_ids = sorted({task for task, _ in by_task_label})
    selected: list[dict[str, Any]] = []
    for task_index, task_id in enumerate(task_ids[:5]):
        quota = _QUOTAS[task_index]
        for label, count in quota.items():
            pool = sorted(by_task_label.get((task_id, label), []))
            if len(pool) < count:
                # This should not happen with the current distribution; fail
                # loudly rather than silently changing the sampling frame.
                raise SystemExit(
                    f"not enough {label} claims for {task_id}: need {count}, have {len(pool)}"
                )
            chosen = rng.sample(pool, count)
            for claim_id in chosen:
                selected.append({"claim_id": claim_id, "task_id": task_id, **claims[claim_id]})

    if len(selected) != 50:
        raise SystemExit(f"expected 50 selected claims, got {len(selected)}")
    return selected


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--scorecard", type=Path, default=DEFAULT_SCORECARD)
    parser.add_argument("--labels", type=Path, default=DEFAULT_LABELS)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--seed", type=int, default=20261118)
    args = parser.parse_args()

    task_map = _load_task_map(args.scorecard)
    claims = _load_claims(args.db)
    label_payload = json.loads(args.labels.read_text(encoding="utf-8"))
    labels = label_payload["labels"]
    selected = _select(claims, labels, task_map, args.seed)

    packet_items: list[dict[str, Any]] = []
    private_gold: list[dict[str, Any]] = []
    for i, item in enumerate(selected, start=1):
        item_id = f"cal_{i:03d}"
        packet_items.append(
            {
                "item_id": item_id,
                "task_id": item["task_id"],
                "claim_id": item["claim_id"],
                "claim_text": item["claim_text"],
                "evidence_text": item["evidence_text"],
                "evidence_meta": {
                    "source_version_id": item["source_version_id"],
                    "section": item["section"],
                    "page_label": item["page_label"],
                    "char_start": item["char_start"],
                    "char_end": item["char_end"],
                },
                "claim_scope": item["scope"],
                "claim_conditions": item["conditions"],
            }
        )
        private_gold.append(
            {
                "item_id": item_id,
                "task_id": item["task_id"],
                "claim_id": item["claim_id"],
                "judge_a_label": labels[item["claim_id"]],
            }
        )

    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir / "packet.json").write_text(
        json.dumps(
            {
                "packet_id": "citation-calibration-50-v1",
                "items": packet_items,
                "label_definitions": LABEL_DEFINITIONS,
                "instructions": (
                    "Read each claim and its evidence independently. Assign exactly one "
                    "label from label_definitions. Do not use outside knowledge and do "
                    "not infer from the claim id. Return one JSON object per item."
                ),
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    (args.out_dir / "private_gold.json").write_text(
        json.dumps({"items": private_gold}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    counts = Counter(item["judge_a_label"] for item in private_gold)
    task_counts = Counter(item["task_id"] for item in private_gold)
    print(json.dumps({"counts": counts, "tasks": task_counts}, ensure_ascii=False, indent=2))
    print(f"wrote {args.out_dir / 'packet.json'}")
    print(f"wrote {args.out_dir / 'private_gold.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

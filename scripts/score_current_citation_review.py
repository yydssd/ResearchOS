"""Score the current 30-item citation-support human review.

This does not upgrade `citation_support`. It reports exact agreement and
Cohen's kappa against the frozen AI labels, and flags any human label that
contradicts a previously adjudicated item. The sample is boundary-enriched, so
even a passing kappa would not estimate population prevalence.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

LABELS = ("supported", "partial", "unsupported", "unclear")
REPO = Path(__file__).resolve().parents[1]


def _kappa(pairs: list[tuple[str, str]]) -> dict:
    n = len(pairs)
    if not n:
        return {"n": 0, "observed": None, "kappa": None, "pabak": None, "matrix": {}}
    observed = sum(human == ai for human, ai in pairs) / n
    human_counts = Counter(human for human, _ in pairs)
    ai_counts = Counter(ai for _, ai in pairs)
    expected = sum(human_counts[label] * ai_counts[label] for label in LABELS) / (n * n)
    kappa = (observed - expected) / (1 - expected) if expected < 1 else None
    matrix = {human: {ai: 0 for ai in LABELS} for human in LABELS}
    for human, ai in pairs:
        matrix[human][ai] += 1
    return {
        "n": n,
        "observed": round(observed, 4),
        "kappa": round(kappa, 4) if kappa is not None else None,
        "pabak": round(2 * observed - 1, 4),
        "matrix": matrix,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--labels", type=Path, required=True)
    parser.add_argument("--key", type=Path, required=True)
    parser.add_argument("--prior-anchors", type=Path, default=None)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)

    labels = json.loads(args.labels.read_text(encoding="utf-8"))
    key = json.loads(args.key.read_text(encoding="utf-8"))
    if set(labels) != set(key):
        raise SystemExit(f"label/key mismatch: {sorted(set(labels) ^ set(key))}")
    invalid = {item: label for item, label in labels.items() if label not in LABELS}
    if invalid:
        raise SystemExit(f"invalid labels: {invalid}")

    pairs = [(labels[item], key[item]["ai_label"]) for item in sorted(labels)]
    overall = _kappa(pairs)
    by_system = {}
    for system in sorted({row["system"] for row in key.values()}):
        system_pairs = [
            (labels[item], key[item]["ai_label"])
            for item in sorted(labels)
            if key[item]["system"] == system
        ]
        by_system[system] = _kappa(system_pairs)

    anchors = {}
    if args.prior_anchors and args.prior_anchors.exists():
        doc = json.loads(args.prior_anchors.read_text(encoding="utf-8"))
        anchors = {row["item_id"]: row["label"] for row in doc.get("anchors", [])}
    conflicts = {}
    for review_id, row in key.items():
        anchor = anchors.get(row["item_id"])
        if anchor and labels[review_id] != anchor:
            conflicts[row["item_id"]] = {
                "human": labels[review_id],
                "prior": anchor,
                "review_id": review_id,
            }
    passed = (
        overall["n"] == 30
        and overall["kappa"] is not None
        and overall["kappa"] >= 0.60
        and len({labels[item] for item in labels}) > 1
    )
    payload = {
        "schema": "current-citation-human-review-score-v1",
        "n": overall["n"],
        "status": "HUMAN_REVIEW_30_PASSED_GATE" if passed else "HUMAN_REVIEW_30_FAILED_GATE",
        "gate": "kappa >= 0.60 on 30 items with more than one human label",
        "overall": overall,
        "by_system": by_system,
        "human_counts": dict(Counter(labels.values())),
        "ai_counts": dict(Counter(key[item]["ai_label"] for item in key)),
        "prior_anchor_conflicts": conflicts,
        "sampling_note": (
            "Boundary-enriched: all non-supported AI items were included. "
            "No prevalence estimate; this is an agreement/kappa check, not a population accuracy."
        ),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.with_suffix(".json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    lines = [
        "# 当前 30 条 citation-support 人工复核评分",
        "",
        f"- 状态：**{payload['status']}**",
        f"- n：{overall['n']}",
        f"- exact：{overall['observed']:.1%}",
        f"- Cohen's κ：{overall['kappa']:.4f}" if overall["kappa"] is not None else "- Cohen's κ：n/a",
        f"- PABAK：{overall['pabak']:.4f}",
        f"- 门禁：{payload['gate']}",
        "",
        "## 分系统",
        "",
        "| 系统 | n | exact | κ |",
        "|---|---:|---:|---:|",
    ]
    for system, metric in by_system.items():
        lines.append(
            f"| {system} | {metric['n']} | {metric['observed']:.1%} | "
            f"{metric['kappa'] if metric['kappa'] is not None else 'n/a'} |"
        )
    lines.extend(
        [
            "",
            "## 边界",
            "",
            payload["sampling_note"],
            "",
            "本评分不改变 `report_citation_support=NOT_MEASURED`；"
            "未通过门禁时也不能用这批标签校准主指标。",
            "",
        ]
    )
    if conflicts:
        lines.extend(["## 与旧人工锚点冲突", ""])
        for item, conflict in conflicts.items():
            lines.append(
                f"- `{item}`：本次 `{conflict['human']}`，旧裁决 `{conflict['prior']}`"
            )
    args.out.with_suffix(".md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({"status": payload["status"], **overall}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

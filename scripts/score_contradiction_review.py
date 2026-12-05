"""Score the blinded P5 contradiction review pack.

Inputs are `labels_template.json` filled by the reviewer and the private key
from `build_contradiction_review.py`. The output reports exact agreement and a
per-relation confusion matrix. `TRUE_CONTRADICTION` recall is only defined when
the reviewer labels at least one pair as a true contradiction; otherwise the
script says so instead of printing a zero-recall claim.

    python scripts/score_contradiction_review.py `
        --labels reports/contradiction-review/labels_filled.json `
        --key reports/contradiction-review/private_key.json `
        --out reports/contradiction-review/score
"""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

LABELS = (
    "TRUE_CONTRADICTION",
    "SCOPE_DIFFERENCE",
    "EXPERIMENTAL_INCOMPATIBILITY",
    "COMPLEMENTARY",
    "INSUFFICIENT_EVIDENCE",
    "NOT_A_PAIR",
)
REPO = Path(__file__).resolve().parents[1]


def _normalise(value: str | None) -> str | None:
    if value is None:
        return None
    text = str(value).strip().upper().replace("-", "_").replace(" ", "_")
    aliases = {
        "TRUE": "TRUE_CONTRADICTION",
        "CONTRADICTION": "TRUE_CONTRADICTION",
        "SCOPE": "SCOPE_DIFFERENCE",
        "INCOMPATIBLE": "EXPERIMENTAL_INCOMPATIBILITY",
        "INSUFFICIENT": "INSUFFICIENT_EVIDENCE",
        "NOT_A_CLAIM_PAIR": "NOT_A_PAIR",
        "DUPLICATE": "NOT_A_PAIR",
        "META": "NOT_A_PAIR",
    }
    text = aliases.get(text, text)
    if text not in LABELS:
        raise ValueError(f"unknown label {value!r}; allowed: {', '.join(LABELS)}")
    return text


def _kappa(pairs: list[tuple[str, str]]) -> float | None:
    if not pairs:
        return None
    observed = sum(a == b for a, b in pairs) / len(pairs)
    left = Counter(a for a, _ in pairs)
    right = Counter(b for _, b in pairs)
    expected = sum(left[label] * right[label] for label in LABELS) / (len(pairs) ** 2)
    if expected == 1:
        return None
    return (observed - expected) / (1 - expected)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--labels", type=Path, required=True)
    parser.add_argument("--key", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)

    labels = json.loads(args.labels.read_text(encoding="utf-8"))
    key = json.loads(args.key.read_text(encoding="utf-8"))
    missing = sorted(set(key) - set(labels))
    extra = sorted(set(labels) - set(key))
    if missing:
        raise SystemExit(f"missing labels for {missing[:5]} ({len(missing)} total)")
    if extra:
        raise SystemExit(f"labels contain unknown review ids: {extra[:5]}")

    rows = []
    for review_id in sorted(key):
        human = _normalise(labels[review_id])
        system = key[review_id]["system_relation"]
        rows.append({"review_id": review_id, "human": human, "system": system})
    unlabelled = [row["review_id"] for row in rows if row["human"] is None]
    if unlabelled:
        raise SystemExit(f"unlabelled items: {unlabelled[:5]} ({len(unlabelled)} total)")

    pairs = [(row["human"], row["system"]) for row in rows]
    exact = sum(human == system for human, system in pairs)
    confusion = defaultdict(Counter)
    for human, system in pairs:
        confusion[human][system] += 1
    by_system = {}
    for label in LABELS:
        entries = [row for row in rows if row["system"] == label]
        if not entries:
            continue
        correct = sum(row["human"] == label for row in entries)
        by_system[label] = {
            "n": len(entries),
            "correct": correct,
            "precision": correct / len(entries),
        }
    human_true = [row for row in rows if row["human"] == "TRUE_CONTRADICTION"]
    system_true = [row for row in rows if row["system"] == "TRUE_CONTRADICTION"]
    true_detected = sum(row["system"] == "TRUE_CONTRADICTION" for row in human_true)
    if human_true:
        true_recall = {
            "status": "MEASURED",
            "numerator": true_detected,
            "denominator": len(human_true),
            "value": true_detected / len(human_true),
        }
    else:
        true_recall = {
            "status": "NOT_MEASURED",
            "numerator": 0,
            "denominator": 0,
            "value": None,
            "note": "no reviewer-labelled TRUE_CONTRADICTION in this pack",
        }

    score = {
        "status": "CONTRADICTION_REVIEW_COMPLETE",
        "items": len(rows),
        "exact": exact,
        "exact_rate": exact / len(rows),
        "cohen_kappa": _kappa(pairs),
        "labels": dict(Counter(row["human"] for row in rows)),
        "system_relations": dict(Counter(row["system"] for row in rows)),
        "by_system_relation": by_system,
        "true_contradiction_recall": true_recall,
        "system_true_contradictions": len(system_true),
        "confusion": {human: dict(counts) for human, counts in confusion.items()},
        "rows": rows,
        "boundary": (
            "one reviewer, blinded to the system label; emitted pairs only, not a "
            "prevalence sample; recall is undefined without a human TRUE_CONTRADICTION"
        ),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.with_suffix(".json").write_text(
        json.dumps(score, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    lines = [
        "# P5 矛盾判定复核",
        "",
        f"- 条目：{len(rows)}",
        f"- 完全一致：{exact}/{len(rows)} = {exact / len(rows):.1%}",
        f"- Cohen's κ：{score['cohen_kappa'] if score['cohen_kappa'] is not None else 'N/A'}",
        f"- 人工标签分布：{score['labels']}",
        f"- 系统标签分布：{score['system_relations']}",
        "",
        "## 分关系精确率",
        "",
        "| system | n | correct | precision |",
        "|---|---:|---:|---:|",
    ]
    for label, item in by_system.items():
        lines.append(f"| {label} | {item['n']} | {item['correct']} | {item['precision']:.1%} |")
    lines.extend(
        [
            "",
            "## TRUE_CONTRADICTION 召回",
            "",
            f"- 状态：{true_recall['status']}",
            f"- 人工真矛盾：{len(human_true)}；系统判为真矛盾：{len(system_true)}；"
            f"其中命中：{true_detected}",
        ]
    )
    if true_recall["status"] == "NOT_MEASURED":
        lines.append("- 说明：本包没有人工真矛盾，召回分母为 0，不能报告召回率。")
    lines.extend(
        [
            "",
            "## 边界",
            "",
            "单审阅者、对系统标签盲；只覆盖系统已判定的对，不是总体抽样。"
            "结果可作为错误分析参考，不能单独升级 `contradiction_recall`。",
        ]
    )
    args.out.with_suffix(".md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {args.out.with_suffix('.json')} and {args.out.with_suffix('.md')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

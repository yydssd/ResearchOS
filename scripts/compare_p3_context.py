"""Compare the two P3 context-rubric passes (A and B).

A and B use independently worded prompts but the same model.  This script
measures exact agreement, Cohen's kappa and PABAK over the five quality labels,
plus agreement on the grounded/load-bearing flags.  It is **not** human
calibration and cannot upgrade `report_citation_support`.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DIR = REPO_ROOT / "reports" / "p8-closeout-p3-context" / "context-review"
DEFAULT_PACKET = DEFAULT_DIR / "context_packet.json"
DEFAULT_A = DEFAULT_DIR / "context_labels.json"
DEFAULT_B = DEFAULT_DIR / "context_labels_b.json"
DEFAULT_OUT = DEFAULT_DIR / "context_compare.json"
QUALITIES = ("strong", "adequate", "weak", "none", "unclear")


def _read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _labels_from(path: Path) -> dict[str, dict[str, object]]:
    payload = _read_json(path)
    labels = payload.get("labels")
    if not isinstance(labels, dict):
        raise ValueError(f"{path}: no labels mapping")
    return {str(k): dict(v) for k, v in labels.items()}


def cohen_kappa(pairs: list[tuple[str, str]]) -> float:
    if not pairs:
        return 0.0
    n = len(pairs)
    observed = sum(1 for a, b in pairs if a == b) / n
    left = Counter(a for a, _ in pairs)
    right = Counter(b for _, b in pairs)
    chance = sum(left[label] * right[label] for label in QUALITIES) / (n * n)
    if chance >= 1.0:
        return 1.0 if observed >= 1.0 else 0.0
    return (observed - chance) / (1 - chance)


def pabak(pairs: list[tuple[str, str]]) -> float:
    if not pairs:
        return 0.0
    return 2.0 * sum(1 for a, b in pairs if a == b) / len(pairs) - 1.0


def compare(
    claims: list[dict[str, object]],
    labels_a: dict[str, dict[str, object]],
    labels_b: dict[str, dict[str, object]],
) -> dict[str, object]:
    ids = [str(claim["claim_id"]) for claim in claims]
    missing_a = sorted(set(ids) - set(labels_a))
    missing_b = sorted(set(ids) - set(labels_b))
    extra_a = sorted(set(labels_a) - set(ids))
    extra_b = sorted(set(labels_b) - set(ids))
    if missing_a or missing_b or extra_a or extra_b:
        raise ValueError(
            "context A/B label/id mismatch: "
            f"missing_A={missing_a[:5]} missing_B={missing_b[:5]} "
            f"extra_A={extra_a[:5]} extra_B={extra_b[:5]}"
        )
    pairs = [
        (
            str(labels_a[cid]["context_quality"]),
            str(labels_b[cid]["context_quality"]),
        )
        for cid in ids
    ]
    n = len(ids)
    observed = sum(1 for a, b in pairs if a == b) / n if n else 0.0
    disagreements = []
    for claim in claims:
        cid = str(claim["claim_id"])
        qa = str(labels_a[cid]["context_quality"])
        qb = str(labels_b[cid]["context_quality"])
        if qa == qb:
            continue
        disagreements.append(
            {
                "claim_id": cid,
                "task_id": claim["task_id"],
                "A": qa,
                "B": qb,
                "context_clause_A": labels_a[cid].get("context_clause", ""),
                "context_clause_B": labels_b[cid].get("context_clause", ""),
                "reason_A": labels_a[cid].get("reason", ""),
                "reason_B": labels_b[cid].get("reason", ""),
            }
        )
    grounded_pairs = [
        (str(labels_a[cid]["grounded"]), str(labels_b[cid]["grounded"]))
        for cid in ids
    ]
    load_pairs = [
        (str(labels_a[cid]["load_bearing"]), str(labels_b[cid]["load_bearing"]))
        for cid in ids
    ]
    usable_pairs = [
        (
            str(labels_a[cid]["context_quality"]) in ("strong", "adequate"),
            str(labels_b[cid]["context_quality"]) in ("strong", "adequate"),
        )
        for cid in ids
    ]
    load_disagreements = []
    for claim in claims:
        cid = str(claim["claim_id"])
        la = str(labels_a[cid]["load_bearing"])
        lb = str(labels_b[cid]["load_bearing"])
        if la == lb:
            continue
        load_disagreements.append(
            {
                "claim_id": cid,
                "task_id": claim["task_id"],
                "A": la,
                "B": lb,
                "context_clause_A": labels_a[cid].get("context_clause", ""),
                "context_clause_B": labels_b[cid].get("context_clause", ""),
                "reason_A": labels_a[cid].get("reason", ""),
                "reason_B": labels_b[cid].get("reason", ""),
            }
        )
    by_task = {}
    for task_id in sorted({str(claim["task_id"]) for claim in claims}):
        task_ids = [str(claim["claim_id"]) for claim in claims if claim["task_id"] == task_id]
        task_pairs = [(str(labels_a[cid]["context_quality"]), str(labels_b[cid]["context_quality"])) for cid in task_ids]
        by_task[task_id] = {
            "n": len(task_ids),
            "agreement": sum(1 for a, b in task_pairs if a == b) / len(task_pairs)
            if task_pairs
            else 0.0,
            "A": {q: sum(1 for a, _ in task_pairs if a == q) for q in QUALITIES},
            "B": {q: sum(1 for _, b in task_pairs if b == q) for q in QUALITIES},
        }
    return {
        "schema": "p3-context-quality-compare-v1",
        "n": n,
        "agreement": observed,
        "kappa": cohen_kappa(pairs),
        "pabak": pabak(pairs),
        "usable_binary_agreement": sum(
            1 for a, b in usable_pairs if a == b
        )
        / n
        if n
        else 0.0,
        "quality_distribution": {
            "A": {q: sum(1 for a, _ in pairs if a == q) for q in QUALITIES},
            "B": {q: sum(1 for _, b in pairs if b == q) for q in QUALITIES},
        },
        "grounded_agreement": sum(1 for a, b in grounded_pairs if a == b) / n
        if n
        else 0.0,
        "load_bearing_agreement": sum(1 for a, b in load_pairs if a == b) / n
        if n
        else 0.0,
        "disagreement_ids": [item["claim_id"] for item in disagreements],
        "quality_disagreements": disagreements,
        "load_bearing_disagreement_ids": [
            item["claim_id"] for item in load_disagreements
        ],
        "load_bearing_disagreements": load_disagreements,
        "by_task": by_task,
        "status": "MODEL_MODEL_STABILITY_ONLY",
        "note": (
            "Same model, independently worded prompts; this is a stability check, "
            "not human calibration. It does not change report_citation_support "
            "or the P8 gate."
        ),
    }


def _fmt(value: object) -> str:
    if value is None:
        return "NOT_MEASURED"
    return f"{float(value):.4f}"


def render_markdown(result: dict[str, object]) -> str:
    dist_a = result["quality_distribution"]["A"]
    dist_b = result["quality_distribution"]["B"]
    lines = [
        "# P3 context rubric A/B comparison",
        "",
        f"- **样本**：{result['n']} 条 claim",
        f"- **状态**：**{result['status']}**，不是 human calibration，也不是 citation support",
        f"- **A/B 原始一致率**：{_fmt(result['agreement'])}",
        f"- **usable vs weak/none 二分类一致率**：{_fmt(result['usable_binary_agreement'])}",
        f"- **Cohen κ**：{_fmt(result['kappa'])}",
        f"- **PABAK**：{_fmt(result['pabak'])}",
        f"- **grounded 一致率**：{_fmt(result['grounded_agreement'])}",
        f"- **load-bearing 一致率**：{_fmt(result['load_bearing_agreement'])}",
        "",
        "## 质量分布",
        "",
        "| quality | A | B |",
        "|---|---:|---:|",
    ]
    for q in QUALITIES:
        lines.append(f"| {q} | {dist_a[q]} | {dist_b[q]} |")
    lines += [
        "",
        "## 每任务一致率",
        "",
        "| task | n | agreement |",
        "|---|---:|---:|",
    ]
    for task_id, item in result["by_task"].items():
        lines.append(f"| {task_id} | {item['n']} | {_fmt(item['agreement'])} |")
    lines += [
        "",
        "## 质量标签分歧",
        "",
    ]
    if not result["quality_disagreements"]:
        lines.append("- 无。")
    for item in result["quality_disagreements"]:
        lines.append(
            f"- `{item['claim_id']}`：A **{item['A']}** / B **{item['B']}**；"
            f"A reason: {item['reason_A']}；B reason: {item['reason_B']}"
        )
    lines += [
        "",
        "## load-bearing 分歧",
        "",
    ]
    if not result["load_bearing_disagreements"]:
        lines.append("- 无。")
    for item in result["load_bearing_disagreements"]:
        lines.append(
            f"- `{item['claim_id']}`：A **{item['A']}** / B **{item['B']}**；"
            f"context: {item['context_clause_A'] or item['context_clause_B'] or '∅'}"
        )
    lines += [
        "",
        "## 边界",
        "",
        "- 两遍使用同一 `deepseek-flash`，只是 prompt 措辞独立；这不是人工校准，也不能替代 `report_citation_support`。",
        "- κ 低于 0.60 时，只能说明 rubric 不稳定，不能把任一遍当 gate。",
        "- `grounded=34/34` 两遍一致，只能说明没有发现 context 引入 excerpt 之外的事实元素；`load_bearing` 不稳定，不能当 gate。",
    ]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packet", type=Path, default=DEFAULT_PACKET)
    parser.add_argument("--labels-a", type=Path, default=DEFAULT_A)
    parser.add_argument("--labels-b", type=Path, default=DEFAULT_B)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument(
        "--status",
        default=None,
        help="override the status tag (e.g. a vs a2 input-gap recheck)",
    )
    parser.add_argument(
        "--note",
        default=None,
        help="override the boundary note for non-A/B comparisons",
    )
    args = parser.parse_args(argv)
    packet = _read_json(args.packet)
    result = compare(
        packet["claims"],
        _labels_from(args.labels_a),
        _labels_from(args.labels_b),
    )
    if args.status:
        result["status"] = args.status
    if args.note:
        result["note"] = args.note
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    md_path = args.out.with_suffix(".md")
    md_path.write_text(render_markdown(result), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print(f"wrote {args.out} and {md_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

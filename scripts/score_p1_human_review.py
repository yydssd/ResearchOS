"""Score the exported labels from the P1 30-claim human blind review page.

This is a **single-reviewer** comparison against the frozen A_v6/A_v2 screening
labels.  It is deliberately not a human-human calibration gate: the sample is
stratified and the second independent human reviewer does not exist yet.

Run after placing the exported JSON in the review directory:
    python scripts/score_p1_human_review.py --labels reports/.../p1_human_labels_....json
"""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
REVIEW_DIR = ROOT / "reports" / "full-paper-test-llm" / "p1-human-review"
KEY_PATH = REVIEW_DIR / "private_key.json"
DEFAULT_OUT = REVIEW_DIR / "human_review_score"
LABELS = ("supported", "partial", "unsupported", "unclear")
LABEL_ZH = {
    "supported": "支持",
    "partial": "部分支持",
    "unsupported": "不支持",
    "unclear": "无法判定",
    "unlabeled": "未标注",
}


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _kappa(pairs: list[tuple[str, str]]) -> dict[str, Any]:
    """Cohen's kappa over the four ordinal labels, plus PABAK."""
    n = len(pairs)
    if n == 0:
        return {
            "n": 0,
            "observed_agreement": None,
            "kappa": None,
            "kappa_interpretable": False,
            "kappa_status": "NO_PAIRS",
            "pabak": None,
            "human_unique_labels": 0,
            "ai_unique_labels": 0,
        }
    matrix = {a: Counter() for a in LABELS}
    for human, ai in pairs:
        matrix[human][ai] += 1
    observed = sum(matrix[label][label] for label in LABELS) / n
    human_counts = Counter(human for human, _ in pairs)
    ai_counts = Counter(ai for _, ai in pairs)
    human_unique = len(human_counts)
    ai_unique = len(ai_counts)
    expected = sum(human_counts[label] * ai_counts[label] for label in LABELS) / (n * n)
    kappa = None if expected >= 1 else (observed - expected) / (1 - expected)
    constant_rater = human_unique <= 1 or ai_unique <= 1
    if kappa is None:
        kappa_status = "NOT_ESTIMABLE_EXPECTED_AGREEMENT_ONE"
    elif constant_rater:
        kappa_status = "NOT_INTERPRETABLE_CONSTANT_RATER"
    else:
        kappa_status = "ESTIMATED"
    return {
        "n": n,
        "observed_agreement": round(observed, 4),
        "kappa": None if kappa is None else round(kappa, 4),
        "kappa_interpretable": not constant_rater and kappa is not None,
        "kappa_status": kappa_status,
        "pabak": round(2 * observed - 1, 4),
        "human_unique_labels": human_unique,
        "ai_unique_labels": ai_unique,
        "human_counts": dict(human_counts),
        "ai_counts": dict(ai_counts),
        "matrix": {a: dict(matrix[a]) for a in LABELS},
    }


def _load_labels(path: Path, key: dict[str, Any]) -> tuple[dict[str, dict[str, str]], str]:
    payload = _read_json(path)
    if payload.get("batch_id") != key["batch_id"]:
        raise ValueError(f"batch mismatch: {payload.get('batch_id')} != {key['batch_id']}")
    raw = payload.get("labels")
    if not isinstance(raw, dict):
        raise ValueError("labels JSON has no `labels` object")
    expected = {item["anon_id"] for item in key["items"]}
    unknown = sorted(set(raw) - expected)
    if unknown:
        raise ValueError(f"unknown anon ids: {unknown}")
    clean: dict[str, dict[str, str]] = {}
    for anon in sorted(expected):
        entry = raw.get(anon) or {}
        label = str(entry.get("label") or "unlabeled")
        if label not in {*LABELS, "unlabeled"}:
            raise ValueError(f"{anon}: invalid label {label!r}")
        clean[anon] = {"label": label, "note": str(entry.get("note") or "")}
    return clean, str(payload.get("reviewer") or "")


def _subset_metrics(
    items: list[dict[str, Any]], human: dict[str, dict[str, str]]
) -> dict[str, Any]:
    labeled = [item for item in items if human[item["anon_id"]]["label"] != "unlabeled"]
    pairs_v6 = [(human[item["anon_id"]]["label"], str(item["ai_label_a_v6"])) for item in labeled]
    pairs_v2 = [(human[item["anon_id"]]["label"], str(item["ai_label_a_v2"])) for item in labeled]
    return {
        "n_items": len(items),
        "n_labeled": len(labeled),
        "agreement_a_v6": _kappa(pairs_v6),
        "agreement_a_v2": _kappa(pairs_v2),
    }


def _score(
    key: dict[str, Any],
    human: dict[str, dict[str, str]],
    reviewer: str | None = None,
) -> dict[str, Any]:
    items = key["items"]
    labeled = [item for item in items if human[item["anon_id"]]["label"] != "unlabeled"]
    self_ref = [item for item in items if item.get("evidence_equals_claim")]
    independent = [item for item in items if not item.get("evidence_equals_claim")]
    pairs_v6 = [
        (human[item["anon_id"]]["label"], str(item["ai_label_a_v6"]))
        for item in labeled
        if item["ai_label_a_v6"] in LABELS
    ]
    pairs_v2 = [
        (human[item["anon_id"]]["label"], str(item["ai_label_a_v2"]))
        for item in labeled
        if item["ai_label_a_v2"] in LABELS
    ]
    disagreements = []
    for item in labeled:
        human_label = human[item["anon_id"]]["label"]
        if human_label != item["ai_label_a_v6"]:
            disagreements.append(
                {
                    "anon_id": item["anon_id"],
                    "item_id": item["item_id"],
                    "system": item["system"],
                    "task_id": item["task_id"],
                    "evidence_equals_claim": bool(item.get("evidence_equals_claim")),
                    "human": human_label,
                    "a_v6": item["ai_label_a_v6"],
                    "a_v2": item["ai_label_a_v2"],
                    "note": human[item["anon_id"]]["note"],
                }
            )
    by_system: dict[str, Any] = {}
    for system in sorted({item["system"] for item in items}):
        subset = [item for item in labeled if item["system"] == system]
        by_system[system] = {
            "n_labeled": len(subset),
            "exact_v6": sum(human[item["anon_id"]]["label"] == item["ai_label_a_v6"] for item in subset),
            "exact_v2": sum(human[item["anon_id"]]["label"] == item["ai_label_a_v2"] for item in subset),
        }
    status = "COMPLETE_SINGLE_REVIEWER" if len(labeled) == len(items) else "INCOMPLETE_REVIEW"
    notes = [
        "This is one reviewer against frozen model labels, not a human-human κ gate.",
        "The sample is stratified and boundary-enriched; do not read these rates as population estimates.",
        "Under the user's current policy, a claim may be composed as context + evidence; an evidence sentence identical to the claim is not treated as a defect and may be labeled supported. The split is descriptive, not a penalty.",
        "`report_citation_support` remains NOT_MEASURED until a genuinely independent human calibration is complete.",
    ]
    if len({human[item["anon_id"]]["label"] for item in labeled}) <= 1:
        notes.append(
            "The reviewer used one label for every claim; Cohen's κ is reported for completeness but is not interpretable under a constant rater. Use exact agreement and PABAK for this batch."
        )
    return {
        "schema": "p1-human-review-score-v1",
        "batch_id": key["batch_id"],
        "status": status,
        "reviewer": reviewer,
        "n_items": len(items),
        "n_labeled": len(labeled),
        "reviewer_constant_labels": len({human[item["anon_id"]]["label"] for item in labeled}) <= 1,
        "human_counts": dict(Counter(human[item["anon_id"]]["label"] for item in items)),
        "agreement_a_v6": _kappa(pairs_v6),
        "agreement_a_v2": _kappa(pairs_v2),
        "by_evidence_overlap": {
            "evidence_equals_claim": _subset_metrics(self_ref, human),
            "independent": _subset_metrics(independent, human),
        },
        "evidence_equals_claim_policy": "user_conservative_supported",
        "by_system": by_system,
        "disagreements": disagreements,
        "notes": [
            "This is one reviewer against frozen model labels, not a human-human κ gate.",
            "The sample is stratified and boundary-enriched; do not read these rates as population estimates.",
            "Under the user's current policy, a claim may be composed as context + evidence; an evidence sentence identical to the claim is not treated as a defect and may be labeled supported. The split is descriptive, not a penalty.",
            "`report_citation_support` remains NOT_MEASURED until a genuinely independent human calibration is complete.",
        ],
    }


def _markdown(score: dict[str, Any], labels_path: Path) -> str:
    def fmt(metric: dict[str, Any]) -> str:
        if metric["n"] == 0:
            return "n=0，无法计算"
        kappa = metric["kappa"]
        kappa_text = f"κ={kappa if kappa is not None else 'null'}"
        if metric.get("kappa_interpretable") is False and kappa is not None:
            kappa_text += f"（不可解释：{metric['kappa_status']}）"
        return (
            f"n={metric['n']}，exact={metric['observed_agreement']:.4f}，"
            f"{kappa_text}，PABAK={metric['pabak']:.4f}"
        )

    lines = [
        "# P1 全文人工复核评分（单审阅者）",
        "",
        f"> 标签文件：`{labels_path}`",
        f"> 审阅者：**{score.get('reviewer') or '未填写'}**",
        f"> 状态：**{score['status']}**；{score['n_labeled']}/{score['n_items']} 已标注。",
        "",
    ]
    if score.get("reviewer_constant_labels"):
        lines.extend(
            [
                "> **注意**：本批所有已标注 claim 使用同一标签；κ 公式值仅作记录，当前 prevalence 下不可解释。请以 exact agreement 和 PABAK 为主。",
                "",
            ]
        )
    lines.extend(
        [
            "## 与冻结标签的一致率",
            "",
            f"- vs A_v6：{fmt(score['agreement_a_v6'])}",
            f"- vs A_v2：{fmt(score['agreement_a_v2'])}",
            "",
            "## 证据句与 claim 重合（描述性）",
            "",
            "| 子集 | 已标注 | vs A_v6 | vs A_v2 |",
            "| --- | ---: | --- | --- |",
        ]
    )
    for name, key in (("证据句=claim（当前口径可直接 supported）", "evidence_equals_claim"), ("证据句独立", "independent")):
        metric = score["by_evidence_overlap"][key]
        lines.append(
            f"| {name} | {metric['n_labeled']} | {fmt(metric['agreement_a_v6'])} | {fmt(metric['agreement_a_v2'])} |"
        )
    lines.extend([
        "",
        "## 分系统",
        "",
        "| 系统 | 已标注 | vs A_v6 exact | vs A_v2 exact |",
        "| --- | ---: | ---: | ---: |",
    ])
    for system, entry in score["by_system"].items():
        lines.append(
            f"| {system} | {entry['n_labeled']} | {entry['exact_v6']}/{entry['n_labeled']} | {entry['exact_v2']}/{entry['n_labeled']} |"
        )
    lines.extend(["", "## 人工标签分布", ""])
    for label in (*LABELS, "unlabeled"):
        lines.append(f"- {LABEL_ZH[label]}（`{label}`）：{score['human_counts'].get(label, 0)}")
    lines.extend(["", "## 与 A_v6 不一致的条目", ""])
    if not score["disagreements"]:
        lines.append("- 无")
    else:
        for item in score["disagreements"]:
            note = f"；备注：{item['note']}" if item["note"] else ""
            echo = "；证据句=claim" if item.get("evidence_equals_claim") else ""
            lines.append(
                f"- `{item['anon_id']}` / `{item['item_id']}`（{item['system']}，{item['task_id']}）："
                f"人工 **{LABEL_ZH.get(item['human'], item['human'])}** vs A_v6 **{LABEL_ZH.get(item['a_v6'], item['a_v6'])}**"
                f"；A_v2 {LABEL_ZH.get(item['a_v2'], item['a_v2'])}{echo}{note}"
            )
    lines.extend(
        [
            "",
            "## 边界",
            "",
            "- 这是**单个审阅者**与冻结模型标签的比较，不是两人独立人工盲标，也不是第三裁决；不能据此把 `report_citation_support` 从 `NOT_MEASURED` 升级。",
            "- 样本按系统/任务分层并纳入未审验过的边界项；一致率只描述本样本，不外推 175 条总体。",
            f"- 30 条中有 {score['by_evidence_overlap']['evidence_equals_claim']['n_items']} 条证据句与 claim 字面完全相同；按用户口径，claim 可由 context + evidence 构成，字面相同不是缺陷，可直接按 supported 计。该分组只作描述，不作扣分项。",
            "- 本页不显示系统名和模型标签；评分时才用 `private_key.json` 还原。",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--labels", type=Path, help="exported p1_human_labels_*.json")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="output prefix (.json/.md)")
    args = parser.parse_args()
    labels_path = args.labels
    if labels_path is None:
        candidates = sorted(REVIEW_DIR.glob("p1_human_labels_*.json"))
        if not candidates:
            raise SystemExit(
                "No exported labels found. Put p1_human_labels_<batch>.json in "
                f"{REVIEW_DIR} or pass --labels."
            )
        labels_path = candidates[-1]
    key = _read_json(KEY_PATH)
    human, reviewer = _load_labels(labels_path, key)
    score = _score(key, human, reviewer=reviewer)
    out_json = args.out.with_suffix(".json")
    out_md = args.out.with_suffix(".md")
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(score, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    out_md.write_text(_markdown(score, labels_path), encoding="utf-8")
    print(
        json.dumps(
            {
                "status": score["status"],
                "n_labeled": score["n_labeled"],
                "exact_a_v6": score["agreement_a_v6"]["observed_agreement"],
                "kappa_a_v6": score["agreement_a_v6"]["kappa"],
                "out_json": str(out_json),
                "out_md": str(out_md),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()

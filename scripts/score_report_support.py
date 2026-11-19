"""Aggregate report-level citation-support judge labels.

Consumes `judge_A_labels.json` / `judge_B_labels.json` from
`docs/evaluation/report-support-full` and emits a transparent score.  It does
not treat high raw agreement as calibration when the label distribution is
degenerate; `kappa` and `pabak` are reported side by side.
"""

from __future__ import annotations

import argparse
import json
import math
from collections import Counter
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PACKET_DIR = REPO_ROOT / "docs" / "evaluation" / "report-support-full"
LABELS = ("supported", "partial", "unsupported", "unclear")


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _labels_from(path: Path) -> dict[str, str]:
    payload = _read_json(path)
    if isinstance(payload.get("labels"), dict):
        return {str(k): str(v) for k, v in payload["labels"].items()}
    items = payload.get("items")
    if isinstance(items, list):
        return {str(item["claim_id"]): str(item["label"]) for item in items}
    raise ValueError(f"{path}: no labels mapping or items list")


def cohen_kappa(pairs: list[tuple[str, str]]) -> float:
    """Cohen's kappa over four labels; same formula as the P1 judge."""
    if not pairs:
        return 0.0
    n = len(pairs)
    observed = sum(1 for a, b in pairs if a == b) / n
    left = Counter(a for a, _ in pairs)
    right = Counter(b for _, b in pairs)
    chance = sum(left[label] * right[label] for label in LABELS) / (n * n)
    if chance >= 1.0:
        return 1.0 if observed >= 1.0 else 0.0
    return (observed - chance) / (1 - chance)


def pabak(pairs: list[tuple[str, str]]) -> float:
    """Prevalence-adjusted bias-adjusted kappa (PABAK), 2*po - 1."""
    if not pairs:
        return 0.0
    return 2.0 * sum(1 for a, b in pairs if a == b) / len(pairs) - 1.0


def wilson_ci(p: float, n: int, z: float = 1.96) -> dict[str, float]:
    if n == 0:
        return {"low": 0.0, "high": 0.0}
    denom = 1.0 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return {"low": max(0.0, center - half), "high": min(1.0, center + half)}


def _calls_tokens(path: Path) -> dict[str, int]:
    payload = _read_json(path)
    calls = payload.get("calls", [])
    return {
        "calls": len(calls),
        "prompt_tokens": sum(int(call.get("prompt_tokens") or 0) for call in calls),
        "completion_tokens": sum(int(call.get("completion_tokens") or 0) for call in calls),
    }


def _counts(labels: dict[str, str]) -> dict[str, int]:
    counter = Counter(labels.values())
    return {label: counter.get(label, 0) for label in LABELS}


def summarize(
    packet_dir: Path,
    *,
    judge_a: dict[str, str],
    judge_b: dict[str, str],
    claims: list[dict[str, object]],
    contrast_a: dict[str, str] | None = None,
    contrast_b: dict[str, str] | None = None,
) -> dict[str, object]:
    ids = [str(claim["claim_id"]) for claim in claims]
    missing_a = sorted(set(ids) - set(judge_a))
    missing_b = sorted(set(ids) - set(judge_b))
    extra_a = sorted(set(judge_a) - set(ids))
    extra_b = sorted(set(judge_b) - set(ids))
    if missing_a or missing_b or extra_a or extra_b:
        raise ValueError(
            f"label/id mismatch: missing_A={missing_a[:5]} missing_B={missing_b[:5]} "
            f"extra_A={extra_a[:5]} extra_B={extra_b[:5]}"
        )
    pairs = [(judge_a[cid], judge_b[cid]) for cid in ids]
    n = len(ids)
    observed = sum(1 for a, b in pairs if a == b) / n if n else 0.0
    kappa = cohen_kappa(pairs)
    pabak_value = pabak(pairs)
    strict_a = sum(1 for cid in ids if judge_a[cid] == "supported") / n if n else 0.0
    strict_b = sum(1 for cid in ids if judge_b[cid] == "supported") / n if n else 0.0
    lenient_a = sum(1 for cid in ids if judge_a[cid] in ("supported", "partial")) / n if n else 0.0
    lenient_b = sum(1 for cid in ids if judge_b[cid] in ("supported", "partial")) / n if n else 0.0
    disagreements = [cid for cid in ids if judge_a[cid] != judge_b[cid]]

    contrast_a_ok = None
    contrast_b_ok = None
    if contrast_a is not None:
        contrast_a_ok = sum(1 for value in contrast_a.values() if value == "unsupported")
        contrast_a_n = len(contrast_a)
    else:
        contrast_a_n = 0
    if contrast_b is not None:
        contrast_b_ok = sum(1 for value in contrast_b.values() if value == "unsupported")
        contrast_b_n = len(contrast_b)
    else:
        contrast_b_n = 0

    status = "MEASURED" if kappa >= 0.60 else "SCREENING_ONLY"
    note_parts = [
        "Report-level citation-support rate on synthesized report sentences; "
        "each claim is judged against only the evidence citation printed in the report.",
        f"Raw A/B agreement is {observed:.4f} (n={n}); Cohen kappa is {kappa:.4f}.",
    ]
    if n < 200:
        note_parts.append(
            "Small sample (n<200): prevalence is low; kappa is unstable and must "
            "not be read as a precise population estimate."
        )
    if kappa < 0.60:
        note_parts.append(
            "Kappa <0.60: the report-level support metric is SCREENING_ONLY, not a "
            "calibrated main metric."
        )
    if any(value == "supported" for value in judge_a.values()) and not any(
        value in ("partial", "unsupported", "unclear") for value in judge_a.values()
    ):
        note_parts.append(
            "Judge A used only 'supported', so kappa is prevalence-degenerate; "
            "PABAK and the contrast rejection rate are reported as diagnostics."
        )

    return {
        "schema": "report-citation-support-score-v1",
        "judge_model": "deepseek-flash",
        "n": n,
        "label_distribution": {
            "A": _counts(judge_a),
            "B": _counts(judge_b),
        },
        "strict": {"A": strict_a, "B": strict_b},
        "lenient": {"A": lenient_a, "B": lenient_b},
        "support_status": status,
        "agreement": observed,
        "kappa": kappa,
        "pabak": pabak_value,
        "wilson_ci": {
            "A": wilson_ci(strict_a, n),
            "B": wilson_ci(strict_b, n),
        },
        "disagreement_ids": disagreements,
        "contrast": {
            "A_unsupported": contrast_a_ok,
            "A_n": contrast_a_n,
            "B_unsupported": contrast_b_ok,
            "B_n": contrast_b_n,
        },
        "per_task": {
            task_id: {
                "n": sum(1 for claim in claims if claim["task_id"] == task_id),
                "A_supported": sum(
                    1
                    for claim in claims
                    if claim["task_id"] == task_id and judge_a[str(claim["claim_id"])] == "supported"
                ),
                "B_supported": sum(
                    1
                    for claim in claims
                    if claim["task_id"] == task_id and judge_b[str(claim["claim_id"])] == "supported"
                ),
            }
            for task_id in sorted({str(claim["task_id"]) for claim in claims})
        },
        "note": " ".join(note_parts),
    }


def render_markdown(score: dict[str, object], tokens: dict[str, object]) -> str:
    prompt_total = sum(
        int(item.get("prompt_tokens") or 0)
        for item in tokens.values()
        if isinstance(item, dict)
    )
    completion_total = sum(
        int(item.get("completion_tokens") or 0)
        for item in tokens.values()
        if isinstance(item, dict)
    )
    total_calls = sum(
        int(item.get("calls") or 0) for item in tokens.values() if isinstance(item, dict)
    )
    lines = [
        "# Report-level citation support（真实 `deepseek-flash`）",
        "",
        f"- **样本**：{score['n']} 条合成报告 claim（5 个任务）",
        f"- **状态**：**{score['support_status']}**",
        f"- **A/B 原始一致率**：{score['agreement']:.4f}",
        f"- **Cohen κ**：{score['kappa']:.4f}",
        f"- **PABAK**：{score['pabak']:.4f}",
        f"- **A/B 严重错误证据对照**：A {score['contrast']['A_unsupported']}/{score['contrast']['A_n']} unsupported，B {score['contrast']['B_unsupported']}/{score['contrast']['B_n']} unsupported",
        "",
        "## 标签分布",
        "",
        "| judge | supported | partial | unsupported | unclear |",
        "|---|---:|---:|---:|---:|",
    ]
    for judge in ("A", "B"):
        dist = score["label_distribution"][judge]
        lines.append(
            f"| {judge} | {dist['supported']} | {dist['partial']} | "
            f"{dist['unsupported']} | {dist['unclear']} |"
        )
    lines += [
        "",
        "## 每任务",
        "",
        "| task | n | A supported | B supported |",
        "|---|---:|---:|---:|",
    ]
    for task_id, item in score["per_task"].items():
        lines.append(
            f"| {task_id} | {item['n']} | {item['A_supported']} | {item['B_supported']} |"
        )
    lines += [
        "",
        "## 口径",
        "",
        f"- A strict = {score['strict']['A']:.4f}；B strict = {score['strict']['B']:.4f}",
        f"- A lenient = {score['lenient']['A']:.4f}；B lenient = {score['lenient']['B']:.4f}",
        f"- 不一致 id：{', '.join(score['disagreement_ids']) or '无'}",
        f"- token：{total_calls} 次调用，prompt {prompt_total} / completion {completion_total} / total {prompt_total + completion_total}",
        "",
        "## 边界",
        "",
        score["note"],
        "",
        "这不是把 `report_citation_support` 直接改成 100%；κ<0.60 时只能作为筛查值。",
    ]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packet-dir", type=Path, default=DEFAULT_PACKET_DIR)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)
    out = args.out or args.packet_dir
    claims = _read_json(args.packet_dir / "judge_A.json")["claims"]
    judge_a = _labels_from(args.packet_dir / "judge_A_labels.json")
    judge_b = _labels_from(args.packet_dir / "judge_B_labels.json")
    contrast_a = _labels_from(args.packet_dir / "contrast_A_labels.json")
    contrast_b = _labels_from(args.packet_dir / "contrast_B_labels.json")
    tokens = {
        "A": _calls_tokens(args.packet_dir / "judge_A_labels.json"),
        "B": _calls_tokens(args.packet_dir / "judge_B_labels.json"),
        "contrast_A": _calls_tokens(args.packet_dir / "contrast_A_labels.json"),
        "contrast_B": _calls_tokens(args.packet_dir / "contrast_B_labels.json"),
    }
    score = summarize(
        args.packet_dir,
        judge_a=judge_a,
        judge_b=judge_b,
        claims=claims,
        contrast_a=contrast_a,
        contrast_b=contrast_b,
    )
    score["tokens"] = tokens
    out.mkdir(parents=True, exist_ok=True)
    (out / "score.json").write_text(
        json.dumps(score, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (out / "score.md").write_text(render_markdown(score, tokens), encoding="utf-8")
    print(json.dumps(score, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Score the five-task report-level citation-support screening run.

This is a screening score, not a human calibration: the two judges are the same
model under two frozen prompts, and neither judge saw the system identity.
"""

from __future__ import annotations

import argparse
import json
import math
from collections import Counter
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ROOT = REPO_ROOT / "reports" / "full-paper-test-llm" / "p1-support"
LABELS = ("supported", "partial", "unsupported", "unclear")
SYSTEMS = {
    "researchos": ("ros-packet", "ResearchOS"),
    "baseline_a": ("baseline_a", "Baseline A"),
    "baseline_b": ("baseline_b", "Baseline B"),
}


def _read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _labels(path: Path) -> dict[str, str]:
    payload = _read(path)
    if isinstance(payload.get("labels"), dict):
        return {str(k): str(v) for k, v in payload["labels"].items()}
    return {str(item["claim_id"]): str(item["label"]) for item in payload["items"]}


def cohen_kappa(pairs: list[tuple[str, str]]) -> float:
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


def _counts(labels: dict[str, str]) -> dict[str, int]:
    counter = Counter(labels.values())
    return {label: counter.get(label, 0) for label in LABELS}


def _calls(path: Path) -> dict[str, int]:
    payload = _read(path)
    calls = payload.get("calls", [])
    return {
        "calls": len(calls),
        "prompt_tokens": sum(int(c.get("prompt_tokens") or 0) for c in calls),
        "completion_tokens": sum(int(c.get("completion_tokens") or 0) for c in calls),
    }


def score_system(packet_dir: Path, name: str) -> dict[str, Any]:
    claims = _read(packet_dir / "judge_A.json")["claims"]
    ids = [str(claim["claim_id"]) for claim in claims]
    a = _labels(packet_dir / "judge_A_v6_labels.json")
    b = _labels(packet_dir / "judge_B_v2_labels.json")
    ca = _labels(packet_dir / "contrast_A_v6_labels.json")
    cb = _labels(packet_dir / "contrast_B_v2_labels.json")
    missing = sorted(set(ids) - set(a) | set(ids) - set(b))
    if missing:
        raise ValueError(f"{name}: missing labels {missing[:5]}")

    pairs = [(a[cid], b[cid]) for cid in ids]
    n = len(ids)
    agree = sum(1 for x, y in pairs if x == y)
    strict_a = sum(1 for cid in ids if a[cid] == "supported") / n
    strict_b = sum(1 for cid in ids if b[cid] == "supported") / n
    lenient_a = sum(1 for cid in ids if a[cid] in ("supported", "partial")) / n
    lenient_b = sum(1 for cid in ids if b[cid] in ("supported", "partial")) / n

    per_task = {}
    for task_id in sorted({str(claim["task_id"]) for claim in claims}):
        task_ids = [str(c["claim_id"]) for c in claims if c["task_id"] == task_id]
        per_task[task_id] = {
            "n": len(task_ids),
            "A_supported": sum(1 for cid in task_ids if a[cid] == "supported"),
            "B_supported": sum(1 for cid in task_ids if b[cid] == "supported"),
            "A_partial": sum(1 for cid in task_ids if a[cid] == "partial"),
            "B_partial": sum(1 for cid in task_ids if b[cid] == "partial"),
            "A_unsupported": sum(1 for cid in task_ids if a[cid] == "unsupported"),
            "B_unsupported": sum(1 for cid in task_ids if b[cid] == "unsupported"),
        }

    return {
        "name": name,
        "n": n,
        "label_distribution": {"A_v6": _counts(a), "A_v2": _counts(b)},
        "strict": {"A_v6": strict_a, "A_v2": strict_b},
        "lenient": {"A_v6": lenient_a, "A_v2": lenient_b},
        "wilson_ci": {"A_v6": wilson_ci(strict_a, n), "A_v2": wilson_ci(strict_b, n)},
        "agreement": {
            "agree": agree,
            "n": n,
            "rate": agree / n,
            "kappa": cohen_kappa(pairs),
            "pabak": pabak(pairs),
        },
        "contrast": {
            "A_v6_unsupported": sum(1 for v in ca.values() if v == "unsupported"),
            "A_v6_n": len(ca),
            "A_v2_unsupported": sum(1 for v in cb.values() if v == "unsupported"),
            "A_v2_n": len(cb),
        },
        "per_task": per_task,
        "usage": {
            "A_v6": _calls(packet_dir / "judge_A_v6_labels.json"),
            "A_v2": _calls(packet_dir / "judge_B_v2_labels.json"),
        },
    }


def build(root: Path) -> dict[str, Any]:
    systems = {}
    for key, (dirname, name) in SYSTEMS.items():
        systems[key] = score_system(root / dirname, name)
    return {
        "schema": "p1-report-citation-support-screening-v1",
        "judge_model": "deepseek-flash",
        "prompt_profiles": {"A_v6": "strict-a-v6", "A_v2": "strict-a-v2"},
        "status": "SCREENING_ONLY",
        "human_calibration": False,
        "blind_to_system": True,
        "systems": systems,
        "note": (
            "Two frozen prompts of the same model, no human blind labels. "
            "The primary screening value is A_v6; A_v2 is a sensitivity check. "
            "This is not a semantic correctness rate and cannot upgrade "
            "report_citation_support to MEASURED."
        ),
    }


def render_markdown(score: dict[str, Any]) -> str:
    s = score["systems"]
    ros, a, b = s["researchos"], s["baseline_a"], s["baseline_b"]

    def ci(x: dict[str, float]) -> str:
        return f"[{x['low']:.1%}, {x['high']:.1%}]"

    def ci(x: dict[str, float]) -> str:
        return f"[{x['low']:.1%}, {x['high']:.1%}]"

    lines = [
        "# P1 · 5 任务 report-level citation support（筛查）",
        "",
        "## 先给结论",
        "",
        f"- 主判 A_v6: ResearchOS **{ros['strict']['A_v6']:.1%}**（{ros['label_distribution']['A_v6']['supported']}/{ros['n']}），"
        f"Baseline A **{a['strict']['A_v6']:.1%}**（{a['label_distribution']['A_v6']['supported']}/{a['n']}），"
        f"Baseline B **{b['strict']['A_v6']:.1%}**（{b['label_distribution']['A_v6']['supported']}/{b['n']}）。",
        f"- 敏感性 A_v2: ResearchOS **{ros['strict']['A_v2']:.1%}**，Baseline A **{a['strict']['A_v2']:.1%}**，Baseline B **{b['strict']['A_v2']:.1%}**。",
        f"- 两路同模型不同 prompt 的一致率：ResearchOS {ros['agreement']['agree']}/{ros['n']}，"
        f"Baseline A {a['agreement']['agree']}/{a['n']}，Baseline B {b['agreement']['agree']}/{b['n']}。",
        f"- A_v6 Wilson 95% CI：ResearchOS {ci(ros['wilson_ci']['A_v6'])}，"
        f"Baseline A {ci(a['wilson_ci']['A_v6'])}，Baseline B {ci(b['wilson_ci']['A_v6'])}；三个区间大量重叠。",
        f"- **状态仍为 `SCREENING_ONLY`**：没有真人盲标；两路只是模型判官，不能把筛查值写成语义正确率。",
        "",
        "## 汇总",
        "",
        "| 系统 | n | A_v6 supported | A_v2 supported | A_v6 lenient | A_v2 lenient | A/B 一致 | κ | PABAK | A_v6 对照拒绝 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for key, name in (("researchos", "ResearchOS"), ("baseline_a", "Baseline A"), ("baseline_b", "Baseline B")):
        item = s[key]
        lines.append(
            f"| {name} | {item['n']} | {item['strict']['A_v6']:.1%} | {item['strict']['A_v2']:.1%} | "
            f"{item['lenient']['A_v6']:.1%} | {item['lenient']['A_v2']:.1%} | "
            f"{item['agreement']['agree']}/{item['n']} | {item['agreement']['kappa']:.4f} | "
            f"{item['agreement']['pabak']:.4f} | {item['contrast']['A_v6_unsupported']}/{item['contrast']['A_v6_n']} |"
        )
    lines += [
        "",
        "## 覆盖与支持是两轴",
        "",
        "| 系统 | 严格事实覆盖 | A_v6 引用支持 |",
        "|---|---:|---:|",
        "| ResearchOS | 12/15（80.0%） | 56/60（93.3%） |",
        "| Baseline A | 7/30（23.3%） | 54/60（90.0%） |",
        "| Baseline B | 1/30（3.3%） | 49/55（89.1%） |",
        "",
        "Baseline A 的覆盖率只有 23.3%，但引文支持率仍有 90.0%；因此覆盖率不能替代语义判断。",
        "",
        "## 逐任务（A_v6 supported / n）",
        "",
        "| task | ResearchOS | Baseline A | Baseline B |",
        "|---|---:|---:|---:|",
    ]
    for task_id in sorted(ros["per_task"]):
        lines.append(
            f"| {task_id} | {ros['per_task'][task_id]['A_supported']}/{ros['per_task'][task_id]['n']} | "
            f"{a['per_task'][task_id]['A_supported']}/{a['per_task'][task_id]['n']} | "
            f"{b['per_task'][task_id]['A_supported']}/{b['per_task'][task_id]['n']} |"
        )
    lines += [
        "",
        "## 边界",
        "",
        "- 这不是事实覆盖率：报告可以引用正确但只覆盖少量任务事实，也可以覆盖事实但引文只支持一部分。",
        "- A_v6 是 P3c v3.5 180 条 packet 上 gate PASS 的主判；本包没有做真人盲标，故不能升级 `report_citation_support`。",
        "- Baseline A/B 各 2 轮报告，ResearchOS 每任务 1 份；分母按报告实例，不按任务平均。",
        "- A_v2 与 A_v6 同模型不同冻结 prompt，不是独立标注者；一致率不能当人工校准。",
        "",
        f"> {score['note']}",
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    args = parser.parse_args(argv)
    score = build(args.root)
    (args.root / "support_score.json").write_text(
        json.dumps(score, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (args.root / "support_score.md").write_text(render_markdown(score), encoding="utf-8")
    print(json.dumps(score, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

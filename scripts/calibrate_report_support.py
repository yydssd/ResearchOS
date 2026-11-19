"""Calibrate report-level judge labels against an independent sub-agent.

This is deliberately separate from `score_report_support.py`: the A/B score is
the judge's raw output, while this script records the independent annotator,
the two evidence-grounded disputes, and a transparent adjudicated estimate.
It does not pretend the sub-agent is a human calibration study.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DIR = REPO_ROOT / "docs" / "evaluation" / "report-support-full"
LABELS = ("supported", "partial", "unsupported", "unclear")


def _write(path: Path, payload: object) -> None:
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def _load_labels(path: Path) -> dict[str, str]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(payload.get("labels"), dict):
        return {str(k): str(v) for k, v in payload["labels"].items()}
    return {str(item["claim_id"]): str(item["label"]) for item in payload["items"]}


def _counts(labels: dict[str, str]) -> dict[str, int]:
    counter = Counter(labels.values())
    return {label: counter.get(label, 0) for label in LABELS}


def _agreement(a: dict[str, str], b: dict[str, str]) -> dict[str, object]:
    ids = sorted(a)
    if set(ids) != set(b):
        raise ValueError("label id sets differ")
    agree = sum(1 for cid in ids if a[cid] == b[cid])
    return {"n": len(ids), "agree": agree, "rate": agree / len(ids) if ids else 0.0}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir", type=Path, default=DEFAULT_DIR)
    args = parser.parse_args(argv)
    packet = json.loads((args.dir / "judge_A.json").read_text(encoding="utf-8"))
    claims = packet["claims"]
    ids = [str(claim["claim_id"]) for claim in claims]
    a = _load_labels(args.dir / "judge_A_labels.json")
    b = _load_labels(args.dir / "judge_B_labels.json")
    sub = _load_labels(args.dir / "labels_subagent.json")

    # Evidence-grounded adjudication.  Base is the blind sub-agent; the only
    # correction is the B-flagged qualifier drop.  The sub-agent's own flag on
    # aioir_004:03 is retained, not overruled by A/B majority.
    adjudicated = dict(sub)
    adjudicated["report:aioir_005:01"] = "partial"
    disputes = [
        {
            "claim_id": "report:aioir_005:01",
            "judge_A": a["report:aioir_005:01"],
            "judge_B": b["report:aioir_005:01"],
            "subagent": sub["report:aioir_005:01"],
            "adjudicated": adjudicated["report:aioir_005:01"],
            "reason": (
                "The report drops the qualifier 'reducing diffusion steps'; "
                "the 24.75 dB drop is tied to that setting, so partial."
            ),
        },
        {
            "claim_id": "report:aioir_004:03",
            "judge_A": a["report:aioir_004:03"],
            "judge_B": b["report:aioir_004:03"],
            "subagent": sub["report:aioir_004:03"],
            "adjudicated": adjudicated["report:aioir_004:03"],
            "reason": (
                "The same source footnote says the DeepUPE5 quantitative "
                "results in [100] are incorrect; the claimed 0.69 dB gap "
                "cannot be treated as a clean supported comparison."
            ),
        },
    ]
    n = len(ids)
    result = {
        "schema": "report-citation-support-calibration-v1",
        "n": n,
        "subagent": {
            "distribution": _counts(sub),
            "agreement_with_A": _agreement(a, sub),
            "agreement_with_B": _agreement(b, sub),
        },
        "adjudicated": {
            "distribution": _counts(adjudicated),
            "strict": sum(1 for cid in ids if adjudicated[cid] == "supported") / n,
            "lenient": sum(
                1 for cid in ids if adjudicated[cid] in ("supported", "partial")
            )
            / n,
            "basis": "blind sub-agent labels + two evidence-grounded disputes",
        },
        "disputes": disputes,
        "note": (
            "The sub-agent is an independent model annotator, not a human "
            "calibration study. The adjudicated estimate is reported separately "
            "and must not be relabeled as human-verified."
        ),
    }
    _write(args.dir / "calibration.json", result)

    lines = [
        "# Report-level calibration（独立子 agent + 证据裁决）",
        "",
        f"- 独立标注：**{result['subagent']['distribution']['supported']} supported / "
        f"{result['subagent']['distribution']['partial']} partial / "
        f"{result['subagent']['distribution']['unsupported']} unsupported / "
        f"{result['subagent']['distribution']['unclear']} unclear**",
        f"- A vs sub-agent：{result['subagent']['agreement_with_A']['agree']}/{n}",
        f"- B vs sub-agent：{result['subagent']['agreement_with_B']['agree']}/{n}",
        f"- 证据裁决后：**{result['adjudicated']['distribution']['supported']} supported / "
        f"{result['adjudicated']['distribution']['partial']} partial**；strict "
        f"{result['adjudicated']['strict']:.4f}，lenient {result['adjudicated']['lenient']:.4f}",
        "",
        "## 两条争议",
        "",
        "| claim | A | B | subagent | adjudicated | 理由 |",
        "|---|---|---|---|---|---|",
    ]
    for dispute in disputes:
        lines.append(
            f"| {dispute['claim_id']} | {dispute['judge_A']} | {dispute['judge_B']} | "
            f"{dispute['subagent']} | {dispute['adjudicated']} | {dispute['reason']} |"
        )
    lines += [
        "",
        "## 边界",
        "",
        result["note"],
        "",
        "这不是人类校准；`SCREENING_ONLY` 的 κ 门禁仍未满足。",
    ]
    (args.dir / "calibration.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Aggregate real citation-support judge labels into the P1 report.

Inputs (all produced by ``run_citation_judge_api.py``):
- judge_split.json: 200 double / 721 single claim ids
- judge_A_labels.json: 921 A labels
- judge_B_labels.json: 200 B labels (double subset only)
- contrast_A_labels.json / contrast_B_labels.json: 50 wrong-evidence pairs

Outputs:
- citation_support_full.json: the computable report
- citation_support_full.md: the human-readable report

The primary rate uses judge A's labels for all 921 supported claims. Judge B is
used only on the 200 double-judged rows for agreement/kappa and a subset rate;
it never widens the denominator.  The 50 contrast pairs are a judge-sensitivity
probe, not part of the 921-claim support rate.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import judge_citation_support as jcs  # noqa: E402


def _read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _rate(labels: dict[str, str]) -> dict[str, Any]:
    n = len(labels)
    supported = sum(1 for value in labels.values() if value == "supported")
    partial = sum(1 for value in labels.values() if value == "partial")
    return {
        "n": n,
        "supported": supported,
        "partial": partial,
        "strict": supported / n if n else 0.0,
        "lenient": (supported + partial) / n if n else 0.0,
        "wilson_ci": jcs._wilson_ci(supported / n if n else 0.0, n),
        "distribution": dict(sorted(Counter(labels.values()).items())),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Aggregate citation judge labels.")
    parser.add_argument("--packet-dir", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)

    packet_dir = args.packet_dir
    out_json = args.out or (packet_dir / "citation_support_full.json")
    out_md = out_json.with_suffix(".md")

    split = _read(packet_dir / "judge_split.json")
    full = _read(packet_dir / "judge_A.json")
    claims = full["claims"]
    a = _read(packet_dir / "judge_A_labels.json")
    b = _read(packet_dir / "judge_B_labels.json")
    ca = _read(packet_dir / "contrast_A_labels.json")
    cb = _read(packet_dir / "contrast_B_labels.json")

    judge_a = {str(k): str(v) for k, v in a["labels"].items()}
    judge_b = {str(k): str(v) for k, v in b["labels"].items()}
    contrast_a = {str(k): str(v) for k, v in ca["labels"].items()}
    contrast_b = {str(k): str(v) for k, v in cb["labels"].items()}

    expected_a = {str(claim["claim_id"]) for claim in claims}
    expected_b = {str(claim_id) for claim_id in split["double"]}
    expected_contrast = {str(pair["claim_id"]) for pair in _read(packet_dir / "contrast_pairs.json")["pairs"]}
    if set(judge_a) != expected_a:
        raise SystemExit(f"A label coverage mismatch: missing={len(expected_a - set(judge_a))}, extra={len(set(judge_a) - expected_a)}")
    if set(judge_b) != expected_b:
        raise SystemExit(f"B label coverage mismatch: missing={len(expected_b - set(judge_b))}, extra={len(set(judge_b) - expected_b)}")
    if set(contrast_a) != expected_contrast or set(contrast_b) != expected_contrast:
        raise SystemExit("contrast label coverage mismatch")

    def _api_usage(label_path: Path) -> dict[str, Any]:
        raw = _read(label_path)
        calls = raw.get("calls", [])
        return {
            "calls": len(calls),
            "prompt_tokens": sum(int(call.get("prompt_tokens") or 0) for call in calls),
            "completion_tokens": sum(int(call.get("completion_tokens") or 0) for call in calls),
            "models": sorted({str(call.get("model_returned")) for call in calls if call.get("model_returned")}),
        }

    api_usage = {
        "judge_A": _api_usage(packet_dir / "judge_A_labels.json"),
        "judge_B": _api_usage(packet_dir / "judge_B_labels.json"),
        "contrast_A": _api_usage(packet_dir / "contrast_A_labels.json"),
        "contrast_B": _api_usage(packet_dir / "contrast_B_labels.json"),
    }
    api_usage["total"] = {
        "calls": sum(part["calls"] for part in api_usage.values()),
        "prompt_tokens": sum(part["prompt_tokens"] for part in api_usage.values()),
        "completion_tokens": sum(part["completion_tokens"] for part in api_usage.values()),
    }


    judging = {str(cid): "double" for cid in split["double"]}
    judging.update({str(cid): "single" for cid in split["single"]})
    labels_for_score = [
        {
            "claim_id": str(claim["claim_id"]),
            "task_id": claim["task_id"],
            "run_id": claim["run_id"],
            "judging": judging[str(claim["claim_id"])],
        }
        for claim in claims
    ]
    primary = jcs.score(judge_a, judge_b, labels_for_score)

    # Translate internal BUILD_CLAIM task ids to the benchmark task ids for the
    # human-readable table, without changing the machine-readable per_task keys.
    scorecard_path = REPO / "reports" / "bench-p8-round3" / "final2-a" / "scorecard.json"
    run_to_task: dict[str, str] = {}
    if scorecard_path.exists():
        for row in _read(scorecard_path).get("results", []):
            if row.get("run_id") and row.get("task_id"):
                run_to_task[str(row["run_id"])] = str(row["task_id"])
    # `score()` keys strata by the supplied key; rebuild the reporting table
    # from rows so internal BUILD_CLAIM ids map to benchmark task ids.
    report_per_task: dict[str, dict[str, Any]] = {}
    for row in primary["rows"]:
        task_key = run_to_task.get(str(row.get("run_id")), str(row.get("task_id")))
        slot = report_per_task.setdefault(task_key, {"n": 0, "supported": 0, "partial": 0})
        slot["n"] += 1
        if row["label"] == "supported":
            slot["supported"] += 1
        elif row["label"] == "partial":
            slot["partial"] += 1
    for slot in report_per_task.values():
        slot["strict"] = slot["supported"] / slot["n"] if slot["n"] else 0.0
        slot["lenient"] = (slot["supported"] + slot["partial"]) / slot["n"] if slot["n"] else 0.0


    double_pairs = [(judge_a[cid], judge_b[cid]) for cid in sorted(expected_b)]
    agreement = sum(1 for left, right in double_pairs if left == right) / len(double_pairs)
    kappa = jcs._cohens_kappa(double_pairs)

    b_rate = _rate(judge_b)
    contrast_detection_a = (
        sum(1 for value in contrast_a.values() if value == "unsupported") / len(contrast_a)
    )
    contrast_detection_b = (
        sum(1 for value in contrast_b.values() if value == "unsupported") / len(contrast_b)
    )

    identical = sum(
        1
        for claim in claims
        if str(claim.get("claim_text", "")).strip() == str(claim.get("evidence_text", "")).strip()
    )
    all_claims_boundary = {
        "total_claims": 1004,
        "supported_claims": 921,
        "unsupported_claims": 83,
        "all_claim_unsupported_rate": round(83 / 1004, 6),
        "note": "83/1,004 is all-claim boundary; unsupported_claim_rate uses major claims (0/110), not this denominator",
    }

    report = {
        "model": "deepseek-flash",
        "annotator": jcs.ANNOTATOR_IDENTITY,
        "n": primary["n"],
        "strict": primary["strict"],
        "lenient": primary["lenient"],
        "distribution": {label: sum(1 for row in primary["rows"] if row["label"] == label) for label in sorted({row["label"] for row in primary["rows"]})},
        "wilson_ci": primary["wilson_ci"],
        "kappa_double_200": kappa,
        "agreement_double_200": agreement,
        "judge_b_double_200": b_rate,
        "contrast": {
            "n": len(contrast_a),
            "expected": "unsupported",
            "judge_a_unsupported": sum(1 for value in contrast_a.values() if value == "unsupported"),
            "judge_b_unsupported": sum(1 for value in contrast_b.values() if value == "unsupported"),
            "judge_a_detection": contrast_detection_a,
            "judge_b_detection": contrast_detection_b,
            "note": "wrong-evidence sensitivity probe; not part of the 921-claim support rate",
        },
        "claim_evidence_identical": {
            "count": identical,
            "n": len(claims),
            "rate": identical / len(claims) if claims else 0.0,
            "note": "claim_text and main evidence_text are verbatim; high support is a constructional ceiling",
        },
        "all_claim_boundary": all_claims_boundary,
        "judge_api_usage": api_usage,
        "per_task": primary["per_task"],
        "per_task_labeled": dict(sorted(report_per_task.items())),
        "per_run": primary["per_run"],
        "rows": primary["rows"],
        "note": primary["note"],
    }
    out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")

    lines = [
        "# Citation-support full report (deepseek-flash)",
        "",
        f"- Model: `deepseek-flash`",
        f"- Annotator identity: `{jcs.ANNOTATOR_IDENTITY}`",
        f"- Claim-level denominator: **{primary['n']} supported claims** (1,004 total claims = 921 SUPPORTED + 83 UNSUPPORTED; 1,007 SUPPORTS relations only for locatability)",
        f"- Strict supported: **{primary['strict']:.3%}** ({sum(1 for row in primary['rows'] if row['label'] == 'supported')}/{primary['n']})",
        f"- Lenient supported+partial: **{primary['lenient']:.3%}**",
        f"- Label distribution (A, 921): **{', '.join(f'{key} {value}' for key, value in sorted(report['distribution'].items()))}**",
        f"- Label distribution (B, 200): **{', '.join(f'{key} {value}' for key, value in sorted(b_rate['distribution'].items()))}**",
        f"- Wilson 95% CI (strict): **[{primary['wilson_ci']['low']:.3%}, {primary['wilson_ci']['high']:.3%}]**",
        f"- A/B agreement (200 double): **{agreement:.3%}**; Cohen's κ **{kappa:.4f}**",
        f"- Judge B on its 200 double rows: strict **{b_rate['strict']:.3%}**, lenient **{b_rate['lenient']:.3%}**",
        "",
        "## Judge-sensitivity contrast",
        "",
        f"- Wrong-evidence pairs: **{len(contrast_a)}**; expected `unsupported`.",
        f"- Judge A detected **{sum(1 for value in contrast_a.values() if value == 'unsupported')}/{len(contrast_a)}** ({contrast_detection_a:.1%}); Judge B **{sum(1 for value in contrast_b.values() if value == 'unsupported')}/{len(contrast_b)}** ({contrast_detection_b:.1%}).",
        "- This is a sensitivity probe, not part of the 921-claim support rate.",
        "",
        "## Judge API usage",
        "",
        f"- A: **{api_usage['judge_A']['calls']}** calls, {api_usage['judge_A']['prompt_tokens']:,} prompt + {api_usage['judge_A']['completion_tokens']:,} completion tokens.",
        f"- B: **{api_usage['judge_B']['calls']}** calls, {api_usage['judge_B']['prompt_tokens']:,} + {api_usage['judge_B']['completion_tokens']:,} tokens.",
        f"- Contrast A/B: **{api_usage['contrast_A']['calls']} / {api_usage['contrast_B']['calls']}** calls, {api_usage['contrast_A']['prompt_tokens']:,} + {api_usage['contrast_B']['prompt_tokens']:,} prompt tokens, {api_usage['contrast_A']['completion_tokens']:,} + {api_usage['contrast_B']['completion_tokens']:,} completion tokens.",
        f"- Total: **{api_usage['total']['calls']}** calls, **{api_usage['total']['prompt_tokens']:,}** prompt / **{api_usage['total']['completion_tokens']:,}** completion tokens; returned model ids: {', '.join(sorted(set(sum((part['models'] for part in api_usage.values() if 'models' in part), []))))}.",
        "- This is judge-call usage, not the P8 token-accounting metric; no USD estimate is made.",
        "",
        "## Constructional ceiling",
        "",
        f"- `claim_text == evidence_text` (stripped): **{identical}/{len(claims)} = {identical / len(claims):.2%}**.",
        "- A high strict rate therefore cannot be read as proof that the evidence supports a broader scientific claim; it primarily says the quoted sentence is the cited sentence.",
        "",
        "## All-claim boundary",
        "",
        "- 83/1,004 = 8.26% is an all-claim unsupported rate; the primary `unsupported_claim_rate` remains **0/110 major claims** and must not be replaced by 83/1,004.",
        "",
        "## Per-task",
        "",
        "| task | n | strict | lenient |",
        "|---|---:|---:|---:|",
    ]
    for task_id, slot in sorted(report_per_task.items()):
        lines.append(f"| `{task_id}` | {slot['n']} | {slot['strict']:.2%} | {slot['lenient']:.2%} |")
    lines += [
        "",
        "## Per-run",
        "",
        "| run | n | strict | lenient |",
        "|---|---:|---:|---:|",
    ]
    for run_id, slot in primary["per_run"].items():
        lines.append(f"| `{run_id}` | {slot['n']} | {slot['strict']:.2%} | {slot['lenient']:.2%} |")
    lines += [
        "",
        "## Boundaries",
        "",
        "- Labels are model-annotated; no human review was performed. They are not frozen ground truth.",
        "- The `claim==evidence` construction means support is partly guaranteed by construction; the contrast probe is the only check that the judge can reject wrong evidence.",
        "- The 83 UNSUPPORTED claims are excluded from the claim-level support denominator; they remain an all-claim boundary.",
        "- This report does not claim `citation_support` proves scientific truth; it measures whether the cited evidence supports the claim as written.",
        "",
    ]
    out_md.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {out_json}")
    print(f"wrote {out_md}")
    print(f"n={primary['n']} strict={primary['strict']:.6f} lenient={primary['lenient']:.6f} "
          f"agreement={agreement:.6f} kappa={kappa:.6f} "
          f"contrast_A={contrast_detection_a:.6f} contrast_B={contrast_detection_b:.6f} "
          f"identical={identical}/{len(claims)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Score a judge labels file before/after the deterministic verbatim pre-pass.

0 API.  Primary rows are packet originals (``duplicate_of`` rows excluded);
duplicate rows still participate in the pre-pass but not in the 101/83 score.

Example:
    python scripts/score_verbatim_bypass.py \
      --packet-dir docs/evaluation/p3c_heldout_v2 \
      --human-labels docs/evaluation/p3c_heldout_v2/labels_user.v2_hardcase.json \
      --judge A_v2=docs/evaluation/p3c_heldout_v2/probe/judge_A_v2_heldout.json \
      --judge A_v3=docs/evaluation/p3c_heldout_v2/probe/judge_A_v3_heldout.json \
      --out-json docs/evaluation/p3c_verbatim_bypass/heldout_score.json \
      --out-md docs/evaluation/p3c_verbatim_bypass/heldout_score.md
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from research_os.reporting.verbatim_identity import apply_verbatim_support  # noqa: E402

LABELS = ("supported", "partial", "unsupported", "unclear")


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _wilson(p: float, n: int, z: float = 1.96) -> list[float]:
    den = 1 + z * z / n
    center = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [max(0.0, center - half), min(1.0, center + half)]


def score(human: dict[str, str], judge: dict[str, str], ids: list[str]) -> dict[str, Any]:
    n = len(ids)
    matrix = {a: {b: 0 for b in LABELS} for a in LABELS}
    for cid in ids:
        matrix[human[cid]][judge[cid]] += 1
    agreement = sum(matrix[a][a] for a in LABELS) / n
    human_dist = {a: sum(matrix[a].values()) for a in LABELS}
    judge_dist = {b: sum(matrix[a][b] for a in LABELS) for b in LABELS}
    p_e = sum(human_dist[a] * judge_dist[a] for a in LABELS) / (n * n)
    kappa = (agreement - p_e) / (1 - p_e) if p_e < 1 else 0.0
    errors = [
        {"claim_id": cid, "human": human[cid], "judge": judge[cid]}
        for cid in ids
        if human[cid] != judge[cid]
    ]
    return {
        "n": n,
        "agreement": agreement,
        "p_e": p_e,
        "kappa": kappa,
        "pabak": 2 * agreement - 1,
        "wilson95": _wilson(agreement, n),
        "confusion": matrix,
        "human_distribution": human_dist,
        "judge_distribution": judge_dist,
        "error_count": len(errors),
        "errors": errors,
        "supported_recall": {
            "correct": sum(1 for cid in ids if human[cid] == "supported" and judge[cid] == "supported"),
            "total": sum(1 for cid in ids if human[cid] == "supported"),
        },
        "partial_recall": {
            "correct": sum(1 for cid in ids if human[cid] == "partial" and judge[cid] == "partial"),
            "total": sum(1 for cid in ids if human[cid] == "partial"),
        },
        "unsupported_recall": {
            "correct": sum(1 for cid in ids if human[cid] == "unsupported" and judge[cid] == "unsupported"),
            "total": sum(1 for cid in ids if human[cid] == "unsupported"),
        },
        "fp": sum(1 for cid in ids if human[cid] == "supported" and judge[cid] != "supported"),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Score judge labels before/after verbatim support.")
    parser.add_argument("--packet-dir", type=Path, required=True)
    parser.add_argument("--human-labels", type=Path, required=True)
    parser.add_argument("--judge", action="append", default=[], metavar="NAME=PATH")
    parser.add_argument("--out-json", type=Path, required=True)
    parser.add_argument("--out-md", type=Path, default=None)
    args = parser.parse_args(argv)
    if not args.judge:
        raise SystemExit("at least one --judge NAME=PATH is required")

    packet = _read_json(args.packet_dir / "packet.json")
    claims = [c for c in packet["claims"] if isinstance(c, dict)]
    originals = [c for c in claims if not c.get("duplicate_of")]
    ids = [str(c["claim_id"]) for c in originals]
    human_payload = _read_json(args.human_labels)
    human = {str(k): str(v) for k, v in human_payload["labels"].items()}

    result: dict[str, Any] = {
        "schema": "p3c-verbatim-bypass-score-v1",
        "packet_dir": str(args.packet_dir.resolve()),
        "human_labels": str(args.human_labels.resolve()),
        "n_originals": len(ids),
        "human_distribution": {label: sum(1 for cid in ids if human[cid] == label) for label in LABELS},
        "judges": {},
    }
    for item in args.judge:
        if "=" not in item:
            raise SystemExit(f"--judge must be NAME=PATH, got {item!r}")
        name, path_text = item.split("=", 1)
        path = Path(path_text)
        labels = {str(k): str(v) for k, v in _read_json(path)["labels"].items()}
        updated, report = apply_verbatim_support(labels, claims)
        result["judges"][name] = {
            "source_labels": str(path.resolve()),
            "counts": report["counts"],
            "changed": report["changed"],
            "before": score(human, labels, ids),
            "after": score(human, updated, ids),
        }

    _write_json(args.out_json, result)

    if args.out_md is not None:
        lines = [
            "# Verbatim bypass score",
            "",
            f"- packet: `{args.packet_dir}`",
            f"- human labels: `{args.human_labels}`",
            f"- originals: {len(ids)}",
            f"- human distribution: {result['human_distribution']}",
            "",
            "| judge | before agreement | before κ | before FP | after agreement | after κ | after FP | changed |",
            "|---|---:|---:|---:|---:|---:|---:|---:|",
        ]
        for name, row in result["judges"].items():
            b, a = row["before"], row["after"]
            lines.append(
                f"| {name} | {b['agreement']:.4f} ({b['n'] - b['error_count']}/{b['n']}) | "
                f"{b['kappa']:.4f} | {b['fp']} | {a['agreement']:.4f} ({a['n'] - a['error_count']}/{a['n']}) | "
                f"{a['kappa']:.4f} | {a['fp']} | {len(row['changed'])} |"
            )
        lines += ["", "## Changed claims", ""]
        for name, row in result["judges"].items():
            lines.append(f"### {name}")
            if not row["changed"]:
                lines.append("- none")
            for item in row["changed"]:
                lines.append(f"- `{item['claim_id']}`: {item['from']} -> {item['to']}")
            lines.append("")
        args.out_md.parent.mkdir(parents=True, exist_ok=True)
        args.out_md.write_text("\n".join(lines) + "\n", encoding="utf-8")

    for name, row in result["judges"].items():
        b, a = row["before"], row["after"]
        print(
            f"{name}: before {b['agreement']:.4f} k={b['kappa']:.4f} fp={b['fp']} | "
            f"after {a['agreement']:.4f} k={a['kappa']:.4f} fp={a['fp']} | changed={len(row['changed'])}",
            flush=True,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

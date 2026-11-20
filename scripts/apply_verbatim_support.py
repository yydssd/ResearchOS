"""Apply the deterministic verbatim-support pre-pass to a judge labels file.

This script is 0 API: it reads a P3c packet and an existing judge labels JSON,
then writes an updated labels file plus a JSON report.  It is the offline
counterpart of the future ``--verbatim-bypass`` judge-runner flag.

Example:
    python scripts/apply_verbatim_support.py \
      --packet-dir docs/evaluation/p3c_heldout_v2 \
      --labels docs/evaluation/p3c_heldout_v2/probe/judge_A_v2_heldout.json \
      --out docs/evaluation/p3c_verbatim_bypass/heldout/A_v2.labels.json \
      --judge A_v2
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from research_os.reporting.verbatim_identity import apply_verbatim_support  # noqa: E402


def _read_json(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Apply deterministic verbatim support to judge labels.")
    parser.add_argument("--packet-dir", type=Path, required=True)
    parser.add_argument("--labels", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--report", type=Path, default=None)
    parser.add_argument("--judge", default="judge", help="judge name for the report")
    args = parser.parse_args(argv)

    packet = _read_json(args.packet_dir / "packet.json")
    if not isinstance(packet, dict) or not isinstance(packet.get("claims"), list):
        raise SystemExit(f"packet.json has no claims list: {args.packet_dir}")
    claims = [c for c in packet["claims"] if isinstance(c, dict)]

    labels_payload = _read_json(args.labels)
    if not isinstance(labels_payload, dict) or not isinstance(labels_payload.get("labels"), dict):
        raise SystemExit(f"labels file has no labels object: {args.labels}")
    labels = {str(k): str(v) for k, v in labels_payload["labels"].items()}

    updated, report = apply_verbatim_support(labels, claims)
    payload = {
        "schema": "p3c-verbatim-support-v1",
        "judge": args.judge,
        "packet_dir": str(args.packet_dir.resolve()),
        "source_labels": str(args.labels.resolve()),
        "rule": report["rule"],
        "counts": report["counts"],
        "labels": updated,
        "changed": report["changed"],
        "decisions": report["decisions"],
    }
    _write_json(args.out, payload)

    report_path = args.report or args.out.parent / f"{args.out.name}.report.json"
    _write_json(report_path, {"schema": "p3c-verbatim-support-report-v1", **payload})

    counts = report["counts"]
    print(
        "verbatim-support "
        f"judge={args.judge} claims={counts['claims']} verbatim={counts['verbatim']} "
        f"bypassed={counts['bypassed_supported']} changed={counts['changed_from_judge']} "
        f"withheld_note={counts['withheld_invalidating_note']}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

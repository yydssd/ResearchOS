"""Build the P1 three-way comparison for one benchmark task.

This script reads artifacts only: the ResearchOS scorecard for a run and the
recorded Baseline A/B reports under a baseline directory. It never calls a
model, so it cannot fill token usage that the baseline reports never recorded.

Examples
--------
python scripts/compare_p1_baseline.py --task aioir_001
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from research_os.benchmark.comparison import write_comparison  # noqa: E402


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Compare ResearchOS with recorded Baseline A/B.")
    parser.add_argument("--task", default="aioir_001", help="task id")
    parser.add_argument(
        "--task-file",
        default=None,
        help="task JSON path (default: benchmarks/tasks/<task>.json)",
    )
    parser.add_argument(
        "--run-dir",
        default=str(REPO / "reports" / "full-paper-test-llm" / "run_9e00a02544d5"),
        help="run directory containing scorecard.json",
    )
    parser.add_argument(
        "--baseline-root",
        default=str(REPO / "reports" / "p8-baseline-full"),
        help="directory containing baseline_a/ and baseline_b/ reports",
    )
    parser.add_argument(
        "--out-dir",
        default=str(REPO / "reports" / "full-paper-test-llm" / "p1-baseline"),
        help="output directory",
    )
    return parser.parse_args()


def main() -> int:
    args = _parse_args()
    task_file = Path(args.task_file) if args.task_file else REPO / "benchmarks" / "tasks" / f"{args.task}.json"
    if not task_file.exists():
        print(f"task file not found: {task_file}", file=sys.stderr)
        return 2
    if not Path(args.run_dir).exists():
        print(f"run dir not found: {args.run_dir}", file=sys.stderr)
        return 2
    json_path, markdown_path = write_comparison(
        task_file,
        args.run_dir,
        args.baseline_root,
        args.out_dir,
        root=REPO,
    )
    print(f"wrote {json_path}")
    print(f"wrote {markdown_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

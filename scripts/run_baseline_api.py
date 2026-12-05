"""CLI runner for the full-corpus Baseline A and chunk-level Baseline B.

The API key is read only from the environment (`RESEARCHOS_LLM_API_KEY`, then
`DEEPSEEK_API_KEY`). It is never printed, written into a report or persisted to
disk. Without a credential the runner writes a NOT_MEASURED summary and exits
with code 3; it does not contact the network.

Examples
--------
# Smoke one task (set RESEARCHOS_LLM_API_KEY first)
python scripts/run_baseline_api.py --task aioir_001

# Two full runs, both variants, into reports/p8-baseline-full
python scripts/run_baseline_api.py --runs 2 --variant all
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from research_os.benchmark.baseline_runner import (  # noqa: E402
    run_baseline_batch,
    summarize_totals,
)
from research_os.benchmark.tasks import load_tasks  # noqa: E402

TASK_DIR = REPO / "benchmarks" / "tasks"
DEFAULT_OUT = REPO / "reports" / "p8-baseline-full"
VALID_VARIANTS = ("baseline_a", "baseline_b")


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run Baseline A/B against an OpenAI-compatible endpoint.")
    parser.add_argument("--task", action="append", help="task id; repeat to select several; omit for all")
    parser.add_argument("--variant", choices=("baseline_a", "baseline_b", "all"), default="all")
    parser.add_argument("--out", default=str(DEFAULT_OUT), help="output directory")
    parser.add_argument("--model", default="deepseek-flash")
    parser.add_argument("--base-url", default="https://api.deepseek.com")
    parser.add_argument("--runs", type=int, default=1, help="number of full repetitions")
    return parser.parse_args()


def _resolve_key() -> str | None:
    return os.environ.get("RESEARCHOS_LLM_API_KEY") or os.environ.get("DEEPSEEK_API_KEY")


def main() -> int:
    args = _parse_args()
    tasks = load_tasks(TASK_DIR, root=REPO)
    if args.task:
        wanted = set(args.task)
        tasks = [task for task in tasks if task.id in wanted]
        if not tasks:
            print(f"no task matched: {sorted(wanted)}")
            return 2

    variants = VALID_VARIANTS if args.variant == "all" else (args.variant,)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    api_key = _resolve_key()
    if api_key is None:
        run_baseline_batch(
            tasks,
            list(variants),
            out=out,
            model=args.model,
            base_url=args.base_url,
            api_key=None,
        )
        print("NO_CREDENTIAL: set RESEARCHOS_LLM_API_KEY or DEEPSEEK_API_KEY to call the model")
        return 3

    all_entries: list[dict] = []
    for run_index in range(1, max(args.runs, 1) + 1):
        run_out = out if args.runs == 1 else out / f"run{run_index}"
        entries = run_baseline_batch(
            tasks,
            list(variants),
            out=run_out,
            model=args.model,
            base_url=args.base_url,
            api_key=api_key,
        )
        for entry in entries:
            entry["run"] = run_index
        all_entries.extend(entries)

    if args.runs > 1:
        summary = {
            "generated_at": None,
            "results": all_entries,
            "totals": summarize_totals(all_entries),
        }
        (out / "scorecards.json").write_text(
            json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    measured = sum(1 for entry in all_entries if entry["scorecard"]["status"] == "MEASURED")
    print(f"done: {measured}/{len(all_entries)} entries MEASURED; output: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

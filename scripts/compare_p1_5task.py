"""Build the 5-task P1 panel from existing ResearchOS runs and recorded baselines.

ResearchOS runs are re-scored from `reports/bench-p8-round4/bench.db` with the
current report metrics (report claims, report facts, report source coverage,
report locatability). This does not call a model and does not create new runs.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from research_os.benchmark.comparison import collect_baseline_runs  # noqa: E402
from research_os.benchmark.metrics import score_run  # noqa: E402
from research_os.benchmark.panel import build_panel, render_panel_markdown  # noqa: E402
from research_os.benchmark.tasks import load_task  # noqa: E402
from research_os.storage import tables  # noqa: F401,E402


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build the 5-task P1 comparison panel.")
    parser.add_argument(
        "--tasks",
        default="aioir_001,aioir_002,aioir_003,aioir_004,aioir_005",
        help="comma-separated task ids",
    )
    parser.add_argument(
        "--task-dir",
        default=str(REPO / "benchmarks" / "tasks"),
        help="task JSON directory",
    )
    parser.add_argument(
        "--round4",
        default=str(REPO / "reports" / "bench-p8-round4"),
        help="directory containing bench.db and scorecard.json for the ResearchOS batch",
    )
    parser.add_argument(
        "--baseline-root",
        default=str(REPO / "reports" / "p8-baseline-full"),
        help="directory containing run*/baseline_a|b/<task>.json",
    )
    parser.add_argument(
        "--out-dir",
        default=str(REPO / "reports" / "full-paper-test-llm" / "p1-5task"),
        help="output directory",
    )
    return parser.parse_args()


def _run_ids(round4: Path) -> dict[str, str]:
    scorecard = json.loads((round4 / "scorecard.json").read_text(encoding="utf-8"))
    result: dict[str, str] = {}
    for row in scorecard.get("results", []):
        if row.get("run_id"):
            result[row["task_id"]] = row["run_id"]
    return result


def main() -> int:
    args = _parse_args()
    task_ids = [item.strip() for item in args.tasks.split(",") if item.strip()]
    task_dir = Path(args.task_dir)
    round4 = Path(args.round4)
    baseline_root = Path(args.baseline_root)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    tasks = [load_task(task_dir / f"{task_id}.json", root=REPO) for task_id in task_ids]
    run_ids = _run_ids(round4)
    missing = [task.id for task in tasks if task.id not in run_ids]
    if missing:
        print(f"no ResearchOS run id in round4 scorecard: {missing}", file=sys.stderr)
        return 2

    engine = create_engine(
        "sqlite:///" + str((round4 / "bench.db").resolve()),
        connect_args={"check_same_thread": False},
    )
    Session = sessionmaker(bind=engine, expire_on_commit=False)
    cards: dict[str, dict] = {}
    for task in tasks:
        with Session() as session:
            cards[task.id] = score_run(session, task, run_ids[task.id]).to_dict()

    baseline_runs = {task.id: collect_baseline_runs(task, baseline_root, root=REPO) for task in tasks}
    payload = build_panel(
        tasks,
        cards,
        baseline_runs,
        generated_from={
            "round4": str(round4),
            "baseline_root": str(baseline_root),
            "out_dir": str(out_dir),
            "task_dir": str(task_dir),
        },
    )

    (out_dir / "panel.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (out_dir / "panel.md").write_text(render_panel_markdown(payload), encoding="utf-8")
    (out_dir / "researchos_rescored.json").write_text(
        json.dumps(cards, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"wrote {out_dir / 'panel.json'}")
    print(f"wrote {out_dir / 'panel.md'}")
    print(f"wrote {out_dir / 'researchos_rescored.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

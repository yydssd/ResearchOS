"""Render P2 report artifacts from a P8 bench database.

This is the offline bridge between the machine ledger and the human report:
it never calls a model, never changes `render_memo`, and never scores support.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from research_os.benchmark.metrics import check_citations, ledger_metrics, report_metrics
from research_os.benchmark.tasks import load_tasks
from research_os.reporting.artifacts import render_research_report
from research_os.reporting.memo import collect_run_graph
from research_os.storage.database import init_db, session_scope

DEFAULT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = DEFAULT_ROOT / "reports" / "bench-p8-round4" / "bench.db"
DEFAULT_TASKS = DEFAULT_ROOT / "benchmarks" / "tasks"
DEFAULT_SCORECARD = DEFAULT_ROOT / "reports" / "bench-p8-round4" / "scorecard.json"
DEFAULT_OUT = DEFAULT_ROOT / "reports" / "p8-closeout-p2"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--tasks", type=Path, default=DEFAULT_TASKS)
    parser.add_argument("--scorecard", type=Path, default=DEFAULT_SCORECARD)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument(
        "--max-claims",
        type=int,
        default=12,
        help="Maximum report claims per task (default: 12, unchanged from baseline).",
    )
    args = parser.parse_args()
    if args.max_claims < 1:
        parser.error("--max-claims must be a positive integer (>= 1)")

    args.out.mkdir(parents=True, exist_ok=True)
    init_db(f"sqlite:///{args.db.as_posix()}")
    tasks = {task.id: task for task in load_tasks(args.tasks)}
    scorecard = json.loads(args.scorecard.read_text(encoding="utf-8"))
    rows = {
        row["task_id"]: row["run_id"]
        for row in scorecard["results"]
        if row.get("run_id")
    }

    summary = {}
    with session_scope() as session:
        for task_id, run_id in sorted(rows.items()):
            graph = collect_run_graph(session, run_id)
            if graph is None:
                summary[task_id] = {"run_id": run_id, "status": "NO_GRAPH"}
                continue
            task = tasks[task_id]
            check = check_citations(session, graph)
            report = render_research_report(graph, task=task, max_claims=args.max_claims)
            (args.out / f"{task_id}.md").write_text(report, encoding="utf-8")
            report_metric = report_metrics(graph, task, check)
            ledger_metric = ledger_metrics(graph, task)
            summary[task_id] = {
                "run_id": run_id,
                "status": "RENDERED",
                "report_claim_count": report_metric["report_claim_count"].value,
                "report_critical_fact_coverage": report_metric["report_critical_fact_coverage"].value,
                "report_verbatim_rate": report_metric["report_verbatim_rate"].value,
                "report_citation_locatability": report_metric["report_citation_locatability"].value,
                "report_source_coverage": report_metric["report_source_coverage"].value,
                "report_completeness": report_metric["report_completeness"].value,
                "report_citation_support": report_metric["report_citation_support"].status.value,
                "report_concision": report_metric["report_concision"].value,
                "ledger_claim_count": ledger_metric["ledger_claim_count"].value,
                "ledger_claim_kind_counts": ledger_metric["ledger_claim_kind_counts"].details["counts"],
            }

    (args.out / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

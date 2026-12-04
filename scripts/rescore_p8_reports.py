"""Recompute report-level metrics for an existing P8 bench scorecard.

Report claims are selected by ``reporting.artifacts.select_report_claims``,
which can change without re-running retrieval or the model. This script reads
the persisted run graph, recomputes only the report metrics, and writes a new
scorecard file; ledger, model-call cost and non-report metrics are preserved.

Usage::

    python scripts/rescore_p8_reports.py \
      --db reports/bench-p8-researchos5b/bench.db \
      --scorecard reports/bench-p8-researchos5b/scorecard.json \
      --out reports/bench-p8-researchos5b-rescored/scorecard.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from research_os.benchmark.metrics import check_citations, report_metrics  # noqa: E402
from research_os.benchmark.tasks import load_task  # noqa: E402
from research_os.reporting.memo import collect_run_graph  # noqa: E402
from research_os.storage.database import init_db, session_scope  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, required=True)
    parser.add_argument("--tasks", type=Path, default=REPO / "benchmarks" / "tasks")
    parser.add_argument("--scorecard", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)

    payload = json.loads(args.scorecard.read_text(encoding="utf-8"))
    init_db(f"sqlite:///{args.db.resolve().as_posix()}")
    updated = 0
    with session_scope() as session:
        for entry in payload.get("results", []):
            card = entry.get("scorecard")
            if not card or not card.get("run_id"):
                continue
            task_id = entry["task_id"]
            graph = collect_run_graph(session, card["run_id"])
            if graph is None:
                raise SystemExit(f"no persisted graph for {task_id}/{card['run_id']}")
            task = load_task(args.tasks / f"{task_id}.json", root=REPO)
            metrics = report_metrics(graph, task, check_citations(session, graph))
            for name, metric in metrics.items():
                card.setdefault("metrics", {})[name] = metric.to_dict()
            updated += 1

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"rescored {updated} task(s); wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Aggregate the three-run five-task rerun into a variance table.

Inputs (gitignored artifacts):
  reports/bench-p8-baseline5-r3/run{1,2,3}/<variant>/<task>.json
  reports/bench-p8-ros5-r3/run{1,2,3}/scorecard.json

The baseline side is rescored from the recorded reports with the same helpers
the panel uses, so the numbers here are comparable with
docs/evaluation/2026-12-04-mvp5-panel.md rather than a second definition.
"""

from __future__ import annotations

import json
import statistics
from pathlib import Path

from research_os.benchmark.comparison import (
    discover_baseline_reports,
    researchos_report_summary,
    score_baseline_report,
)
from research_os.benchmark.tasks import REPO_ROOT, load_tasks

BASELINE = REPO_ROOT / "reports" / "bench-p8-baseline5-r3"
ROS = REPO_ROOT / "reports" / "bench-p8-ros5-r3"


def _baseline_run(variant: str, run_index: int) -> dict[str, object]:
    facts = sources = locatable = claims = unsupported = 0
    fact_total = source_total = 0
    for task in load_tasks(REPO_ROOT / "benchmarks" / "tasks"):
        path = BASELINE / f"run{run_index}" / variant / f"{task.id}.json"
        if not path.exists():
            continue
        scored = score_baseline_report(task, path)
        facts += scored.facts
        fact_total += scored.fact_total
        sources += scored.sources
        source_total += scored.source_total
        locatable += scored.locatable
        claims += scored.claims
        unsupported += scored.unsupported
    payload = json.loads((BASELINE / "scorecards.json").read_text("utf-8"))
    entries = [
        e
        for e in payload["results"]
        if e["variant"] == variant and e.get("run") == run_index
    ]
    prompt = sum((e["scorecard"].get("cost") or {}).get("prompt_tokens") or 0 for e in entries)
    completion = sum(
        (e["scorecard"].get("cost") or {}).get("completion_tokens") or 0 for e in entries
    )
    elapsed = sum((e["scorecard"].get("cost") or {}).get("elapsed_ms") or 0 for e in entries)
    return {
        "facts": facts,
        "fact_total": fact_total,
        "sources": sources,
        "source_total": source_total,
        "locatable": locatable,
        "claims": claims,
        "unsupported": unsupported,
        "prompt": prompt,
        "completion": completion,
        "seconds": elapsed / 1000,
    }


def _ros_run(run_index: int) -> dict[str, object]:
    payload = json.loads((ROS / f"run{run_index}" / "scorecard.json").read_text("utf-8"))
    facts = fact_total = loose = loose_total = 0
    sources = source_total = locatable = claims = 0
    seconds = 0.0
    for entry in payload["results"]:
        summary = researchos_report_summary(entry["scorecard"])
        facts += summary["strict_facts"]["covered"]
        fact_total += summary["strict_facts"]["total"]
        loose += summary["loose_facts"]["covered"]
        loose_total += summary["loose_facts"]["total"]
        sources += summary["source_coverage"]["covered"]
        source_total += summary["source_coverage"]["total"]
        locatable += summary["locatable"]["covered"]
        claims += summary["report_claims"]
        wall = (entry["scorecard"].get("cost") or {}).get("wall_clock_seconds") or {}
        seconds += float(wall.get("value") or 0)
    return {
        "facts": facts,
        "fact_total": fact_total,
        "loose": loose,
        "loose_total": loose_total,
        "sources": sources,
        "source_total": source_total,
        "locatable": locatable,
        "claims": claims,
        "seconds": seconds,
    }


def main() -> None:
    rows = {"baseline_a": [], "baseline_b": [], "researchos": []}
    for run in (1, 2, 3):
        rows["baseline_a"].append(_baseline_run("baseline_a", run))
        rows["baseline_b"].append(_baseline_run("baseline_b", run))
        rows["researchos"].append(_ros_run(run))

    for arm, runs in rows.items():
        print(f"\n## {arm}")
        for i, row in enumerate(runs, 1):
            print(f"run{i}: {row}")
        for key in ("facts", "sources", "locatable", "claims"):
            values = [row[key] for row in runs]
            print(
                f"{key}: {values} mean {statistics.mean(values):.2f} "
                f"sd {statistics.stdev(values):.2f}"
            )
        for key in ("prompt", "completion", "seconds"):
            values = [row.get(key) for row in runs]
            if any(values):
                numbers = [float(v or 0) for v in values]
                print(
                    f"{key}: {[round(v, 1) for v in numbers]} "
                    f"mean {statistics.mean(numbers):.1f} sd {statistics.stdev(numbers):.1f}"
                )


if __name__ == "__main__":
    main()

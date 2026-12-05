"""Build the 3-way MVP panel from a ResearchOS bench dir and baseline reports.

Reads only local artifacts: no model call and no network. The panel keeps
citation_support / contradiction recall as NOT_MEASURED rather than deriving a
"correctness" number from locatability.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from research_os.benchmark.comparison import collect_baseline_runs  # noqa: E402
from research_os.benchmark.panel import build_panel, render_panel_markdown  # noqa: E402
from research_os.benchmark.tasks import load_task  # noqa: E402


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build a 3-way ResearchOS / Baseline A / B panel.")
    parser.add_argument(
        "--tasks",
        default="aioir_001,aioir_002,aioir_003,aioir_004,aioir_005",
        help="comma-separated task ids",
    )
    parser.add_argument("--task-dir", default=str(REPO / "benchmarks" / "tasks"))
    parser.add_argument("--researchos", required=True, help="bench output dir with scorecard.json")
    parser.add_argument("--baseline-root", required=True, help="baseline output dir")
    parser.add_argument("--out", required=True, help="output prefix, e.g. reports/mvp5/panel")
    parser.add_argument(
        "--support-labels",
        help="optional labels_a_v6.json from judge_p1_support_fulltext.py; shown as SCREENING_ONLY",
    )
    parser.add_argument(
        "--human-anchors",
        help="optional JSON with prior user adjudications keyed by current item_id",
    )
    parser.add_argument(
        "--human-review-score",
        help="optional score.json from score_current_citation_review.py",
    )
    parser.add_argument(
        "--user-adjudication",
        help="optional adjudication.json from adjudicate_current_citation_review.py",
    )
    return parser.parse_args()


def main() -> int:
    args = _parse_args()
    task_ids = [item.strip() for item in args.tasks.split(",") if item.strip()]
    task_dir = Path(args.task_dir)
    researchos_dir = Path(args.researchos)
    baseline_root = Path(args.baseline_root)
    out_prefix = Path(args.out)
    out_prefix.parent.mkdir(parents=True, exist_ok=True)

    tasks = [load_task(task_dir / f"{task_id}.json", root=REPO) for task_id in task_ids]
    scorecard_path = researchos_dir / "scorecard.json"
    scorecard = json.loads(scorecard_path.read_text(encoding="utf-8"))
    cards = {
        row["task_id"]: row["scorecard"]
        for row in scorecard.get("results", [])
        if row.get("scorecard")
    }
    missing = [task.id for task in tasks if task.id not in cards]
    if missing:
        print(f"no ResearchOS scorecard for: {missing}", file=sys.stderr)
        return 2

    baselines = {
        task.id: collect_baseline_runs(task, baseline_root, root=REPO) for task in tasks
    }
    empty = [
        task.id
        for task in tasks
        if not baselines[task.id]["baseline_a"] or not baselines[task.id]["baseline_b"]
    ]
    if empty:
        print(f"missing baseline reports for: {empty}", file=sys.stderr)
        return 2

    support = (
        json.loads(Path(args.support_labels).read_text(encoding="utf-8"))
        if args.support_labels
        else {}
    )
    anchors_doc = (
        json.loads(Path(args.human_anchors).read_text(encoding="utf-8"))
        if args.human_anchors
        else {}
    )
    anchors = {
        row["item_id"]: row["label"]
        for row in anchors_doc.get("anchors", [])
        if row.get("item_id") and row.get("label")
    }
    human_review = (
        json.loads(Path(args.human_review_score).read_text(encoding="utf-8"))
        if args.human_review_score
        else None
    )
    user_adjudication = (
        json.loads(Path(args.user_adjudication).read_text(encoding="utf-8"))
        if args.user_adjudication
        else None
    )
    payload = build_panel(
        tasks,
        cards,
        baselines,
        generated_from={
            "researchos": str(researchos_dir),
            "baselines": str(baseline_root),
            "scorecard": str(scorecard_path),
            "panel_out": str(out_prefix),
            **({"support_labels": args.support_labels} if args.support_labels else {}),
            **({"human_anchors": args.human_anchors} if args.human_anchors else {}),
            **({"user_adjudication": args.user_adjudication} if args.user_adjudication else {}),
        },
        support_labels=support.get("labels") or None,
        support_anchors=anchors or None,
        human_review=human_review,
        user_adjudication=user_adjudication,
        support_profile=support.get("profile", ""),
    )
    json_path = out_prefix.with_suffix(".json")
    md_path = out_prefix.with_suffix(".md")
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    md_path.write_text(render_panel_markdown(payload), encoding="utf-8")
    print(payload["verdict"]["headline"])
    print(f"panel_json: {json_path}")
    print(f"panel_md:   {md_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

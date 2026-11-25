"""P3 report synthesis renderer.

Default is the deterministic offline baseline (zero API).  `--mode llm` uses the
configured OpenAI-compatible provider and fails loudly when no key is present;
it never silently falls back to offline.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from research_os.benchmark.metrics import check_citations
from research_os.benchmark.tasks import load_tasks
from research_os.config import Settings
from research_os.reporting.memo import collect_run_graph
from research_os.reporting.synthesis import (
    ReportSynthesizer,
    render_synthesized_report,
    synthesize_offline,
    synthesis_metrics,
)
from research_os.storage.database import init_db, session_scope

DEFAULT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = DEFAULT_ROOT / "reports" / "bench-p8-round4" / "bench.db"
DEFAULT_TASKS = DEFAULT_ROOT / "benchmarks" / "tasks"
DEFAULT_SCORECARD = DEFAULT_ROOT / "reports" / "bench-p8-round4" / "scorecard.json"
DEFAULT_OUT = DEFAULT_ROOT / "reports" / "p8-closeout-p3"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--tasks", type=Path, default=DEFAULT_TASKS)
    parser.add_argument("--scorecard", type=Path, default=DEFAULT_SCORECARD)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--mode", choices=("offline", "llm"), default="offline")
    parser.add_argument("--model", default=None)
    parser.add_argument("--base-url", default="https://api.deepseek.com")
    parser.add_argument(
        "--api-key-file",
        type=Path,
        default=None,
        help="read the API key from a one-line file instead of RESEARCHOS_LLM_API_KEY",
    )
    parser.add_argument("--max-claims", type=int, default=12)
    parser.add_argument(
        "--require-context-plus-evidence",
        action="store_true",
        help=(
            "LLM mode only: reject claims that do not contain a cited evidence "
            "sentence plus at least 10 characters of context; off by default"
        ),
    )
    parser.add_argument("--task", default=None, help="render one task only (smoke test)")
    args = parser.parse_args()
    if args.require_context_plus_evidence and args.mode != "llm":
        print(
            "--require-context-plus-evidence is only supported with --mode llm",
            flush=True,
        )
        return 2

    args.out.mkdir(parents=True, exist_ok=True)
    init_db(f"sqlite:///{args.db.as_posix()}")
    tasks = {task.id: task for task in load_tasks(args.tasks)}
    scorecard = json.loads(args.scorecard.read_text(encoding="utf-8"))
    rows = {
        row["task_id"]: row["run_id"]
        for row in scorecard["results"]
        if row.get("run_id")
    }
    if args.task:
        if args.task not in rows:
            print(f"task {args.task!r} not found in scorecard", flush=True)
            return 1
        rows = {args.task: rows[args.task]}

    synthesizer = None
    model_name = None
    if args.mode == "llm":
        settings = Settings()
        model_name = args.model or settings.llm_model or "deepseek-flash"
        key = settings.llm_api_key
        if args.api_key_file is not None:
            try:
                key = next(
                    line.strip()
                    for line in args.api_key_file.read_text(encoding="utf-8").splitlines()
                    if line.strip()
                )
            except StopIteration:
                key = ""
            except OSError as exc:
                print(f"cannot read api key file {args.api_key_file}: {exc}", flush=True)
                return 1
        if not key:
            print(
                "llm mode requires RESEARCHOS_LLM_API_KEY or --api-key-file; "
                "refusing to fall back to offline",
                flush=True,
            )
            return 1
        from research_os.llm.openai_compat import OpenAICompatibleProvider

        provider = OpenAICompatibleProvider(
            base_url=args.base_url,
            api_key=key,
            model=model_name,
        )
        synthesizer = ReportSynthesizer(provider)

    summary: dict[str, object] = {}
    cards: list[dict] = []
    with session_scope() as session:
        for task_id, run_id in sorted(rows.items()):
            graph = collect_run_graph(session, run_id)
            if graph is None:
                summary[task_id] = {"run_id": run_id, "status": "NO_GRAPH"}
                continue
            task = tasks[task_id]
            check = check_citations(session, graph)
            report_path = args.out / f"{task_id}.md"
            report_path.unlink(missing_ok=True)
            if synthesizer is None:
                attempt = synthesize_offline(graph, task=task, max_claims=args.max_claims)
            else:
                attempt = synthesizer.synthesize(
                    graph,
                    task=task,
                    max_claims=args.max_claims,
                    require_context_plus_evidence=args.require_context_plus_evidence,
                )
            if attempt.error or not attempt.claims:
                summary[task_id] = {
                    "run_id": run_id,
                    "status": "SYNTHESIS_FAILED",
                    "error": attempt.error or "no valid synthesized claims",
                    "rejected": list(attempt.rejected),
                }
                continue
            report_text = render_synthesized_report(
                graph, attempt.claims, task=task, max_claims=args.max_claims
            )
            report_path.write_text(report_text, encoding="utf-8")
            metrics = synthesis_metrics(graph, task, attempt.claims, check, report_text)
            summary[task_id] = {
                "run_id": run_id,
                "status": "RENDERED",
                "mode": args.mode,
                "model": model_name,
                "report_claim_count": metrics["report_claim_count"].value,
                "report_verbatim_rate": metrics["report_verbatim_rate"].value,
                "report_context_plus_evidence_rate": metrics[
                    "report_context_plus_evidence_rate"
                ].value,
                "report_synthesis_rate": metrics["report_synthesis_rate"].value,
                "report_critical_fact_coverage": metrics["report_critical_fact_coverage"].value,
                "report_source_coverage": metrics["report_source_coverage"].value,
                "report_citation_locatability": metrics["report_citation_locatability"].value,
                "report_citation_support": metrics["report_citation_support"].status.value,
                "report_concision": metrics["report_concision"].value,
                "rejected": list(attempt.rejected),
                "prompt_tokens": attempt.prompt_tokens,
                "completion_tokens": attempt.completion_tokens,
                "cost_usd": attempt.cost_usd,
            }
            cards.append(
                {
                    "task_id": task_id,
                    "run_id": run_id,
                    "mode": args.mode,
                    "metrics": {name: metric.to_dict() for name, metric in metrics.items()},
                }
            )

    (args.out / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (args.out / "scorecard.json").write_text(
        json.dumps(
            {"generated_at": "2026-11-18", "mode": args.mode, "model": model_name, "source": "bench-p8-round4", "cards": cards},
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if all(item.get("status") == "RENDERED" for item in summary.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())

"""Check one run against the §36 Definition of Done, item by item.

The unit tests cover pieces; this script answers the only question an outside
reviewer asks: "run the command, then show me each artefact the plan demands."
It reads a finished run from its database, renders the memo, and checks presence
plus the mechanical half of traceability (evidence offsets cut back to the chunk).
Semantic citation support is deliberately not scored here.

    python scripts/mvp1_acceptance.py --db reports/mvp-fresh/check7.db
    python scripts/mvp1_acceptance.py --db ... --run-id run_xxx --json

Exit 0 only when every required item passes; `NOT_MEASURED` metrics are reported
by the closure document, not by this harness.
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from research_os.benchmark.tasks import REPO_ROOT, load_tasks
from research_os.reporting.artifacts import select_report_claims
from research_os.reporting.memo import collect_run_graph, render_memo
from research_os.storage.database import init_db, session_scope
from scripts.verify_run_traceability import check_traceability

HEADINGS = [
    "# Research Question",
    "# Scope and Search Strategy",
    "# Key Findings",
    "# Contradictions and Open Questions",
    "# Uncertainty",
    "# Sources",
]


@dataclass
class Check:
    name: str
    ok: bool
    detail: str


def _section(memo: str, heading: str) -> str:
    if heading not in memo:
        return ""
    body = memo.split(heading, 1)[1]
    return body.split("\n# ", 1)[0].strip()


def _latest_completed(con: sqlite3.Connection) -> str | None:
    row = con.execute(
        "select id from runs where status = 'COMPLETED' order by rowid desc limit 1"
    ).fetchone()
    return row[0] if row else None


def check_run(db_path: Path, run_id: str | None = None) -> tuple[str, list[Check]]:
    con = sqlite3.connect(db_path)
    try:
        chosen = run_id or _latest_completed(con)
        if chosen is None:
            return "", [Check("run", False, "no COMPLETED run in this database")]
        trace_counts, trace_failures = check_traceability(con)
    finally:
        con.close()

    init_db(f"sqlite:///{db_path.resolve()}")
    with session_scope() as session:
        graph = collect_run_graph(session, chosen)
        if graph is None:
            return chosen, [Check("run", False, f"{chosen} not found")]
        memo = render_memo(graph)
        report_claims = select_report_claims(graph, max_claims=12)

    checks: list[Check] = []

    checks.append(
        Check(
            "research question",
            bool(graph.question_text.strip()),
            graph.question_text[:90],
        )
    )

    plan = _section(memo, "# Scope and Search Strategy")
    checks.append(
        Check(
            "research plan / search strategy",
            len(plan) > 60 and any(word in plan.lower() for word in ("provider", "local", "query")),
            f"{len(plan)} chars",
        )
    )

    verified = sum(1 for source in graph.sources if source.verified)
    checks.append(
        Check(
            "verified sources",
            bool(graph.sources) and verified == len(graph.sources),
            f"{len(graph.sources)} version(s), verified flag {verified}",
        )
    )

    checks.append(
        Check(
            "structured evidence",
            bool(graph.evidence),
            f"{len(graph.evidence)} evidence object(s)",
        )
    )

    supported = [claim for claim in graph.claims if claim.status.value == "SUPPORTED"]
    checks.append(
        Check(
            "claims",
            bool(supported),
            f"{len(supported)} supported / {len(graph.claims)} total",
        )
    )

    ungrounded = [
        claim.id for claim in supported if not graph.supports.get(claim.id)
    ]
    checks.append(
        Check(
            "supporting evidence",
            not ungrounded,
            f"{len(supported) - len(ungrounded)}/{len(supported)} supported claims have evidence"
            + (f"; missing {ungrounded[:3]}" if ungrounded else ""),
        )
    )

    contradictions = _section(memo, "# Contradictions and Open Questions")
    honest_empty = (
        "No comparable claim pair" in contradictions
        or "No contradiction assessment was run" in contradictions
    )
    checks.append(
        Check(
            "contradicting evidence / scope differences",
            bool(graph.assessments) or honest_empty,
            f"{len(graph.assessments)} assessment(s)"
            + ("" if graph.assessments else "; memo states none was possible"),
        )
    )

    uncertainty = _section(memo, "# Uncertainty")
    checks.append(
        Check(
            "uncertainty",
            len(uncertainty) > 20,
            f"{len(uncertainty)} chars",
        )
    )

    missing = [heading for heading in HEADINGS if heading not in memo]
    checks.append(
        Check(
            "Markdown memo",
            not missing and len(memo) > 500,
            f"{len(memo)} chars" + (f"; missing {missing}" if missing else ""),
        )
    )

    bad_evidence = (
        trace_counts["mismatch"] + trace_counts["no_chunk"] + trace_counts["no_offsets"]
    )
    checks.append(
        Check(
            "evidence -> chunk offsets",
            trace_counts["total"] > 0 and bad_evidence == 0,
            f"{trace_counts['offset_ok']}/{trace_counts['total']} cut back verbatim"
            + (f"; {bad_evidence} bad" if bad_evidence else ""),
        )
    )

    untraced = []
    for claim in report_claims:
        chain = graph.supports.get(claim.id, [])
        if not any(
            item.chunk_id and item.char_start is not None and item.char_end is not None
            for item in chain
        ):
            untraced.append(claim.id)
    checks.append(
        Check(
            "report claim -> evidence -> source location",
            bool(report_claims) and not untraced,
            f"{len(report_claims) - len(untraced)}/{len(report_claims)} report claims traced"
            + (f"; missing {untraced[:3]}" if untraced else ""),
        )
    )

    tasks = load_tasks(REPO_ROOT / "benchmarks" / "tasks")
    checks.append(
        Check(
            "benchmark tasks",
            len(tasks) >= 5,
            f"{len(tasks)} task(s)",
        )
    )

    if trace_failures:
        checks.append(
            Check("offset failure detail", False, str(trace_failures[:2]))
        )

    return chosen, checks


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", type=Path, required=True)
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    run_id, checks = check_run(args.db, args.run_id)
    if args.json:
        print(json.dumps({"run_id": run_id, "checks": [asdict(c) for c in checks]}, ensure_ascii=False, indent=2))
    else:
        print(f"MVP-1 acceptance — run {run_id or '(none)'}")
        for check in checks:
            print(f"[{'PASS' if check.ok else 'FAIL'}] {check.name:<46} {check.detail}")
        failed = [check for check in checks if not check.ok]
        print(f"\n{len(checks) - len(failed)}/{len(checks)} checks passed")
        if failed:
            print("not complete: " + ", ".join(check.name for check in failed))

    return 0 if all(check.ok for check in checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())

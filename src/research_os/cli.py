"""Primary command-line interface (plan §29).

Commands: run · status · claims · report · brief · inspect-claim · inspect-conclusion · prune-html · corpus · bench
"""

from __future__ import annotations

import argparse
import json
import sys

from research_os.storage.database import init_db, session_scope
from research_os.storage.repositories import (
    SqlClaimRepository,
    SqlRunRepository,
    SqlSourceVersionRepository,
    SqlWorkRepository,
)
from research_os.config import settings
from research_os.domain.enums import RunStatus
from research_os.llm.factory import build_describer
from research_os.orchestration.supervisor import Supervisor
from research_os.reporting.briefing import build_briefing_from_run, render_briefing
from research_os.reporting.memo import build_memo_from_run, inspect_claim, inspect_conclusion
from research_os.sources.fetch import DEFAULT_HTML_CACHE, prune_html_cache
from research_os.sources.providers import build_providers
from research_os.sources.query import query_language_hint


def _non_negative_int(value: str) -> int:
    """argparse type for caps: 0 is meaningful ("none"), negatives are not."""
    number = int(value)
    if number < 0:
        raise argparse.ArgumentTypeError(f"must be >= 0, got {number}")
    return number


def _cmd_run(args: argparse.Namespace) -> int:
    """One command for MVP-1: question -> discovery -> read -> memo (§36).

    `--source` switches to the local slice; without it the live chain runs even
    when `--live` is omitted, because the definition of done is a single
    `research-os run --question "..."` with no other flag.
    """
    live = args.live or not args.source
    # Every refusal happens before `init_db()`: a bad invocation must not create
    # or replace a database, and the unit tests must not need one.
    if args.live and args.source:
        print(
            "--live and --source are mutually exclusive: the live path reads works "
            "discovery already registered, which a local file would duplicate.",
            file=sys.stderr,
        )
        return 2
    if live and not settings.provider_names:
        print(
            "no search provider configured; set RESEARCHOS_SEARCH_PROVIDERS "
            "or pass --source for a local paper",
            file=sys.stderr,
        )
        return 2
    if live and not args.query and query_language_hint(args.question):
        print(
            "the question has no searchable ASCII key terms (Chinese is not tokenized here); "
            "pass --query 'english keywords' to search, or use --source for a local paper.",
            file=sys.stderr,
        )
        return 2
    init_db()
    with session_scope() as session:
        supervisor = Supervisor(session, method_describer=build_describer(settings))
        run = supervisor.create_run(question_text=args.question, domain=args.domain)
        if live:
            # Only forward a cap the caller actually set: `None` means "the run's
            # budget", and passing it explicitly would break callers that
            # substitute their own discovery step.
            discovery_kwargs: dict[str, object] = {"max_queries": 2}
            if args.max_candidates is not None:
                discovery_kwargs["max_candidates"] = args.max_candidates
            if args.query:
                discovery_kwargs["queries"] = args.query
            discovered = supervisor.run_source_discovery(run.id, **discovery_kwargs)
            # Commit before the network gets a vote. Fetching takes minutes on a
            # slow link and a killed process used to roll the whole run back,
            # leaving no record of what was discovered (measured: zero versions).
            session.commit()
            print(f"run_id:     {run.id}")
            print(f"queries:    {' | '.join(discovered['queries'])}")
            print(
                f"candidates: {discovered['candidates']}  "
                f"works: {discovered['works']}  verified: {discovered['verified']}"
            )
            if not discovered["verified"]:
                print("nothing verified to read; stopping", file=sys.stderr)
                return 1
            versions = [v for v in SqlSourceVersionRepository(session).list_by_run(run.id) if v.verified]
            result = supervisor.run_deep_read(
                run.id, [v.id for v in versions], max_sources=args.max_sources
            )
            print(f"fetched:    {result['fetched']}  failed: {result['failed']}")
            print(f"status:     {result['status']}")
            print(f"report:     {result['report_path']}")
            if result.get("brief_path"):
                print(f"brief:      {result['brief_path']}")
            return 0 if result["status"] == RunStatus.COMPLETED.value else 1
        sources = [(p, None, "auto") for p in args.source]
        if sources:
            result = supervisor.run_vertical_slice(run_id=run.id, sources=sources)
            status = result["status"]
            print(f"run_id: {result['run_id']}")
            print(f"status: {status}")
            # The slice returns no report path when nothing could be loaded; printing
            # "(none)" beats a KeyError that hides the run status it just printed.
            print(f"report: {result.get('report_path', '(none)')}")
            if result.get("brief_path"):
                print(f"brief: {result['brief_path']}")
            # A load failure must not look like success to a shell script.
            return 0 if status == RunStatus.COMPLETED.value else 1
    return 0


def _cmd_table_candidates(args: argparse.Namespace) -> int:
    from pathlib import Path
    from research_os.reporting.table_candidates import find_table_candidates

    try:
        result = find_table_candidates(Path(args.manifest))
    except (OSError, ValueError, TypeError, RuntimeError) as exc:
        print(f"table-candidates: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0


def _cmd_evidence_candidates(args: argparse.Namespace) -> int:
    from pathlib import Path

    from sqlalchemy import create_engine
    from sqlalchemy.exc import SQLAlchemyError
    from sqlalchemy.orm import Session

    from research_os.reporting.evidence_candidates import find_evidence_candidates
    from research_os.reporting.memo import collect_run_graph
    from research_os.storage.database import get_engine

    explicit = Path(args.db).resolve() if args.db else None
    if explicit is not None and not explicit.is_file():
        print("evidence-candidates: database path does not exist", file=sys.stderr)
        return 2
    engine = (create_engine(f"sqlite:///{explicit.as_uri()}?mode=ro&uri=true")
              if explicit is not None else get_engine())
    try:
        with Session(engine) as session:
            graph = collect_run_graph(session, args.run_id)
            if graph is None:
                print(f"run {args.run_id} not found", file=sys.stderr)
                return 1
            result = find_evidence_candidates(graph, limit=args.limit)
    except (OSError, SQLAlchemyError, ValueError) as exc:
        print(f"evidence-candidates: {exc}", file=sys.stderr)
        return 2
    finally:
        if explicit is not None:
            engine.dispose()
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0


def _cmd_discover(args: argparse.Namespace) -> int:
    """Run Phase-2 source discovery and print a summary (plan §14).

    ``--fixture DIR`` replays recorded candidates instead of hitting live APIs,
    which keeps demos and regression runs reproducible.
    """
    if not args.fixture and not args.query and query_language_hint(args.question):
        print(
            "the question has no searchable ASCII key terms (Chinese is not tokenized here); "
            "pass --query 'english keywords' to search.",
            file=sys.stderr,
        )
        return 2
    init_db()
    providers = build_providers(["fixture"], fixture_dir=args.fixture) if args.fixture else None
    with session_scope() as session:
        supervisor = Supervisor(session, providers=providers)
        run = supervisor.create_run(question_text=args.question, domain=args.domain)
        result = supervisor.run_source_discovery(
            run.id,
            limit=args.limit,
            max_queries=args.max_queries,
            fixture_dir=args.fixture,
            max_candidates=args.max_candidates,
            queries=args.query or None,
        )
        print(f"run_id:     {result['run_id']}")
        print(f"queries:    {' | '.join(result['queries'])}")
        print(f"candidates: {result['candidates']}")
        if result["stopped_by_candidate_cap"]:
            print(
                f"candidate cap reached: kept {result['candidates']} (cap {result['candidate_cap']})",
                file=sys.stderr,
            )
        print(f"works:      {result['works']}")
        print(f"verified:   {result['verified']}  unverified: {result['unverified']}")
        for error in result["errors"]:
            print(f"provider error: {error}", file=sys.stderr)
        if result["candidates"] == 0:
            print("no candidates discovered; run marked FAILED", file=sys.stderr)
            return 1
    return 0


def _cmd_sources(args: argparse.Namespace) -> int:
    """List discovered works and their versions with verification state."""
    init_db()
    with session_scope() as session:
        run = SqlRunRepository(session).get(args.run_id)
        if run is None:
            print(f"run {args.run_id} not found", file=sys.stderr)
            return 1
        versions = SqlSourceVersionRepository(session).list_by_run(args.run_id)
        if not versions:
            print("no sources discovered for this run", file=sys.stderr)
            return 1

        works = SqlWorkRepository(session)
        grouped: dict[str, list] = {}
        for version in versions:
            grouped.setdefault(version.work_id, []).append(version)

        for work_id, group in grouped.items():
            work = works.get(work_id)
            title = work.canonical_title if work else work_id
            print(f"{title}  ({len(group)} version(s))")
            for version in group:
                marker = "verified" if version.verified else "UNVERIFIED"
                identifier = version.doi or version.arxiv_id or "-"
                tier = version.source_tier.value if version.source_tier else "UNKNOWN"
                venue = f" · {version.venue}" if version.venue else ""
                year = f" · {version.year}" if version.year else ""
                print(f"  [{marker}] {tier} · {identifier}{year}{venue}")
                for note in version.verification_notes:
                    print(f"      note: {note}")
    return 0


def _cmd_status(args: argparse.Namespace) -> int:
    """Show run status, phase, and any warnings."""
    init_db()
    with session_scope() as session:
        run = SqlRunRepository(session).get(args.run_id)
        if run is None:
            print(f"run {args.run_id} not found", file=sys.stderr)
            return 1
        print(f"run_id: {run.id}")
        print(f"status: {run.status.value}")
        print(f"phase:  {run.current_phase}")
        for w in run.warnings:
            print(f"warning: {w}")
    return 0


def _cmd_claims(args: argparse.Namespace) -> int:
    """List the claims of one run with status and confidence.

    Scoped to ``run_id`` on purpose: a global listing would mix one run's
    conclusions into another run's audit trail (plan §28).
    """
    init_db()
    with session_scope() as session:
        claims = SqlClaimRepository(session).list_by_run(args.run_id)
        if not claims:
            print("no claims", file=sys.stderr)
            return 1
        for c in claims:
            scope = c.scope or "undetermined"
            print(f"{c.id}\t[{c.status.value}/{c.confidence_label.value}]\t{scope}\t{c.text}")
    return 0


def _cmd_report(args: argparse.Namespace) -> int:
    """Print the Markdown research memo for a run."""
    init_db()
    with session_scope() as session:
        memo = build_memo_from_run(session, args.run_id)
        if memo is None:
            print(f"run {args.run_id} not found", file=sys.stderr)
            return 1
        print(memo)
    return 0


def _cmd_brief(args: argparse.Namespace) -> int:
    """Print or write a bounded Phase 6 briefing memo for one run.

    The briefing is derived from the same persisted graph as `report`; it is not
    a second copy of the state. `--task` is optional and supplies declared
    critical facts and scope issues, not extra evidence.
    """
    from pathlib import Path

    from research_os.benchmark.tasks import load_task
    from research_os.reporting.memo import collect_run_graph

    if args.table_screenshots and (not args.out or args.json or args.task):
        print("--table-screenshots requires --out (Markdown) and excludes --json and --task", file=sys.stderr)
        return 2
    reviewed_table_candidates = getattr(args, "reviewed_table_candidates", None)
    condition_boundaries = getattr(args, "condition_boundaries", False)
    if condition_boundaries and (args.json or args.table_screenshots):
        print("--condition-boundaries is for the ordinary Markdown briefing", file=sys.stderr)
        return 2
    if reviewed_table_candidates and (args.json or args.table_screenshots):
        print("--reviewed-table-candidates is for the ordinary Markdown briefing", file=sys.stderr)
        return 2
    if args.table_cell and not args.table_screenshots:
        print("--table-cell requires --table-screenshots", file=sys.stderr)
        return 2

    db_url = None
    if args.db:
        db_url = args.db if "://" in args.db else "sqlite:///" + str(Path(args.db).resolve())
    init_db(url=db_url) if db_url else init_db()
    task = load_task(args.task) if args.task else None
    with session_scope() as session:
        if args.table_screenshots:
            from research_os.reporting.visual_tables import build_visual_brief

            graph = collect_run_graph(session, args.run_id)
            if graph is None:
                print(f"run {args.run_id} not found", file=sys.stderr)
                return 1
            try:
                text = build_visual_brief(
                    graph, Path(args.table_screenshots), Path(args.out), args.table_cell
                )
            except (ValueError, KeyError, TypeError, OSError) as exc:
                print(f"cannot build table screenshot briefing: {exc}", file=sys.stderr)
                return 2
        else:
            briefing = build_briefing_from_run(session, args.run_id, task=task)
            if briefing is None:
                print(f"run {args.run_id} not found", file=sys.stderr)
                return 1
            graph = None if args.json else collect_run_graph(session, args.run_id)
            text = (
                json.dumps(briefing.to_dict(), ensure_ascii=False, indent=2)
                if args.json
                else render_briefing(briefing, graph=graph)
            )
            if reviewed_table_candidates:
                from research_os.reporting.table_candidates import render_run_table_candidates

                if graph is None:
                    print(f"run {args.run_id} not found", file=sys.stderr)
                    return 1
                try:
                    appendix = render_run_table_candidates(
                        graph, Path(reviewed_table_candidates), Path(args.out) if args.out else None
                    )
                except (ValueError, KeyError, TypeError, OSError) as exc:
                    print(f"cannot append reviewed table candidates: {exc}", file=sys.stderr)
                    return 2
                text = text.rstrip() + "\n\n" + appendix
            if condition_boundaries:
                from research_os.reporting.condition_boundaries import render_condition_boundaries

                if graph is None:
                    print(f"run {args.run_id} not found", file=sys.stderr)
                    return 1
                try:
                    text = text.rstrip() + "\n\n" + render_condition_boundaries(graph)
                except (ValueError, OSError) as exc:
                    print(f"cannot append condition boundary candidates: {exc}", file=sys.stderr)
                    return 2
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(text, encoding="utf-8")
        print(f"briefing: {out_path}")
    else:
        print(text)
    return 0


def _cmd_inspect_claim(args: argparse.Namespace) -> int:
    """Print the trace chain claim -> evidence -> source version -> location."""
    init_db()
    with session_scope() as session:
        info = inspect_claim(session, args.run_id, args.claim_id)
        if info is None:
            print("claim not found in this run", file=sys.stderr)
            return 1
        print(json.dumps(info, ensure_ascii=False, indent=2))
    return 0


def _cmd_inspect_conclusion(args: argparse.Namespace) -> int:
    """Print conclusion sentence -> claim -> evidence -> source location."""
    from pathlib import Path

    if args.db:
        db_url = args.db if "://" in args.db else "sqlite:///" + str(Path(args.db).resolve())
        init_db(url=db_url)
    else:
        init_db()
    with session_scope() as session:
        info = inspect_conclusion(session, args.run_id)
        if info is None:
            print(f"run {args.run_id} not found", file=sys.stderr)
            return 1
        print(json.dumps(info, ensure_ascii=False, indent=2))
    return 0


def _cmd_prune_html(args: argparse.Namespace) -> int:
    """Delete old HTML previews, newest `--keep` retained.

    Explicit by design: previews are re-downloadable, but deleting them is not
    reversible, so nothing prunes automatically during a run.
    """
    removed = prune_html_cache(args.cache_dir or DEFAULT_HTML_CACHE, keep=args.keep)
    print(f"prune-html: removed {len(removed)} file(s)")
    return 0


def _cmd_falsify(args: argparse.Namespace) -> int:
    """Phase 7: search for counter-evidence to supported claims.

    Read-only with respect to run state: the run's status and phase are not
    changed, and no claim is re-labelled. The printed `leads` count is a count of
    keyword matches, not of refutations.
    """
    init_db()
    providers = build_providers(["fixture"], fixture_dir=args.fixture) if args.fixture else None
    with session_scope() as session:
        try:
            result = Supervisor(session, providers=providers).run_falsification(
                args.run_id, max_claims=args.max_claims, fixture_dir=args.fixture
            )
        except KeyError:
            print(f"run {args.run_id} not found", file=sys.stderr)
            return 1
    print(f"run_id:   {result['run_id']}")
    print(f"claims:   {result['claims_considered']}")
    print(f"attempts: {result['attempts']}")
    print(f"searches: {result['searches']}")
    print(f"leads:    {result['leads']}")
    return 0


def _cmd_corpus(args: argparse.Namespace) -> int:
    """Check every benchmark source: present, readable, sha256 matches.

    The corpus is third-party PDFs/HTML (~406 MB) and stays out of git, so a
    fresh clone cannot run `bench` until `data/` is copied in. This command is
    the answer to "is my copy usable?": one row per task, one line per unusable
    source, and `--strict` for scripts.
    """
    from pathlib import Path

    from research_os.benchmark.tasks import REPO_ROOT, corpus_issues, load_tasks

    task_dir = Path(args.tasks)
    tasks = load_tasks(task_dir)
    if args.task:
        wanted = set(args.task)
        tasks = [task for task in tasks if task.id in wanted]
        missing = sorted(wanted - {task.id for task in tasks})
        if missing:
            print(f"unknown benchmark task id(s): {missing}", file=sys.stderr)
            return 1

    rows = []
    for task in tasks:
        issues = {issue.source_key: issue for issue in corpus_issues(task, root=REPO_ROOT)}
        for spec in task.sources:
            issue = issues.get(spec.key)
            rows.append(
                {
                    "task": task.id,
                    "source_key": spec.key,
                    "path": str(spec.resolved(REPO_ROOT)),
                    "status": issue.reason if issue else "ok",
                    "arxiv_id": spec.arxiv_id,
                    "sha256": spec.sha256,
                }
            )

    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    else:
        print(f"{'task':<14} {'sources':>8}  issues")
        for task in tasks:
            task_rows = [row for row in rows if row["task"] == task.id]
            ok = sum(1 for row in task_rows if row["status"] == "ok")
            print(f"{task.id:<14} {ok:>3}/{len(task_rows):<3}  {len(task_rows) - ok or '-'}")
        bad = [row for row in rows if row["status"] != "ok"]
        files = {row["path"] for row in rows}
        print(
            f"\ncorpus: {len(tasks)} task(s), {len(rows)} source reference(s) "
            f"over {len(files)} file(s), {len(rows) - len(bad)} ok, {len(bad)} unusable"
        )
        for row in bad:
            print(f"  {row['task']}/{row['source_key']}: {row['status']}  {row['path']}")

    if args.strict and any(row["status"] != "ok" for row in rows):
        return 1
    return 0


def _cmd_bench(args: argparse.Namespace) -> int:
    """Run P8 benchmark tasks in local mode and write scorecards."""
    from pathlib import Path

    from research_os.benchmark.metrics import MetricStatus
    from research_os.benchmark.runner import run_benchmark, select_tasks, write_scorecards

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    if args.db:
        db_url = args.db if "://" in args.db else "sqlite:///" + str(Path(args.db).resolve())
    else:
        db_url = "sqlite:///" + str((out_dir / "bench.db").resolve())
    init_db(url=db_url)
    tasks = select_tasks(args.tasks, args.task or None)
    describer = build_describer(settings)
    results = run_benchmark(
        session_scope,
        tasks,
        reports_dir=out_dir / "memos",
        controls=args.controls,
        method_describer=describer,
        model=settings.llm_model,
    )
    json_path, markdown_path = write_scorecards(results, out_dir)
    for result in results:
        variant = result.scorecard.variant if result.scorecard else "-"
        print(f"task: {result.task.id}")
        print(f"variant: {variant}")
        print(f"status: {result.status.value}")
    print(f"scorecard: {markdown_path}")
    print(f"scorecard_json: {json_path}")
    return 0 if all(result.status == MetricStatus.MEASURED for result in results) else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="research-os", description="ResearchOS research pipeline")
    sub = parser.add_subparsers(dest="command", required=True)

    p_run = sub.add_parser("run", help="run local sources, or the live discovery chain")
    p_run.add_argument("--question", required=True)
    p_run.add_argument("--domain", default=None)
    p_run.add_argument("--source", action="append", default=[], help="local source path (repeatable)")
    p_run.add_argument(
        "--query",
        action="append",
        default=[],
        help="explicit provider query (repeatable); needed for a Chinese-only question",
    )
    p_run.add_argument(
        "--live",
        action="store_true",
        help="discover, verify, fetch and read; needs network and search providers",
    )
    p_run.add_argument(
        "--max-sources",
        type=_non_negative_int,
        default=None,
        help="cap on sources read; 0 reads none (default: settings.max_sources_deep_read)",
    )
    p_run.add_argument(
        "--max-candidates",
        type=_non_negative_int,
        default=None,
        help="cap on candidates retained during --live discovery (default: run budget)",
    )
    p_run.set_defaults(func=_cmd_run)

    p_status = sub.add_parser("status", help="show run status")
    p_status.add_argument("run_id")
    p_status.set_defaults(func=_cmd_status)

    p_discover = sub.add_parser("discover", help="run Phase-2 source discovery")
    p_discover.add_argument("--question", required=True)
    p_discover.add_argument("--domain", default=None)
    p_discover.add_argument("--limit", type=int, default=15, help="results per provider per query")
    p_discover.add_argument(
        "--max-candidates",
        type=_non_negative_int,
        default=None,
        help="cap on total candidates retained, across providers and queries (default: run budget)",
    )
    p_discover.add_argument("--max-queries", type=int, default=2)
    p_discover.add_argument(
        "--query",
        action="append",
        default=[],
        help="explicit provider query (repeatable); needed for a Chinese-only question",
    )
    p_discover.add_argument("--fixture", default=None, help="replay local candidate JSON instead of live APIs")
    p_discover.set_defaults(func=_cmd_discover)

    p_sources = sub.add_parser("sources", help="list discovered works and versions")
    p_sources.add_argument("run_id")
    p_sources.set_defaults(func=_cmd_sources)

    p_claims = sub.add_parser("claims", help="list claims")
    p_claims.add_argument("run_id")
    p_claims.set_defaults(func=_cmd_claims)

    p_report = sub.add_parser("report", help="print the Markdown research memo")
    p_report.add_argument("run_id")
    p_report.set_defaults(func=_cmd_report)

    p_brief = sub.add_parser("brief", help="print a bounded Phase 6 briefing memo")
    p_brief.add_argument("run_id")
    p_brief.add_argument("--task", default=None, help="benchmark task JSON (critical facts / scope issues)")
    p_brief.add_argument("--db", default=None, help="database URL or path (default: configured database)")
    p_brief.add_argument("--out", default=None, help="write the memo to this path instead of stdout")
    p_brief.add_argument("--json", action="store_true", help="emit the briefing object as JSON")
    p_brief.add_argument("--table-screenshots", metavar="MANIFEST",
                         help="render reviewed original table crops only (requires --out)")
    p_brief.add_argument("--condition-boundaries", action="store_true",
                         help="append review-only results with explicitly stated condition changes")
    p_brief.add_argument("--reviewed-table-candidates", metavar="MANIFEST",
                         help="append review-only pairs from verified original tables in this run")
    p_brief.add_argument("--table-cell", action="append", default=[],
                         metavar="CARD:METHOD:DATASET:METRIC[:CONDITION]",
                         help="verify only this reviewed cell; repeat for additional cells")
    p_brief.set_defaults(func=_cmd_brief)

    p_table_candidates = sub.add_parser("table-candidates", help="pair reviewed PDF tables for review")
    p_table_candidates.add_argument("manifest", help="reviewed visual-table evidence JSON")
    p_table_candidates.set_defaults(func=_cmd_table_candidates)

    p_evidence = sub.add_parser("evidence-candidates", help="rank original passages for disagreement review")
    p_evidence.add_argument("run_id")
    p_evidence.add_argument("--db", help="database path (default: configured database)")
    p_evidence.add_argument("--limit", default=20, type=int, help="maximum pairs to return")
    p_evidence.set_defaults(func=_cmd_evidence_candidates)

    p_inspect = sub.add_parser("inspect-claim", help="show the trace chain for one claim")
    p_inspect.add_argument("run_id")
    p_inspect.add_argument("claim_id")
    p_inspect.set_defaults(func=_cmd_inspect_claim)

    p_conclusion = sub.add_parser(
        "inspect-conclusion", help="show conclusion -> claim -> evidence trace"
    )
    p_conclusion.add_argument("run_id")
    p_conclusion.add_argument("--db", default=None, help="database URL or path (default: configured database)")
    p_conclusion.set_defaults(func=_cmd_inspect_conclusion)

    p_prune = sub.add_parser("prune-html", help="delete old HTML previews, keeping the newest")
    p_prune.add_argument("--keep", type=int, default=50, help="how many previews to keep (default 50)")
    p_prune.add_argument("--cache-dir", default=None, help="preview directory (default data/html)")
    p_prune.set_defaults(func=_cmd_prune_html)

    p_falsify = sub.add_parser("falsify", help="search for counter-evidence (Phase 7)")
    p_falsify.add_argument("run_id")
    p_falsify.add_argument("--max-claims", type=int, default=3, help="claims to counter-search (default 3)")
    p_falsify.add_argument("--fixture", default=None, help="replay local candidate JSON instead of live APIs")
    p_falsify.set_defaults(func=_cmd_falsify)

    p_corpus = sub.add_parser("corpus", help="check benchmark corpus files and hashes")
    p_corpus.add_argument("--tasks", default="benchmarks/tasks", help="task directory")
    p_corpus.add_argument("--task", "--task-id", dest="task", action="append", default=[], help="only these task ids (repeatable)")
    p_corpus.add_argument("--strict", action="store_true", help="exit 1 when any source is unusable")
    p_corpus.add_argument("--json", action="store_true", help="emit one row per source as JSON")
    p_corpus.set_defaults(func=_cmd_corpus)

    p_bench = sub.add_parser("bench", help="run P8 benchmark tasks and write scorecards")
    p_bench.add_argument("--tasks", default="benchmarks/tasks", help="task directory")
    p_bench.add_argument("--out", default="reports/bench", help="scorecard and memo directory")
    p_bench.add_argument("--task", "--task-id", dest="task", action="append", default=[], help="only these task ids (repeatable)")
    p_bench.add_argument("--controls", action="store_true", help="also score the extractive controls")
    p_bench.add_argument("--db", default=None, help="database URL or path (default: <out>/bench.db)")
    p_bench.set_defaults(func=_cmd_bench)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())

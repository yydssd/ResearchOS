"""Supervisor: run state machine, budget ownership, Week-1 vertical slice.

The supervisor owns budget enforcement (plan §26); individual components may
not override global limits. Failures are surfaced and persisted as events
(plan §25) — never silently swallowed.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING, Any

import httpx
from sqlalchemy.orm import Session

from research_os.config import settings
from research_os.documents.chunks import chunk_pages
from research_os.documents.html import html_to_pages
from research_os.documents.loader import (
    DocumentLoadError,
    full_text_link,
    load_document,
    load_pdf,
    make_source_version,
)
from research_os.domain.enums import (
    ClaimStatus,
    EventType,
    EvidenceRelation,
    EvidenceType,
    FailureType,
    FalsificationVerdict,
    RunStatus,
    TaskStatus,
    TaskType,
)
from research_os.domain.models import (
    FalsificationAttempt,
    ResearchBudget,
    ResearchEvent,
    ResearchQuestion,
    ResearchRun,
    ResearchWork,
    SourceVersion,
    new_id,
)
if TYPE_CHECKING:  # pragma: no cover - typing only
    from research_os.benchmark.tasks import BenchmarkTask

from research_os.orchestration.tasks import complete_task, create_task
from research_os.reporting.briefing import build_briefing_from_run, render_briefing
from research_os.reporting.memo import (
    build_memo_from_run,
    collect_run_graph,
    record_conclusion_basis,
)
from research_os.research.claim_builder import (
    ClaimBuilder,
    HeuristicClaimBuilder,
    looks_like_table_dump,
)
from research_os.research.contradiction import ContradictionAssessor, HeuristicContradictionAssessor
from research_os.research.evidence_extractor import (
    EvidenceExtractor,
    HeuristicEvidenceExtractor,
    has_location,
)
from research_os.research.method_description import validate_description
from research_os.research.methods import MethodExtractor, extract_methods
from research_os.research.quantitative import HeuristicQuantitativeExtractor, QuantitativeExtractor
from research_os.research.table_evidence import extract_table_evidence, table_facts
from research_os.sources.counter_query import (
    NEGATIVE_PHRASES,
    clean_subject,
    counter_queries,
    identity_parts,
)
from research_os.sources.discovery import collect_candidates, dedupe_candidates
from research_os.sources.fetch import (
    DEFAULT_CACHE,
    DEFAULT_HTML_CACHE,
    PdfFetchError,
    fetch_html,
    fetch_pdf,
    pdf_url_for,
)
from research_os.sources.normalize import normalize_title
from research_os.sources.providers import ProviderError, SearchProvider, build_providers
from research_os.sources.query import build_queries
from research_os.sources.resolver import resolve_candidates
from research_os.storage.repositories import (
    CrossRunPairError,
    SqlChunkRepository,
    SqlClaimEvidenceRelationRepository,
    SqlClaimRepository,
    SqlContradictionRepository,
    SqlEventRepository,
    SqlEvidenceRepository,
    SqlFalsificationAttemptRepository,
    SqlMethodProfileRepository,
    SqlQuestionRepository,
    SqlQuantitativeEvidenceRepository,
    SqlRunRepository,
    SqlSourceCandidateRepository,
    SqlSourceVersionRepository,
    SqlWorkRepository,
)

DEFAULT_REPORTS_DIR = Path(__file__).resolve().parent.parent.parent.parent / "reports"


def _unlocatable_claims(assessments, relations) -> list[str]:
    """Assessed claims with no SUPPORTS relation.

    Same definition the memo uses: without supporting evidence a claim renders as
    "no locatable evidence", so the event and the prose cannot disagree.
    """
    involved = {cid for item in assessments for cid in (item.claim_a_id, item.claim_b_id)}
    # `==` rather than `is`: the enum is a StrEnum, and an upstream row that
    # carries the bare string "SUPPORTS" must not be silently treated as
    # unsupported. The memo compares the same way.
    supported = {
        relation.claim_id
        for relation in relations
        if relation.relation == EvidenceRelation.SUPPORTS
    }
    return sorted(cid for cid in involved if cid not in supported)


def _deep_read_order(versions: list[SourceVersion]) -> list[SourceVersion]:
    """Which sources get read first (ADR-038).

    Readable first: an official-publication version usually carries a DOI and no
    PDF route, so tier order alone spends the whole cap on sources that cannot be
    read (measured: 3 of 3 failed that way). The tie-break is the paper's own
    identifier, not the row id: row ids are minted per run, so sorting on them
    made two runs over the same candidates pick different papers (measured: two
    runs, two different arXiv ids). `id` stays as the last key so a single run
    stays deterministic when two rows describe the same paper.
    """

    def key(version: SourceVersion):
        return (
            0 if pdf_url_for(version) else 1,
            version.source_tier.value if version.source_tier else "zz",
            version.year or 0,
            # Newest version first within one paper: two versions of the same
            # work share every earlier key component, so without this the
            # tie-break fell through to row id and could read v1 over v3.
            -(int(version.version) if (version.version or "").isdigit() else 0),
            version.arxiv_id or version.doi or version.url or "",
            version.id,
        )

    return sorted(versions, key=key)


def _first_per_work(versions: list[SourceVersion]) -> list[SourceVersion]:
    """Keep the first (highest-priority) version of each work."""
    seen: set[str] = set()
    kept: list[SourceVersion] = []
    for version in versions:
        if version.work_id in seen:
            continue
        seen.add(version.work_id)
        kept.append(version)
    return kept


_NUMERIC_VALUE = re.compile(r"\d+(?:\.\d+)?\s*(?:dB|%)", re.IGNORECASE)
_TABLE_FRAGMENT = re.compile(r"(?:Rows|Cols)\s*=|^\s*Method\b", re.IGNORECASE)


def _source_identity(item: Any) -> str:
    """Work identity, deliberately version-free: doi > arxiv base > title|year.

    This answers "is this the paper the claim came from", where any version of
    the same paper counts as the paper. Version identity (for provenance) lives
    in `resolver._version_key` and must not be reused here.
    """
    doi = (getattr(item, "doi", None) or "").strip().lower()
    if doi:
        return f"doi:{doi}"
    arxiv_id = (getattr(item, "arxiv_id", None) or "").strip().lower()
    if arxiv_id:
        return f"arxiv:{arxiv_id}"
    return f"title:{normalize_title(getattr(item, 'title', '') or '')}|{getattr(item, 'year', None) or ''}"


def _falsification_targets(claims: list[Any], max_claims: int) -> list[Any]:
    """Claims worth a counter-search (plan §2.3).

    `SUPPORTED` only: a claim already marked unsupported needs no refutation.
    The numeric threshold drops prose claims that cannot be checked against a
    paper's table; the table-fragment guard drops the LaTeX rows that
    `order by id limit 3` actually selected in run_4b2bd0da29b4
    (`Method EPLL TNRD …`, `Rows = 1 Rows = 2 …`) — `claim_type` has no
    dimension that separates them.
    """
    picked = [
        claim
        for claim in claims
        if claim.status == ClaimStatus.SUPPORTED
        and (claim.identity_key or "").strip()
        and _NUMERIC_VALUE.search(claim.text)
        and not _TABLE_FRAGMENT.search(claim.text)
    ]
    return sorted(picked, key=lambda claim: claim.id)[:max_claims]


def _subject_override(
    claim: Any, versions_by_id: dict[str, Any], profiles_by_version: dict[str, str | None]
) -> tuple[str | None, Any]:
    """Level 1 of the fallback (plan §2.2), plus the source version it points at.

    `self@<source_version_id>` carries the id in the subject slot. On the
    acceptance run `method_profiles.name` is NULL, so this returns no override
    and `counter_queries` falls through to the claim's own wording; the version
    is returned so the title can still serve as the last resort.
    """
    parts = identity_parts(claim.identity_key)
    subject = (parts[0] if parts else "").strip()
    if not subject.startswith("self@"):
        return None, None
    source_version_id = subject.split("@", 1)[1]
    return clean_subject(profiles_by_version.get(source_version_id)), versions_by_id.get(source_version_id)


def _lead_of(candidate: Any) -> dict[str, Any] | None:
    """A keyword match, recorded verbatim so a person can check it."""
    title = (candidate.title or "").lower()
    abstract = (candidate.abstract or "").lower()
    matched: list[str] = []
    basis: list[str] = []
    for phrase in NEGATIVE_PHRASES:
        if phrase in title:
            matched.append(phrase)
            basis.append("title")
        if phrase in abstract:
            matched.append(phrase)
            basis.append("abstract")
    if not matched:
        return None
    return {
        "title": candidate.title,
        "url": candidate.url,
        "matched": matched,
        "basis": "+".join(sorted(set(basis))),
    }


def _provider_error_kind(error: str | None) -> str:
    """Classify a provider failure so a run can stop spending on a dead key.

    A 402 (no balance) or 401 (bad key) will fail identically for every
    remaining paper. Retrying them one paper at a time is how a five-task
    benchmark turned into a 417-second run that produced no L3 at all, so the
    kind — not the vendor's prose — decides whether to break the loop.
    """
    text = (error or "").lower()
    if "402" in text or "insufficient" in text or "balance" in text or "quota" in text:
        return "billing"
    if "401" in text or "unauthorized" in text or "invalid api key" in text:
        return "auth"
    if "429" in text or "rate limit" in text:
        return "rate_limit"
    if "timeout" in text or "timed out" in text:
        return "timeout"
    return "other"


class Supervisor:
    def __init__(
        self,
        session: Session,
        evidence_extractor: EvidenceExtractor | None = None,
        claim_builder: ClaimBuilder | None = None,
        providers: list[SearchProvider] | None = None,
        quantitative_extractor: QuantitativeExtractor | None = None,
        contradiction_assessor: ContradictionAssessor | None = None,
        method_extractor: MethodExtractor | None = None,
        method_describer: "MethodDescriber | None" = None,
    ) -> None:
        self._session = session
        self._extractor = evidence_extractor or HeuristicEvidenceExtractor()
        self._builder = claim_builder or HeuristicClaimBuilder()
        self._quantitative = quantitative_extractor or HeuristicQuantitativeExtractor()
        self._assessor = contradiction_assessor or HeuristicContradictionAssessor()
        # Method acquisition is deterministic (design §6); the L3 describer that
        # is not deterministic arrives in S3 as a separate, optional component.
        self._methods = method_extractor
        self._describer = method_describer
        # Injected for tests/offline runs; otherwise resolved from settings at
        # call time so configuration changes are picked up without re-import.
        self._providers = providers

    # -- state & events -----------------------------------------------------

    def _log(
        self,
        run_id: str,
        event_type: EventType,
        message: str = "",
        payload: dict[str, Any] | None = None,
        failure_type: FailureType | None = None,
    ) -> None:
        SqlEventRepository(self._session).create(
            ResearchEvent(run_id=run_id, event_type=event_type, message=message, payload=payload or {}, failure_type=failure_type)
        )

    def _transition(self, run: ResearchRun, status: RunStatus, phase: str) -> None:
        run.status = status
        run.current_phase = phase
        SqlRunRepository(self._session).update(run)
        self._log(run.id, EventType.RUN_STATE_CHANGED, f"run -> {status.value}", {"phase": phase})

    def _budget(self, run: ResearchRun) -> ResearchBudget:
        return run.budget

    def _check_budget(self, run: ResearchRun) -> None:
        if self._budget(run).exceeded():
            self._log(run.id, EventType.BUDGET_EXCEEDED, "global budget exceeded", failure_type=FailureType.BUDGET_EXCEEDED)
            run.warnings.append("global budget exceeded")
            SqlRunRepository(self._session).update(run)

    def _llm_budget_exhausted(self, run: ResearchRun) -> bool:
        """Check only: the caller adds after the call returns (design §7.3).

        `>=` rather than `>` so a budget of 0 means zero calls, and so 80 means 80.
        Adding first and checking after is how 81-call runs happen.
        """
        budget = self._budget(run)
        return budget.llm_calls >= budget.max_llm_calls or budget.cost_usd >= budget.max_cost_usd

    def _spend_llm(
        self,
        run: ResearchRun,
        cost_usd: float | None,
        *,
        prompt_tokens: int | None = None,
        completion_tokens: int | None = None,
    ) -> None:
        """Count the call, and the cost / tokens when the provider reported them.

        A missing cost or token count stays missing: inventing a number would
        make the ceiling depend on a guess. A None token count leaves the
        existing counter untouched - it neither clears it nor writes 0.
        """
        run.budget.llm_calls += 1
        if cost_usd is not None:
            run.budget.cost_usd = round(run.budget.cost_usd + cost_usd, 6)
            run.budget.cost_price_configured = True
        if prompt_tokens is not None:
            current = run.budget.llm_input_tokens
            run.budget.llm_input_tokens = prompt_tokens if current is None else current + prompt_tokens
        if completion_tokens is not None:
            current = run.budget.llm_output_tokens
            run.budget.llm_output_tokens = completion_tokens if current is None else current + completion_tokens
        both_reported = prompt_tokens is not None and completion_tokens is not None
        if both_reported:
            # None -> True; True stays True. Once False, the gap is sticky: a
            # later complete call must not erase the known missing usage.
            if run.budget.llm_token_usage_complete is None:
                run.budget.llm_token_usage_complete = True
        else:
            run.budget.llm_token_usage_complete = False
        SqlRunRepository(self._session).update(run)

    # -- public API ---------------------------------------------------------

    def create_run(self, question_text: str, domain: str | None = None) -> ResearchRun:
        question = ResearchQuestion(question=question_text, domain=domain)
        SqlQuestionRepository(self._session).create(question)
        run = ResearchRun(
            question_id=question.id,
            status=RunStatus.CREATED,
            current_phase="created",
            budget=ResearchBudget(
                max_llm_calls=settings.max_llm_calls,
                max_search_calls=settings.max_search_calls,
                max_sources_discovered=settings.max_sources_discovered,
                max_sources_deep_read=settings.max_sources_deep_read,
                max_cost_usd=settings.max_cost_usd,
            ),
        )
        SqlRunRepository(self._session).create(run)
        self._log(run.id, EventType.RUN_CREATED, "run created", {"question": question_text})
        return run

    def get_run(self, run_id: str) -> ResearchRun | None:
        """Fetch lightweight run state (status, phase, warnings, budget)."""
        return SqlRunRepository(self._session).get(run_id)

    def run_source_discovery(
        self,
        run_id: str,
        limit: int = 15,
        max_queries: int = 2,
        fixture_dir: str | None = None,
        max_candidates: int | None = None,
        queries: list[str] | None = None,
    ) -> dict[str, Any]:
        """Phase 2 (plan §14): question -> queries -> providers -> candidates
        -> canonical works + verified versions.

        ``limit`` is a page size per provider per query; ``max_candidates`` is the
        total retained across all calls and defaults to whatever is left of the
        run's `max_sources_discovered` budget. Keeping the two separate is what
        makes "discover at most N" expressible at all.

        The supervisor owns budget accounting (plan §26): every provider call is
        counted here, and a provider failure is persisted as a typed event
        instead of aborting the run.
        """
        run = SqlRunRepository(self._session).get(run_id)
        if run is None:
            raise KeyError(f"run {run_id} not found")
        question = SqlQuestionRepository(self._session).get(run.question_id)
        if question is None:
            raise KeyError(f"question {run.question_id} not found")

        providers = self._providers or build_providers(settings.provider_names, fixture_dir=fixture_dir)
        self._transition(run, RunStatus.RESEARCHING, "discover")
        task = create_task(self._session, run.id, TaskType.DISCOVER_SOURCES, status=TaskStatus.RUNNING)
        provided_queries = [query.strip() for query in (queries or []) if query.strip()]
        queries = provided_queries or build_queries(question.question, max_queries=max_queries)
        remaining_discovered = max(run.budget.max_sources_discovered - run.budget.sources_discovered, 0)
        cap = remaining_discovered if max_candidates is None else min(max(max_candidates, 0), remaining_discovered)

        def before_search(provider_name: str, query: str) -> bool:
            """Count the call and stop the loop once the global budget is spent."""
            if run.budget.exceeded():
                self._log(
                    run.id,
                    EventType.BUDGET_EXCEEDED,
                    "search budget exhausted; discovery stopped",
                    {"provider": provider_name},
                    failure_type=FailureType.BUDGET_EXCEEDED,
                )
                return False
            run.budget.search_calls += 1
            SqlRunRepository(self._session).update(run)
            return True

        def on_error(provider_name: str, exc: ProviderError) -> None:
            self._log(
                run.id,
                EventType.FAILURE,
                f"{provider_name} search failed: {exc}",
                {"provider": provider_name},
                failure_type=exc.failure_type,
            )

        outcome = collect_candidates(
            providers,
            queries,
            limit,
            before_search=before_search,
            on_error=on_error,
            max_candidates=cap,
        )
        # Dedupe is idempotent: `collect_candidates` already applied the same key
        # while enforcing the cap, and this pass keeps callers that build an
        # outcome by hand on one definition of "the same record".
        candidates = dedupe_candidates(outcome.candidates)

        candidate_repo = SqlSourceCandidateRepository(self._session)
        candidate_repo.create_many(candidates, run_id=run.id)

        resolutions = resolve_candidates(candidates)
        work_repo = SqlWorkRepository(self._session)
        version_repo = SqlSourceVersionRepository(self._session)
        verified = 0
        unverified = 0

        for resolution in resolutions:
            work_repo.create(resolution.work)
            for version in resolution.versions:
                version_repo.create(version, run_id=run.id)
            for candidate_id, version_id in resolution.candidate_to_version.items():
                candidate_repo.attach_resolution(candidate_id, resolution.work.id, version_id)

            for version in resolution.versions:
                if version.verified:
                    verified += 1
                    self._log(
                        run.id,
                        EventType.SOURCE_VERIFIED,
                        f"verified: {version.title}",
                        {
                            "source_version_id": version.id,
                            "work_id": resolution.work.id,
                            "tier": version.source_tier.value if version.source_tier else None,
                            "notes": version.verification_notes,
                        },
                    )
                else:
                    unverified += 1
                    self._log(
                        run.id,
                        EventType.FAILURE,
                        f"unverified source: {version.title}: {'; '.join(version.verification_notes)}",
                        {"source_version_id": version.id, "work_id": resolution.work.id},
                        failure_type=(
                            FailureType.SOURCE_IDENTITY_AMBIGUOUS
                            if resolution.ambiguous
                            else FailureType.SOURCE_UNAVAILABLE
                        ),
                    )

        run.budget.sources_discovered += len(candidates)
        SqlRunRepository(self._session).update(run)
        self._log(
            run.id,
            EventType.SOURCE_DISCOVERED,
            f"{len(candidates)} candidates -> {len(resolutions)} works",
            {
                "candidates": len(candidates),
                "works": len(resolutions),
                "verified": verified,
                "unverified": unverified,
                "queries": queries,
                "providers": [p.name for p in providers],
                "errors": outcome.errors,
                "candidate_cap": outcome.candidate_cap,
                "stopped_by_candidate_cap": outcome.stopped_by_candidate_cap,
            },
        )

        if not candidates:
            complete_task(self._session, task, output_ids=[])
            self._transition(run, RunStatus.FAILED, "no candidates discovered")
            self._log(
                run.id,
                EventType.TASK_FAILED,
                "no source candidates discovered",
                failure_type=FailureType.SEARCH_STAGNATION,
            )
        else:
            complete_task(
                self._session,
                task,
                output_ids=[v.id for r in resolutions for v in r.versions],
            )
            run.current_phase = "sources-ready"
            SqlRunRepository(self._session).update(run)

        return {
            "run_id": run.id,
            "queries": queries,
            "candidates": len(candidates),
            "works": len(resolutions),
            "verified": verified,
            "unverified": unverified,
            "resolutions": resolutions,
            "errors": outcome.errors,
            "candidate_cap": outcome.candidate_cap,
            "stopped_by_candidate_cap": outcome.stopped_by_candidate_cap,
        }

    def run_vertical_slice(
        self,
        run_id: str,
        sources: list[tuple[str, str | None, str]],
        reports_dir: Path | None = None,
        task: "BenchmarkTask | None" = None,
    ) -> dict[str, Any]:
        """Week-1 vertical slice (plan §13): local sources -> evidence ->
        claims -> relations -> Markdown memo. No live search."""
        run = SqlRunRepository(self._session).get(run_id)
        if run is None:
            raise KeyError(f"run {run_id} not found")
        question = SqlQuestionRepository(self._session).get(run.question_id)
        assert question is not None

        self._transition(run, RunStatus.RESEARCHING, "load+extract")
        self._check_budget(run)

        # 1) register works + source versions, load documents
        all_chunks: list[Any] = []
        registered: list[tuple] = []
        for path, title, declared_type in sources:
            try:
                pages = load_document(path, declared_type)
            except DocumentLoadError as exc:
                self._log(run.id, EventType.FAILURE, str(exc), {"path": path}, failure_type=exc.failure_type)
                run.warnings.append(f"load failed: {path}: {exc}")
                SqlRunRepository(self._session).update(run)
                continue

            work = ResearchWork(canonical_title=title or Path(path).stem, authors=[])
            SqlWorkRepository(self._session).create(work)
            sv = make_source_version(work.id, path, title or "", verified=True)
            SqlSourceVersionRepository(self._session).create(sv, run_id=run.id)
            registered.append((work, sv))
            all_chunks.extend(chunk_pages(pages, sv.id))

        if not all_chunks:
            self._transition(run, RunStatus.FAILED, "no loadable sources")
            self._log(run.id, EventType.TASK_FAILED, "no sources could be loaded", failure_type=FailureType.SOURCE_UNAVAILABLE)
            return {"run_id": run.id, "status": run.status.value, "memo": ""}

        return self._synthesize(run, question, all_chunks, reports_dir=reports_dir, task=task)

    def _synthesize(
        self,
        run: ResearchRun,
        question: ResearchQuestion,
        chunks: list[Any],
        reports_dir: Path | None = None,
        task: "BenchmarkTask | None" = None,
    ) -> dict[str, Any]:
        """Evidence -> claims -> methods -> contradictions -> memo.

        Shared by the local slice and the deep-read path so the two entries cannot
        drift apart. The body was moved verbatim from `run_vertical_slice`
        (plan 2026-11-16-p2-fulltext-closeout, Task 3c).
        """
        # Chunks are persisted before extraction so every Evidence.chunk_id stays
        # resolvable after the run (plan §15: provenance must survive the process).
        SqlChunkRepository(self._session).create_many(chunks)

        # 2) evidence extraction, gated on locatability (plan §2.2). Table chunks
        # are excluded here: their rows are extracted as row evidence below, and
        # running the sentence extractor over them produced a header+row hybrid
        # claim ("Runtime (ms) | PSNR-Y (dB) FReSH-IR | ...") that no longer
        # belongs to either row.
        extract_task = create_task(self._session, run.id, TaskType.EXTRACT_EVIDENCE, status=TaskStatus.RUNNING)
        text_chunks = [chunk for chunk in chunks if chunk.table_block is None]
        raw_evidence = self._extractor.extract(text_chunks)
        evidence = [ev for ev in raw_evidence if has_location(ev)]
        rejected = len(raw_evidence) - len(evidence)
        if rejected:
            self._log(
                run.id,
                EventType.FAILURE,
                f"{rejected} evidence object(s) rejected: no source location",
                {"rejected": rejected},
                failure_type=FailureType.CITATION_LOCATION_MISSING,
            )
            run.warnings.append(f"CITATION_LOCATION_MISSING: {rejected} evidence object(s) lacked a location")
            SqlRunRepository(self._session).update(run)

        # PDF tables arrive as flattened TEXT. They are kept as evidence, but
        # they are not prose claims and must not feed the quantitative reader:
        # a header such as "PSNR ... σ=25" would otherwise become psnr=25.0.
        quarantined_tables = [
            ev
            for ev in evidence
            if ev.evidence_type == EvidenceType.TEXT and looks_like_table_dump(ev.text)
        ]
        for ev in quarantined_tables:
            ev.evidence_type = EvidenceType.TABLE
        if quarantined_tables:
            self._log(
                run.id,
                EventType.EVIDENCE_EXTRACTED,
                f"{len(quarantined_tables)} flattened table chunk(s) quarantined as table evidence",
                {
                    "table_texts": len(quarantined_tables),
                    "source_version_ids": sorted({ev.source_version_id for ev in quarantined_tables}),
                },
            )

        ev_repo = SqlEvidenceRepository(self._session)
        for ev in evidence:
            ev_repo.create(ev)

        # 2b) table evidence: one row is one evidence object, so the method and
        # every metric in that row stay together. A table flattened into `text`
        # cannot answer "which is faster" — the row/column relation is gone.
        table_bundle = extract_table_evidence(chunks)
        for ev in table_bundle.evidence:
            ev_repo.create(ev)
        evidence.extend(table_bundle.evidence)
        if table_bundle.evidence:
            self._log(
                run.id,
                EventType.EVIDENCE_EXTRACTED,
                f"{len(table_bundle.evidence)} table row(s) extracted",
                {
                    "table_evidence": len(table_bundle.evidence),
                    "tables": sorted({row.table for row in table_bundle.rows}),
                },
            )
        for label in table_bundle.unparsed:
            self._log(
                run.id,
                EventType.FAILURE,
                f"table {label} produced no numeric row",
                {"table": label, "notes": table_bundle.notes.get(label, [])},
                failure_type=FailureType.TABLE_UNPARSEABLE,
            )
            run.warnings.append(f"TABLE_UNPARSEABLE: {label}")
        if table_bundle.unparsed:
            SqlRunRepository(self._session).update(run)
        complete_task(self._session, extract_task, output_ids=[ev.id for ev in evidence])

        # 3) method acquisition (design §6): name, components, setup per source.
        # Runs before the quantitative pass because that pass fills
        # `QuantitativeEvidence.method` with the resolved name (design §10.3).
        method_task = create_task(self._session, run.id, TaskType.EXTRACT_METHOD, status=TaskStatus.RUNNING)
        extraction = (
            self._methods.extract(chunks, domain=question.domain)
            if self._methods is not None
            else extract_methods(chunks, domain=question.domain)
        )
        SqlMethodProfileRepository(self._session).upsert_many(extraction.profiles, run.id)
        for source_version_id, candidates in extraction.ambiguous.items():
            # Logged, not swallowed: "no name because the paper never chooses one"
            # and "no name because nothing matched" are different defects.
            self._log(
                run.id,
                EventType.METHOD_NAME_AMBIGUOUS,
                f"ambiguous method name: {', '.join(candidates)}",
                {"source_version_id": source_version_id, "candidates": list(candidates)},
            )
        for profile in extraction.profiles:
            if profile.aliases:
                self._log(
                    run.id,
                    EventType.METHOD_MULTI_NAME,
                    f"{len(profile.aliases) + 1} method names in one paper",
                    {
                        "source_version_id": profile.source_version_id,
                        "name": profile.name,
                        "aliases": list(profile.aliases),
                    },
                )
        complete_task(
            self._session,
            method_task,
            output_ids=[profile.source_version_id for profile in extraction.profiles],
        )

        # 3c) L3: one description call per paper, through the four defences
        # (design §7.4). The budget is checked before the call and counted after,
        # so a ceiling of N means N calls.
        if self._describer is not None:
            profiles = SqlMethodProfileRepository(self._session).list_by_run(run.id)
            # Resolved in one query, from the versions this run registered. A
            # per-id lookup could come back None and turn "source unknown" into a
            # point with no link that looks exactly like one with no address.
            links = {
                version.id: full_text_link(version)
                for version in SqlSourceVersionRepository(self._session).list_by_run(run.id)
            }
            by_source: dict[str, list] = {}
            for chunk in chunks:
                by_source.setdefault(chunk.source_version_id, []).append(chunk)
            # Set once a billing/auth failure proves the key cannot answer; the
            # remaining papers are logged as skipped instead of hammering it.
            blocked: str | None = None
            for profile in profiles:
                if blocked is not None:
                    self._log(
                        run.id,
                        EventType.FAILURE,
                        f"L3 description skipped: earlier {blocked} error makes the "
                        "provider unusable for the rest of this run",
                        {"source_version_id": profile.source_version_id,
                         "error_kind": blocked},
                        failure_type=FailureType.METHOD_DESCRIPTION_SKIPPED,
                    )
                    continue
                if self._llm_budget_exhausted(run):
                    self._log(
                        run.id,
                        EventType.FAILURE,
                        "L3 description skipped: LLM budget exhausted",
                        {"source_version_id": profile.source_version_id,
                         "llm_calls": run.budget.llm_calls,
                         "max_llm_calls": run.budget.max_llm_calls},
                        failure_type=FailureType.METHOD_DESCRIPTION_SKIPPED,
                    )
                    continue
                attempt = self._describer.describe(by_source.get(profile.source_version_id, []))
                self._spend_llm(
                    run,
                    attempt.cost_usd,
                    prompt_tokens=attempt.prompt_tokens,
                    completion_tokens=attempt.completion_tokens,
                )
                if attempt.response is None:
                    kind = _provider_error_kind(attempt.error)
                    self._log(
                        run.id,
                        EventType.FAILURE,
                        f"L3 description failed: {attempt.error}",
                        {"source_version_id": profile.source_version_id,
                         "error_kind": kind},
                        failure_type=FailureType.METHOD_DESCRIPTION_REJECTED,
                    )
                    if kind in ("billing", "auth"):
                        blocked = kind
                    continue
                outcome = validate_description(attempt.response, by_source.get(profile.source_version_id, []))
                if outcome.reason:
                    self._log(
                        run.id,
                        EventType.FAILURE,
                        f"L3 description partially refused: {outcome.reason}",
                        {"source_version_id": profile.source_version_id,
                         "kept": len(outcome.points),
                         "reason": outcome.reason},
                        failure_type=FailureType(outcome.reason),
                    )
                if outcome.points:
                    link = links.get(profile.source_version_id)
                    # Stamped with the address, not joined later: the URL belongs
                    # to the point once it is written (design §7.4).
                    profile.points = [
                        point.model_copy(update={"source_url": link}) for point in outcome.points
                    ]
                    # The layer is no longer missing for this paper: a validated
                    # point is what "L3 obtained" means (ADR-035).
                    profile.missing_layers = [layer for layer in profile.missing_layers if layer != "L3"]
                    SqlMethodProfileRepository(self._session).upsert(profile, run.id)

        # 4) quantitative evidence (plan §15): structured numbers, separate table
        method_names = {
            profile.source_version_id: profile.name
            for profile in extraction.profiles
            if profile.name
        }
        text_evidence = [ev for ev in evidence if ev.evidence_type != EvidenceType.TABLE]
        facts = self._quantitative.extract(text_evidence, method_names=method_names)
        facts.extend(table_facts(table_bundle.rows, method_names=method_names))
        SqlQuantitativeEvidenceRepository(self._session).create_many(facts)
        self._log(
            run.id,
            EventType.EVIDENCE_EXTRACTED,
            f"{len(evidence)} evidence objects, {len(facts)} quantitative facts",
            {
                "count": len(evidence),
                "quantitative": len(facts),
                "rejected": rejected,
                "table_rows": len(table_bundle.evidence),
            },
        )

        # 4) claim construction + relations. Chunks and quantitative facts are
        # passed in because identity needs block context (task from the section
        # heading) and reported values (P4 spec §4/§6).
        build_task = create_task(self._session, run.id, TaskType.BUILD_CLAIM)
        claims, relations = self._builder.build(evidence, quantitative=facts, chunks=chunks)
        claim_repo = SqlClaimRepository(self._session)
        rel_repo = SqlClaimEvidenceRelationRepository(self._session)
        for claim in claims:
            claim_repo.create(claim, run_id=run.id)
        for rel in relations:
            rel_repo.create(rel)
        complete_task(self._session, build_task, output_ids=[c.id for c in claims])
        self._log(run.id, EventType.CLAIM_BUILT, f"{len(claims)} claims, {len(relations)} relations",
                  {"claims": len(claims), "relations": len(relations)})

        # 4b) pairwise contradiction assessment (plan §17). Claims are read-only
        # here on purpose: P4 owns status and confidence, P5 only relates them.
        assess_task = create_task(self._session, run.id, TaskType.CHECK_CONTRADICTION)
        assessments, stats = self._assessor.assess(claims)
        # Computed before the write because the cross-run branch below empties
        # `assessments`; the run that most needs "evidence is not locatable" is
        # exactly the one whose batch was rejected.
        unlocatable = _unlocatable_claims(assessments, relations)
        dropped = 0
        try:
            replaced = SqlContradictionRepository(self._session).replace_for_run(run.id, assessments)
        except CrossRunPairError as exc:
            # Plan §25 asks for a persisted failure event, not for the run to die.
            # Only the dedicated type is caught: a pydantic ValidationError is also
            # a ValueError, and relabelling one as a cross-run rejection would drop
            # the batch silently instead of surfacing a real schema defect.
            dropped = len(assessments)
            self._log(
                run.id,
                EventType.FAILURE,
                str(exc),
                {
                    "dropped": dropped,
                    "claim_a_id": exc.claim_a_id,
                    "claim_b_id": exc.claim_b_id,
                },
                failure_type=FailureType.CROSS_RUN_PAIR,
            )
            assessments, replaced = [], 0
            run.warnings.append(f"CROSS_RUN_PAIR: {dropped} assessment(s) not written")
            SqlRunRepository(self._session).update(run)
        complete_task(self._session, assess_task, output_ids=[a.claim_a_id for a in assessments])
        if stats.failed_pairs:
            self._log(
                run.id,
                EventType.FAILURE,
                f"contradiction assessor raised on {stats.failed_pairs} of {stats.evaluated} pairs",
                {
                    "failed_pairs": stats.failed_pairs,
                    "evaluated": stats.evaluated,
                    "total_before_cap": stats.total_before_cap,
                    "by_error": stats.failed_by_error,
                    "first_failure": stats.first_failure,
                },
                failure_type=FailureType.CONTRADICTION_UNRESOLVED,
            )
            run.warnings.append(
                f"CONTRADICTION_UNRESOLVED: {stats.failed_pairs} pair(s) failed to judge"
            )
            SqlRunRepository(self._session).update(run)

        if stats.skipped_same_value:
            # A same-value pair means P4's merge gate let a duplicate through.
            # The counter alone answers "how many" but never says which run needs
            # its dedup looked at, so the defect also lands in the failure record.
            self._log(
                run.id,
                EventType.FAILURE,
                f"{stats.skipped_same_value} pair(s) share an identical value",
                {"skipped_same_value": stats.skipped_same_value},
                failure_type=FailureType.CONTRADICTION_UNRESOLVED,
            )
            run.warnings.append(
                f"CONTRADICTION_UNRESOLVED: {stats.skipped_same_value} pair(s) share an identical value"
            )
            SqlRunRepository(self._session).update(run)

        if unlocatable:
            # The memo already prints "no locatable evidence" next to such a claim,
            # but prose is not queryable; the event makes the same gap filterable
            # across runs without reading every memo.
            self._log(
                run.id,
                EventType.FAILURE,
                f"{len(unlocatable)} assessed claims have no locatable evidence",
                {"claim_ids": unlocatable},
                failure_type=FailureType.CITATION_LOCATION_MISSING,
            )
            run.warnings.append(
                f"CITATION_LOCATION_MISSING: {len(unlocatable)} assessed claim(s) have no locatable evidence"
            )
            SqlRunRepository(self._session).update(run)
        self._log(
            run.id,
            EventType.CONTRADICTION_ASSESSED,
            f"{len(assessments)} assessments written from {stats.evaluated} pairs"
            + (f" ({dropped} dropped)" if dropped else "")
            + (f" ({stats.failed_pairs} failed)" if stats.failed_pairs else ""),
            {
                "assessments": len(assessments),
                "total_before_cap": stats.total_before_cap,
                "evaluated": stats.evaluated,
                "judged": stats.judged,
                "failed_pairs": stats.failed_pairs,
                "coverage": round(stats.coverage, 4),
                "emitted": stats.emitted,
                "judgment_rate": round(stats.judgment_rate, 4),
                "skipped_missing_dataset": stats.skipped_missing_dataset,
                "skipped_missing_metric": stats.skipped_missing_metric,
                "skipped_missing_scope": stats.skipped_missing_scope,
                "skipped_aggregate": stats.skipped_aggregate,
                "skipped_self_prefilter": stats.skipped_self_prefilter,
                "skipped_same_value": stats.skipped_same_value,
                "skipped_cap": stats.skipped_cap,
                "by_type": stats.emitted_by_type,
                "replaced": replaced,
                "dropped": dropped,
            },
        )

        # 5) memo
        self._transition(run, RunStatus.SYNTHESIZING, "memo")
        memo = build_memo_from_run(self._session, run.id, task=task) or ""
        out_dir = reports_dir or DEFAULT_REPORTS_DIR
        out_dir.mkdir(parents=True, exist_ok=True)
        report_path = out_dir / f"{run.id}.md"
        report_path.write_text(memo, encoding="utf-8")

        # P4 sidecar: conclusion -> claim basis event, recorded from the
        # persisted graph at closeout. It reads the persisted rows, not the memo
        # file, so the event still lands when the memo write is skipped or fails.
        graph = collect_run_graph(self._session, run.id)
        if graph is not None:
            record_conclusion_basis(self._session, run.id, graph)

        # 6) bounded briefing. `report_path` above is the full claim/evidence
        # ledger; it is intentionally exhaustive. A run should also leave the
        # human-readable report the planner selected, otherwise `research-os run`
        # produces a 1.3M-character audit file and no concise answer.
        brief_path: Path | None = None
        brief = build_briefing_from_run(self._session, run.id)
        if brief is not None:
            brief_path = out_dir / f"{run.id}.brief.md"
            brief_path.write_text(render_briefing(brief, graph=graph), encoding="utf-8")

        self._transition(run, RunStatus.COMPLETED, "completed")
        self._log(
            run.id,
            EventType.RUN_STATE_CHANGED,
            "vertical slice completed",
            {
                "report": str(report_path),
                "brief": str(brief_path) if brief_path else None,
            },
        )
        return {
            "run_id": run.id,
            "status": run.status.value,
            "memo": memo,
            "report_path": str(report_path),
            "brief_path": str(brief_path) if brief_path else None,
        }

    def _preview(self, version: Any, *, repo: Any, run: Any, client: Any = None) -> None:
        """Write arXiv's HTML full text as a preview — never as a read.

        Failures stay silent by design: a paper without an HTML version says
        nothing about its readability, and the PDF fetch right after this is
        where failures are reported. A preview that counted as a read would
        make "1 of 54 read" mean two different things.
        """
        try:
            html = fetch_html(version, DEFAULT_HTML_CACHE, client=client)
            pages = html_to_pages(html.path.read_text(encoding="utf-8", errors="replace"))
        except (PdfFetchError, DocumentLoadError, OSError):
            return
        if not pages:
            return
        text_path = html.path.with_suffix(".txt")
        text_path.write_text(
            "\n\n".join(f"## {p.section}\n{p.text}" if p.section else p.text for p in pages),
            encoding="utf-8",
        )
        version.preview_path = str(text_path)
        repo.update(version)
        self._log(
            run.id,
            EventType.SOURCE_PREVIEWED,
            f"previewed: {version.title}",
            {
                "source_version_id": version.id,
                "url": html.url,
                "chars": sum(len(p.text) for p in pages),
                "blocks": len(pages),
            },
        )
        self._session.commit()

    def run_deep_read(
        self,
        run_id: str,
        source_version_ids: list[str],
        cache_dir: Path | str | None = None,
        client: httpx.Client | None = None,
        max_sources: int | None = None,
        reports_dir: Path | None = None,
        preview: bool = True,
    ) -> dict[str, Any]:
        """Read the full text of already-discovered sources (plan §14).

        Consumes the versions discovery persisted — it never registers a new work,
        because a second work for the same paper destroys the identity the run just
        verified. Readable sources first, then tier, then the newest version of
        each work, so two runs over the same input read the same sources in the
        same order. Only one version per work is read; the rest stay registered
        with their own address and hash.
        """
        run = SqlRunRepository(self._session).get(run_id)
        if run is None:
            raise KeyError(f"run {run_id} not found")
        question = SqlQuestionRepository(self._session).get(run.question_id)
        assert question is not None

        repo = SqlSourceVersionRepository(self._session)
        versions = [repo.get(vid) for vid in source_version_ids]
        versions = [v for v in versions if v is not None and v.verified]
        versions = _deep_read_order(versions)
        # One version per work by default: once both v1 and v3 are registered,
        # reading each would charge the cap twice for one paper and then let
        # duplicate evidence from the same paper vote twice. The order already
        # puts the newest readable version first, so keeping the first row of
        # each work is the same decision as "display the latest".
        versions_available = len(versions)
        versions = _first_per_work(versions)
        # The cap is the *remaining* allowance, not the raw setting: a run that
        # already read 20 sources must not read 20 more because a caller asked
        # for 20. Zero remaining selects nothing and falls into the "no readable
        # sources" failure path at the bottom of this method.
        remaining = max(run.budget.max_sources_deep_read - run.budget.sources_deep_read, 0)
        # `max_sources or default` read an explicit 0 as "unset", so a caller
        # capping at zero got a full read instead of none.
        cap = settings.max_sources_deep_read if max_sources is None else max(max_sources, 0)
        limit = min(cap, remaining)
        selected = versions[:limit]
        if not selected:
            self._log(
                run.id, EventType.BUDGET_EXCEEDED, "no deep-read allowance left",
                {"sources_deep_read": run.budget.sources_deep_read},
                failure_type=FailureType.BUDGET_EXCEEDED,
            )

        self._transition(run, RunStatus.RESEARCHING, "deep-read")
        self._check_budget(run)

        chunks: list[Any] = []
        fetched = failed = 0
        for version in selected:
            # Preview first, because the point is to have something to say about a
            # source before spending minutes on its PDF: arXiv's HTML full text is
            # 11-70x smaller (measured 272 KB / 431 KB against 10 MB / 30 MB). It
            # is explicitly NOT a read - `preview_path` is a separate field, the
            # text never becomes chunks, and the event is SOURCE_PREVIEWED rather
            # than SOURCE_FETCHED, so "read" stays countable.
            if preview:
                self._preview(version, repo=repo, run=run, client=client)
            try:
                outcome = fetch_pdf(version, cache_dir or DEFAULT_CACHE, client=client)
            except PdfFetchError as exc:
                failed += 1
                self._log(
                    run.id, EventType.FAILURE, f"fetch failed: {version.title}: {exc}",
                    {"source_version_id": version.id, "stage": "fetch"},
                    failure_type=exc.failure_type,
                )
                run.warnings.append(f"FETCH_FAILED {version.id}: {exc}")
                SqlRunRepository(self._session).update(run)
                # Commit per source. A run killed later used to leave nothing
                # behind at all - one transaction wrapped the whole live chain,
                # so the answer to "which sources did it pick" was unavailable
                # (measured: a stopped run kept zero versions).
                self._session.commit()
                continue
            version.local_path = str(outcome.path)
            repo.update(version)
            self._log(
                run.id, EventType.SOURCE_FETCHED, f"fetched: {version.title}",
                {"source_version_id": version.id, "url": outcome.url,
                 "sha256": outcome.sha256, "size_bytes": outcome.size_bytes},
            )
            try:
                pages = load_pdf(outcome.path)
            except DocumentLoadError as exc:
                failed += 1
                self._log(
                    run.id, EventType.FAILURE, str(exc),
                    {"source_version_id": version.id, "stage": "fetch"},
                    failure_type=exc.failure_type,
                )
                # The file is on disk, so the row saying where must survive this
                # run. The counter below is not incremented: it means "read".
                self._session.commit()
                continue
            chunks.extend(chunk_pages(pages, version.id))
            fetched += 1
            # The counter `ResearchBudget.exceeded()` reads has never had a writer.
            # This is it — incremented only after the text parsed, so "counted"
            # means "read", not "requested".
            run.budget.sources_deep_read += 1
            SqlRunRepository(self._session).update(run)
            # After the counter, not before: `sources_deep_read` means "read", so
            # a source whose text parsed and a source still downloading must not
            # be committed at the same point. The budget is read once before this
            # loop, so an intermediate state does not skew a later `remaining`.
            self._session.commit()

        self._log(
            run.id, EventType.SOURCE_FETCHED, f"fetched {fetched} of {len(selected)}",
            {
                "fetched": fetched,
                "failed": failed,
                "selected": len(selected),
                # Versions are not works: both numbers are needed to tell "one
                # paper, two versions" from "one paper was dropped".
                "versions_available": versions_available,
                "summary": True,
            },
        )
        if not chunks:
            self._transition(run, RunStatus.FAILED, "no readable sources")
            self._log(
                run.id, EventType.TASK_FAILED, "no fetched source could be read",
                failure_type=FailureType.SOURCE_UNAVAILABLE,
            )
            # A failed run still owes the caller a report: "nothing was read, and
            # here is why" is a result, not an exception. Without this the CLI has
            # no `report_path` to print and dies with a KeyError instead.
            memo = build_memo_from_run(self._session, run.id) or ""
            out_dir = reports_dir or DEFAULT_REPORTS_DIR
            out_dir.mkdir(parents=True, exist_ok=True)
            report_path = out_dir / f"{run.id}.md"
            report_path.write_text(memo, encoding="utf-8")
            return {
                "run_id": run.id,
                "status": run.status.value,
                "memo": memo,
                "report_path": str(report_path),
                "fetched": 0,
                "failed": failed,
            }
        # `_synthesize` returns run_id/status/memo/report_path only; the caller
        # needs the fetch tallies too, so merge instead of re-deriving them.
        result = self._synthesize(run, question, chunks, reports_dir=reports_dir)
        result.update({"fetched": fetched, "failed": failed})
        return result

    # -- P7 falsification ----------------------------------------------------

    def run_falsification(
        self,
        run_id: str,
        *,
        max_claims: int = 3,
        fixture_dir: str | None = None,
    ) -> dict[str, Any]:
        """Phase 7 (plan §19): search for counter-evidence, never for a verdict.

        Post-hoc and read-only with respect to run state: `run.status` and
        `current_phase` are not touched, the budget is not charged, and no
        `Claim.status` changes. Each claim commits on its own, so an interrupted
        phase keeps the attempts it already paid for.
        """
        run = SqlRunRepository(self._session).get(run_id)
        if run is None:
            raise KeyError(f"run {run_id} not found")

        claims = SqlClaimRepository(self._session).list_by_run(run_id)
        versions = SqlSourceVersionRepository(self._session).list_by_run(run_id)
        known = {_source_identity(version) for version in versions}
        versions_by_id = {version.id: version for version in versions}
        profiles_by_version = {
            profile.source_version_id: profile.name
            for profile in SqlMethodProfileRepository(self._session).list_by_run(run_id)
            if profile.name
        }

        targets = _falsification_targets(claims, max_claims)
        providers = self._providers or build_providers(settings.provider_names, fixture_dir=fixture_dir)
        attempts = searches = lead_count = 0
        for claim in targets:
            override, version = _subject_override(claim, versions_by_id, profiles_by_version)
            queries = counter_queries(
                claim.identity_key,
                claim_text=claim.text,
                subject_override=override,
                title_fallback=version.title if version is not None else None,
            )
            fresh: dict[str, Any] = {}
            for query in queries:
                for provider in providers:
                    try:
                        found = provider.search(query, limit=5)
                    except ProviderError as exc:
                        self._log(
                            run.id,
                            EventType.FAILURE,
                            f"{provider.name} falsification search failed: {exc}",
                            {
                                "provider": provider.name,
                                "claim_id": claim.id,
                                "query": query,
                                "stage": "falsification",
                            },
                            failure_type=exc.failure_type,
                        )
                        continue
                    searches += 1
                    for candidate in found:
                        identity = _source_identity(candidate)
                        # Known sources are refusals, not evidence: returning the
                        # paper the claim came from would make every counter-
                        # search look like it found something.
                        if identity in known or identity in fresh:
                            continue
                        fresh[identity] = candidate
            leads = [lead for candidate in fresh.values() if (lead := _lead_of(candidate)) is not None]
            verdict = FalsificationVerdict.NEW_SOURCES if fresh else FalsificationVerdict.ALL_KNOWN
            SqlFalsificationAttemptRepository(self._session).create(
                FalsificationAttempt(
                    run_id=run.id,
                    claim_id=claim.id,
                    query=" | ".join(queries),
                    verdict=verdict,
                    candidates_seen=len(fresh),
                    leads=leads,
                )
            )
            attempts += 1
            lead_count += len(leads)
            self._log(
                run.id,
                EventType.FALSIFICATION_SEARCHED,
                f"{len(queries)} counter-search(es), {len(fresh)} new candidate(s), {len(leads)} lead(s)",
                {
                    "claim_id": claim.id,
                    "queries": queries,
                    "verdict": verdict.value,
                    "candidates_seen": len(fresh),
                    "leads": len(leads),
                },
            )
            # Per claim, like the deep-read loop: a phase that dies midway must
            # not lose the attempts it already made.
            self._session.commit()

        if not targets:
            self._log(
                run.id,
                EventType.FALSIFICATION_SEARCHED,
                "no claim was eligible for a counter-search",
                {"claims_considered": 0},
            )
            self._session.commit()

        return {
            "run_id": run.id,
            "claims_considered": len(targets),
            "attempts": attempts,
            "searches": searches,
            "leads": lead_count,
        }



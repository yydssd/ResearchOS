"""Provider-agnostic discovery loop (plan §14).

This module owns *only* the loop over queries and providers. Budget accounting
and event logging stay in the supervisor, so there is a single place that can
stop a run (plan §26).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from research_os.domain.models import SourceCandidate
from research_os.sources.normalize import normalize_title
from research_os.sources.providers import ProviderError, SearchProvider

# Called before each provider call; returning False stops discovery (budget).
BeforeSearch = Callable[[str, str], bool]
OnError = Callable[[str, ProviderError], None]


@dataclass
class DiscoveryOutcome:
    queries: list[str]
    candidates: list[SourceCandidate] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    stopped_by_budget: bool = False
    # The candidate cap that was in force, and whether it actually bit. A run
    # that silently returns fewer sources than were found is indistinguishable
    # from a run whose providers found nothing.
    candidate_cap: int | None = None
    stopped_by_candidate_cap: bool = False


def _dedupe_key(candidate: SourceCandidate) -> tuple[str, str]:
    """Provider-scoped identity of one discovered record."""
    if candidate.doi:
        key = ("doi", candidate.doi.strip().lower())
    elif candidate.arxiv_id:
        label = (candidate.arxiv_version or "").strip()
        key = ("arxiv", f"{candidate.arxiv_id.strip().lower()}#v{label or '?'}")
    else:
        key = ("title", f"{normalize_title(candidate.title)}|{candidate.year or ''}")
    return (candidate.provider, f"{key[0]}:{key[1]}")


def dedupe_candidates(candidates: list[SourceCandidate]) -> list[SourceCandidate]:
    """Drop exact repeats produced by running several queries through a provider.

    Without this, the same record found by query 1 and query 2 would inflate the
    "sources discovered" budget counter (plan §26) and make coverage metrics
    meaningless. First occurrence wins, so provider rank stays truthful.

    The key includes the arXiv version: v1 and v3 are different records of one
    work. Keying on the base id alone deleted v1 before the resolver could ever
    register it, so no run could cite a version it had actually found.
    """
    seen: set[tuple[str, str]] = set()
    unique: list[SourceCandidate] = []
    for candidate in candidates:
        dedupe_key = _dedupe_key(candidate)
        if dedupe_key in seen:
            continue
        seen.add(dedupe_key)
        unique.append(candidate)
    return unique


def collect_candidates(
    providers: list[SearchProvider],
    queries: list[str],
    limit: int,
    *,
    before_search: BeforeSearch | None = None,
    on_error: OnError | None = None,
    max_candidates: int | None = None,
) -> DiscoveryOutcome:
    """Run every provider for every query, tolerating per-provider failures.

    A single failing provider must not sink the run: its error is reported and
    the remaining providers still contribute candidates (plan §25).

    ``max_candidates`` bounds the *total* retained, deduped candidates. `limit` is
    a page size per provider per query, so a caller asking for 1 used to receive
    one result from each of the 3 providers × 2 queries (measured: 7 rows).
    Once the cap is reached the loop stops calling providers at all, so the cap
    also bounds the network spend it was supposed to bound.
    """
    outcome = DiscoveryOutcome(queries=list(queries))
    cap = None if max_candidates is None else max(max_candidates, 0)
    outcome.candidate_cap = cap
    seen: set[tuple[str, str]] = set()

    for query in queries:
        for provider in providers:
            if cap is not None and len(outcome.candidates) >= cap:
                outcome.stopped_by_candidate_cap = True
                return outcome
            if before_search is not None and not before_search(provider.name, query):
                outcome.stopped_by_budget = True
                return outcome
            try:
                found = provider.search(query, limit)
            except ProviderError as exc:
                outcome.errors.append(f"{provider.name}: {exc}")
                if on_error is not None:
                    on_error(provider.name, exc)
                continue
            for candidate in found:
                dedupe_key = _dedupe_key(candidate)
                if dedupe_key in seen:
                    continue
                if cap is not None and len(outcome.candidates) >= cap:
                    outcome.stopped_by_candidate_cap = True
                    return outcome
                seen.add(dedupe_key)
                outcome.candidates.append(candidate)
    return outcome

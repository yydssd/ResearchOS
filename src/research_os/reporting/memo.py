"""Markdown research memo (plan §18).

The memo is derived from the persisted graph — question, sources, evidence,
claims, and claim-evidence relations — so every major finding keeps its
provenance chain.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy.orm import Session

from research_os.domain.enums import ClaimStatus, ContradictionType, EventType, EvidenceRelation
from research_os.domain.models import (
    Claim,
    ContradictionAssessment,
    Evidence,
    FalsificationAttempt,
    MethodProfile,
    QuantitativeEvidence,
    ResearchEvent,
    SourceVersion,
)
from research_os.research.methods import Attribution, attribute_claims
from research_os.storage.repositories import (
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
    SqlSourceVersionRepository,
)


@dataclass
class RunGraph:
    run_id: str
    question_text: str
    sources: list[SourceVersion]
    evidence: list[Evidence]
    claims: list[Claim]
    supports: dict[str, list[Evidence]] = field(default_factory=dict)
    counterevidence: dict[str, list[Evidence]] = field(default_factory=dict)
    quantitative: dict[str, list[QuantitativeEvidence]] = field(default_factory=dict)
    assessments: list[ContradictionAssessment] = field(default_factory=list)
    assessment_stats: dict = field(default_factory=dict)
    methods: list[MethodProfile] = field(default_factory=list)
    attribution: Attribution = field(default_factory=Attribution)
    # Facts about *this* run's search and fetch phases, read from its events, so
    # the Scope/Gaps prose can be derived rather than hard-coded for Week 1.
    discovery_stats: dict = field(default_factory=dict)
    fetch_stats: dict = field(default_factory=dict)
    # source_version_id -> the section the name was found in. Resolved while the
    # session is open, because the memo only keeps domain objects.
    method_name_sections: dict[str, str] = field(default_factory=dict)
    # evidence_id -> a bounded chunk window around the evidence sentence.
    # Document-level context for P3 synthesis (context clauses) and reviewers;
    # empty when the chunk text is unavailable.
    evidence_excerpts: dict[str, str] = field(default_factory=dict)
    # P7 counter-searches. Empty means the phase was not run — the memo says so
    # rather than printing an empty heading.
    falsification: list[FalsificationAttempt] = field(default_factory=list)


def centered_evidence_excerpt(
    evidence_text: str,
    chunk_text: str,
    *,
    char_start: int | None = None,
    char_end: int | None = None,
    limit: int = 900,
) -> str:
    """A bounded chunk window centered on the evidence sentence.

    Mirrors the reviewers' local window: keep the sentence plus surrounding
    document context, never the whole chunk.  Falls back to the stored offsets
    when spacing differs, and to a bounded prefix when neither locates it.
    """
    chunk = chunk_text or ""
    if not chunk:
        return ""
    needle = evidence_text or ""
    pos = chunk.find(needle) if needle else -1
    length = len(needle)
    if pos < 0 and char_start is not None:
        pos = max(0, min(char_start, len(chunk)))
        length = max(length, (char_end if char_end is not None else pos) - pos)
    if pos < 0:
        return chunk[:limit]
    start = max(0, pos - 350)
    end = min(len(chunk), pos + length + 350)
    window = chunk[start:end]
    if start > 0:
        window = "..." + window
    if end < len(chunk):
        window = window + "..."
    return window[:limit]


def _assessment_stats(session: Session, run_id: str) -> dict:
    """Counts from the last assessment event, so the memo can separate
    "nothing to compare" from "compared and found nothing"."""
    events = [
        event
        for event in SqlEventRepository(session).list_by_run(run_id)
        if event.event_type == EventType.CONTRADICTION_ASSESSED
    ]
    return dict(events[-1].payload) if events else {}


def _discovery_stats(session: Session, run_id: str) -> dict:
    """What this run's discovery actually did, from its last SOURCE_DISCOVERED.

    `providers` lives only in the event payload (the supervisor returns counts,
    not names), so the memo reads it here rather than inventing a default.
    """
    events = [
        event
        for event in SqlEventRepository(session).list_by_run(run_id)
        if event.event_type == EventType.SOURCE_DISCOVERED
    ]
    return dict(events[-1].payload) if events else {}


def _fetch_stats(session: Session, run_id: str) -> dict:
    """How many sources were read and how many were not, counted from events.

    The per-source SOURCE_FETCHED events are written before the parsed text, and
    the last one is a `summary=True` tally; counting non-summary events keeps the
    number equal to "we could read this file".
    """
    fetched = failed = 0
    for event in SqlEventRepository(session).list_by_run(run_id):
        payload = event.payload or {}
        if event.event_type == EventType.SOURCE_FETCHED and not payload.get("summary"):
            fetched += 1
        if event.event_type == EventType.FAILURE and payload.get("stage") == "fetch":
            failed += 1
    return {"fetched": fetched, "failed": failed}


def collect_run_graph(session: Session, run_id: str) -> RunGraph | None:
    run = SqlRunRepository(session).get(run_id)
    if run is None:
        return None
    question = SqlQuestionRepository(session).get(run.question_id)
    question_text = question.question if question else run.question_id

    sources = SqlSourceVersionRepository(session).list_by_run(run_id)
    source_ids = {s.id for s in sources}
    all_evidence = SqlEvidenceRepository(session).list_all()
    evidence = [e for e in all_evidence if e.source_version_id in source_ids]
    ev_ids = {e.id for e in evidence}

    relations = SqlClaimEvidenceRelationRepository(session).list_all()
    relations = [r for r in relations if r.evidence_id in ev_ids]
    claims = SqlClaimRepository(session).list_by_run(run_id)
    assessments = SqlContradictionRepository(session).list_by_run(run_id)
    by_id = {e.id: e for e in evidence}

    supports: dict[str, list[Evidence]] = {}
    counter: dict[str, list[Evidence]] = {}
    for r in relations:
        ev = by_id.get(r.evidence_id)
        if ev is None:
            continue
        if r.relation == EvidenceRelation.SUPPORTS:
            supports.setdefault(r.claim_id, []).append(ev)
        elif r.relation == EvidenceRelation.CONTRADICTS:
            counter.setdefault(r.claim_id, []).append(ev)

    quantitative: dict[str, list[QuantitativeEvidence]] = {}
    for fact in SqlQuantitativeEvidenceRepository(session).list_all():
        if fact.evidence_id in ev_ids:
            quantitative.setdefault(fact.evidence_id, []).append(fact)

    methods = SqlMethodProfileRepository(session).list_by_run(run_id)
    support_sources: dict[str, set[str]] = {}
    for claim_id, supporting in supports.items():
        support_sources[claim_id] = {ev.source_version_id for ev in supporting}
    attribution = attribute_claims(claims, support_sources, methods)
    name_sections: dict[str, str] = {}
    chunk_repo = SqlChunkRepository(session)
    for profile in methods:
        if not profile.name_chunk_id:
            continue
        chunk = chunk_repo.get(profile.name_chunk_id)
        if chunk is not None and chunk.section:
            name_sections[profile.source_version_id] = chunk.section

    # Document-level windows for supporting evidence only; the synthesizer and
    # reviewers need local context, not every stored evidence slice.
    excerpts: dict[str, str] = {}
    chunk_text_cache: dict[str, str] = {}
    supported_evidence = {ev.id: ev for evs in supports.values() for ev in evs}
    for ev in supported_evidence.values():
        if not ev.chunk_id:
            continue
        if ev.chunk_id not in chunk_text_cache:
            chunk = chunk_repo.get(ev.chunk_id)
            chunk_text_cache[ev.chunk_id] = chunk.text if chunk is not None else ""
        excerpt = centered_evidence_excerpt(
            ev.text,
            chunk_text_cache[ev.chunk_id],
            char_start=ev.char_start,
            char_end=ev.char_end,
        )
        if excerpt:
            excerpts[ev.id] = excerpt

    return RunGraph(
        run_id=run_id,
        question_text=question_text,
        sources=sources,
        evidence=evidence,
        claims=claims,
        supports=supports,
        counterevidence=counter,
        quantitative=quantitative,
        assessments=assessments,
        assessment_stats=_assessment_stats(session, run_id),
        methods=methods,
        attribution=attribution,
        discovery_stats=_discovery_stats(session, run_id),
        fetch_stats=_fetch_stats(session, run_id),
        method_name_sections=name_sections,
        evidence_excerpts=excerpts,
        falsification=SqlFalsificationAttemptRepository(session).list_by_run(run_id),
    )


def _confidence_of(claim: Claim) -> str:
    if claim.status == ClaimStatus.UNSUPPORTED:
        return "LOW — no supporting evidence found (heuristic assessment)"
    return claim.confidence_label.value


def _render_text(text: str) -> str:
    """Collapse line breaks for Markdown display only.

    Stored evidence keeps the exact source slice (offsets must stay valid), but a
    quote that wraps mid-sentence would break the memo layout.
    """
    return " ".join(text.split())


def _location(evidence: Evidence) -> str:
    """Human-checkable pointer into the source (plan §2.2).

    Page/section come from the chunk, and the character range lets a reader
    verify the quote verbatim inside the chunk.
    """
    parts = [part for part in (evidence.page_label, evidence.section) if part]
    if evidence.char_start is not None and evidence.char_end is not None:
        parts.append(f"chars {evidence.char_start}-{evidence.char_end}")
    if not parts:
        parts.append(evidence.chunk_id or "unlocated")
    return " · ".join(parts)


def _format_fact_value(fact: QuantitativeEvidence, *, with_metric: bool = True) -> str:
    """Render one numeric fact, including the metric-less delta rows (P4 spec §7).

    A delta row has no metric and often no absolute value: it records "a 0.11 dB
    improvement", which is a gain, not a measurement on a dataset.
    """
    unit = {"dB": " dB", "percent": "%"}.get(fact.unit or "", "")
    if fact.metric is not None and fact.value is not None:
        prefix = f"{fact.metric} " if with_metric else ""
        return f"{prefix}{fact.value:g}{unit}"
    if fact.delta is not None:
        return f"+{fact.delta:g}{unit} (gain)"
    return "—"


def _quant_suffix(facts: list[QuantitativeEvidence]) -> str:
    if not facts:
        return ""
    rendered = []
    for fact in facts:
        where = f" on {fact.dataset}" if fact.dataset else ""
        rendered.append(f"{_format_fact_value(fact)}{where}")
    return f"  [quant: {'; '.join(rendered)}]"


def _render_quantitative_section(graph: RunGraph) -> list[str]:
    """Group numbers by dataset+metric; ungrouped numbers invite bad comparisons."""
    lines = ["# Quantitative Evidence", ""]
    grouped: dict[tuple[str, str], list[tuple[str, QuantitativeEvidence]]] = {}
    for evidence_id, facts in graph.quantitative.items():
        for fact in facts:
            key = (fact.dataset or "unspecified", fact.metric or fact.unit or "unspecified")
            grouped.setdefault(key, []).append((evidence_id, fact))

    if not grouped:
        lines.append("- No quantitative values were extracted from the evidence.")
        lines.append("")
        return lines

    lines.append(
        "Values are grouped by dataset and metric: numbers measured on different datasets are "
        "not directly comparable（不可直接比较），so they must not be merged into one ranking."
    )
    lines.append("")
    lines.append("| Dataset | Metric | Value | Comparator | Evidence |")
    lines.append("| --- | --- | --- | --- | --- |")
    for (dataset, metric), items in sorted(grouped.items()):
        for evidence_id, fact in items:
            comparator = "—"
            if fact.comparator_value is not None:
                comparator = f"{fact.comparator_value:g}"
                if fact.comparator:
                    comparator += f" ({fact.comparator})"
            lines.append(f"| {dataset} | {metric} | {_format_fact_value(fact, with_metric=False)} | {comparator} | {evidence_id} |")
    lines.append("")
    return lines


def _render_methods_section(graph: RunGraph) -> list[str]:
    """What each paper says about its own method, and what it does not (§6.6).

    Every line prints even when empty: "no name" and "we did not look" must not
    read the same, which is the whole reason `missing_layers` is stored.
    """
    lines = ["# Methods", ""]
    titles = {source.id: source.title for source in graph.sources}
    # Order profiles by source title, method name and stable source identity.
    # Storage order follows per-run source uuids, which would permute the
    # section between runs; sorting by content leaves the wording untouched and
    # only fixes the order the profiles appear in.
    ordered_methods = sorted(
        graph.methods,
        key=lambda p: (
            titles.get(p.source_version_id, ""),
            p.name or "",
            _stable_source_key(graph, p.source_version_id),
        ),
    )
    for profile in ordered_methods:
        lines.append(f"## {titles.get(profile.source_version_id, profile.source_version_id)}")
        lines.append("")
        if profile.name:
            section = graph.method_name_sections.get(profile.source_version_id)
            suffix = f" · _{section}_" if section else ""
            lines.append(f"- Name: {profile.name}{suffix}")
        else:
            lines.append("- Name: _not extracted_")
        if profile.aliases:
            lines.append(f"- Other names: {', '.join(profile.aliases)}")
        lines.append(
            f"- Components: {', '.join(profile.components) if profile.components else '_none_'}"
        )
        setup = profile.setup
        setup_parts = []
        if setup.scale:
            setup_parts.append(f"scale={setup.scale}")
        if setup.protocol:
            setup_parts.append(f"protocol={setup.protocol}")
        if setup.hyperparameters:
            setup_parts.append("hyperparameters=" + ", ".join(setup.hyperparameters))
        if setup.repository:
            setup_parts.append(f"repository={setup.repository}")
        lines.append(f"- Setup: {' · '.join(setup_parts) if setup_parts else '_none_'}")
        if profile.points:
            for point in profile.points:
                location = (
                    f"_[{point.section or point.chunk_id}"
                    + (f" · chars {point.char_start}-{point.char_end}" if point.char_start is not None else "")
                    + "]_"
                )
                # After the location, so a reader can go straight to the sentence.
                # Only when an address was stored: `[source]()` reads as a link
                # that silently goes nowhere.
                link = f"([source]({point.source_url}))" if point.source_url else ""
                lines.append(f"- {point.aspect}: {point.statement} {location}{link}")
        else:
            lines.append("- Description: _not extracted at S2 (the L3 describer arrives in S3)_")
        lines.append(
            f"- 未获取：{', '.join(profile.missing_layers) if profile.missing_layers else '无'}"
        )
        lines.append("")
    if not graph.methods:
        # A run with no profile at all still has to report the two counters: the
        # design asks for these lines unconditionally (§6.6), and a silent run
        # would read as "nothing wrong".
        lines.append("- No method profile was extracted for this run.")
        lines.append("")
    lines.append(f"- 多来源主张：{graph.attribution.multi_source}（未归因）")
    lines.append(f"- 未归因主语：{graph.attribution.unattributed_subject}")
    lines.append("")
    return lines


def _grounding_of(claim, graph: RunGraph) -> str:
    """How well a claim's numbers are backed: structured fact, raw value, or none.

    Reported separately from confidence because they fail differently: a claim
    can be well grounded but out of scope, or perfectly scoped with a number no
    extractor could structure.
    """
    supporting = graph.supports.get(claim.id, [])
    if any(graph.quantitative.get(ev.id) for ev in supporting):
        return "structured"
    if "quantitative_unstructured" in (claim.conditions or []):
        return "unstructured"
    return "none"


def _render_kept_separate(claims) -> list[str]:
    """Show the claims that look alike but were deliberately not merged.

    This is the visible evidence that identity-based merging did not collapse
    `A improves Rain100H` into `A improves image restoration` (plan §16).
    """
    lines = ["# Claims Kept Separate", ""]
    groups: dict[tuple[str, str], list] = {}
    for claim in claims:
        if not claim.identity_key:
            continue
        parts = claim.identity_key.split("|")
        if len(parts) < 4:
            continue
        subject, dataset, metrics = parts[0], parts[2], parts[3]
        if not dataset or not metrics:
            continue
        # Key on each metric separately: "psnr,ssim" and "psnr" still share PSNR,
        # and that shared metric is what makes the pair look like a duplicate.
        for metric in metrics.split(","):
            groups.setdefault((subject, metric), []).append((dataset, claim))

    notable = {key: items for key, items in groups.items() if len({ds for ds, _ in items}) > 1}
    if not notable:
        lines.append(
            "- Every claim stands alone in its scope: no two claims shared a subject and "
            "metric while differing in dataset."
        )
        lines.append("")
        return lines

    lines.append(
        "These claims share a subject and a metric but were measured on different scopes, "
        "so they were **not** merged:"
    )
    lines.append("")
    for (subject, metric) in sorted(notable, key=lambda item: (item[1], item[0])):
        for dataset, claim in notable[(subject, metric)]:
            lines.append(
                f"- `{dataset}` · `{metric}` — {_render_text(claim.text)}"
                f"  _(status {claim.status.value}, confidence {claim.confidence_label.value})_"
            )
    lines.append("")
    return lines


_ORDER = (
    ContradictionType.TRUE_CONTRADICTION,
    ContradictionType.EXPERIMENTAL_INCOMPATIBILITY,
    ContradictionType.SCOPE_DIFFERENCE,
    ContradictionType.COMPLEMENTARY,
    ContradictionType.INSUFFICIENT_EVIDENCE,
)
_HEADINGS = {
    ContradictionType.TRUE_CONTRADICTION: "True contradictions",
    ContradictionType.EXPERIMENTAL_INCOMPATIBILITY: "Experimental incompatibilities",
    ContradictionType.SCOPE_DIFFERENCE: "Scope differences",
    ContradictionType.COMPLEMENTARY: "Complementary findings",
    ContradictionType.INSUFFICIENT_EVIDENCE: "Insufficient evidence",
}


# Matches a per-run source version id (`sv_<uuid4 hex[:12]>`) wherever it leaks
# into an identity string.
_SOURCE_ID_RE = re.compile(r"sv_[0-9a-f]{12}")
# Fixed equal-width stand-in for a source whose identity cannot be resolved;
# same shape as `sv_<hex12>` so string length does not change under normalization.
_SOURCE_UNKNOWN = "sv_unknown00000"


def _stable_source_key(graph: RunGraph, sv_id: str | None) -> tuple[str, ...]:
    """Content identity of a source version, independent of its per-run uuid.

    The source_version_id is minted fresh every run, so it cannot sit in a sort
    position. Look the source up in the persisted graph and rank by its
    bibliographic/content fields; an unknown or missing id falls back to a
    stable empty tuple rather than leaking the raw uuid.
    """
    if not sv_id:
        return ("", "", "", "", "", "")
    source = next((s for s in graph.sources if s.id == sv_id), None)
    if source is None:
        return ("", "", "", "", "", "")
    return (
        source.title or "",
        source.doi or "",
        source.arxiv_id or "",
        source.url or "",
        source.local_path or "",
        source.version or "",
    )


def _stable_source_string(graph: RunGraph, sv_id: str | None) -> str:
    """Equal-width stable stand-in for a source version id in a sort key.

    Hashes the content identity to the same 12-hex width as the original
    `sv_<hex12>`; an unresolved source collapses to the fixed placeholder
    instead of keeping the per-run hex.
    """
    key = _stable_source_key(graph, sv_id)
    if not any(key):
        return _SOURCE_UNKNOWN
    digest = hashlib.sha1("|".join(key).encode("utf-8")).hexdigest()
    return f"sv_{digest[:12]}"


def _normalize_identity_key(graph: RunGraph, key: str | None) -> str:
    """Replace per-run `sv_<hex>` tokens in an identity key with stable hashes.

    The subject of a per-document claim is `self@sv_<uuid4 hex[:12]>`; that hex
    is minted again every run and would otherwise lead the sort and flip the
    source cluster order across runs. The replacement is derived from the
    source's content identity and keeps the original 12-char width. The stored
    identity_key string itself is never rewritten for display: the memo does
    not render identity_key, this normalized form is sorting-only.
    """
    if not key:
        return ""
    return _SOURCE_ID_RE.sub(lambda m: _stable_source_string(graph, m.group(0)), key)


def _claim_content_key(graph: RunGraph, claim_id: str) -> tuple[str, str]:
    """Content-only identity for a claim, safe to use as a sort key.

    The per-round claim id is a fresh uuid each run and must not sit in a
    primary sort position: ordering keyed on it would drift between runs even
    when the underlying text is identical. The identity_key's embedded source
    hex is normalized to a stable source hash first. Missing claims fall back
    to an empty pair rather than crashing the render.
    """
    claim = next((c for c in graph.claims if c.id == claim_id), None)
    if claim is None:
        return ("", "")
    return (_normalize_identity_key(graph, claim.identity_key), claim.text)


def _support_location_key(graph: RunGraph, ev: Evidence) -> tuple:
    """Content tuple that ranks one evidence chunk.

    Shared by the location picker and the assessment tiebreak so both agree on
    which evidence is meant. Storage order of supports carries no semantics:
    the chunk is chosen from its own content, not its list position. The source
    endpoint is ranked by its stable content identity, not the per-run uuid.
    """
    return (
        0,
        ev.section or "",
        ev.char_start if ev.char_start is not None else -1,
        ev.char_end if ev.char_end is not None else -1,
        ev.text,
        _stable_source_string(graph, ev.source_version_id),
    )


def _claim_location_key(graph: RunGraph, claim_id: str) -> tuple:
    """Content-only location key for one claim's selected evidence chunk.

    Same ordering tuple `_claim_location` uses to pick the chunk, so the
    assessment tiebreak and the rendered location agree on which evidence is
    meant. The leading rank (0 located, 1 missing) puts a claim with no
    evidence after every located one, so the located endpoint keeps the
    canonical A slot; missing claims and claims with no supports both fall
    back to a stable tuple rather than crashing.
    """
    supports = graph.supports.get(claim_id, [])
    if not supports:
        return (1, "", -1, -1, "", "")
    return _support_location_key(graph, min(supports, key=lambda e: _support_location_key(graph, e)))


def _ordered_endpoint_ids(graph: RunGraph, item: ContradictionAssessment) -> tuple[str, str]:
    """Canonical endpoint order for the displayed A/B lines.

    Persisted rows can still carry a mirrored orientation (legacy storage, or a
    pair rebuilt the other way around); the memo prints the content-canonical
    endpoint as A so two runs over the same claims produce the same A/B rows.
    The stored assessment is not rewritten here, and the explanation line keeps
    its stored wording. Ordering follows the same content-then-location ladder
    as `_assessment_content_key`; the claim id is never used to pick a side.
    """
    a_key = (
        _claim_content_key(graph, item.claim_a_id),
        _claim_location_key(graph, item.claim_a_id),
    )
    b_key = (
        _claim_content_key(graph, item.claim_b_id),
        _claim_location_key(graph, item.claim_b_id),
    )
    if a_key <= b_key:
        return item.claim_a_id, item.claim_b_id
    return item.claim_b_id, item.claim_a_id


def _assessment_content_key(graph: RunGraph, item: ContradictionAssessment) -> tuple:
    """Ordering key for an assessment, content first, ids last as a tiebreak.

    The A/B endpoints are normalized with min/max so the same pair stored in
    either direction lands at the same position. The explanation line keeps
    its stored wording; the displayed A/B rows follow the same canonical
    endpoint order via `_ordered_endpoint_ids`.

    When the pair content, explanation and confidence all tie, the next level
    breaks the tie on the endpoints' evidence locations (content), not on the
    per-round claim id: ids are fresh uuids each run and must only survive as
    the final last-resort tiebreak for two genuinely identical rows.
    """
    a_key = _claim_content_key(graph, item.claim_a_id)
    b_key = _claim_content_key(graph, item.claim_b_id)
    left, right = (a_key, b_key) if a_key <= b_key else (b_key, a_key)
    loc_a = _claim_location_key(graph, item.claim_a_id)
    loc_b = _claim_location_key(graph, item.claim_b_id)
    loc_left, loc_right = (loc_a, loc_b) if loc_a <= loc_b else (loc_b, loc_a)
    return (
        left,
        right,
        item.explanation,
        item.confidence_label.value,
        loc_left,
        loc_right,
        item.claim_a_id,
        item.claim_b_id,
    )


def _claim_location(graph: RunGraph, claim_id: str) -> str:
    """claim -> relation -> evidence -> chunk location. Missing is a defect."""
    claim = next((c for c in graph.claims if c.id == claim_id), None)
    supports = graph.supports.get(claim_id, [])
    if claim is None:
        return "unknown claim"
    if not supports:
        return "no locatable evidence"
    # Storage order of supports carries no semantics: the reported location
    # must be chosen from the evidence content itself, so reordering the stored
    # list does not move the selected chunk.
    ev = min(supports, key=lambda e: _support_location_key(graph, e))
    section = ev.section or "no section"
    location = f"{ev.source_version_id} · {section}"
    if ev.char_start is not None and ev.char_end is not None:
        location += f" · chars {ev.char_start}-{ev.char_end}"
    return location


def _stats_lines(graph: RunGraph) -> list[str]:
    """Coverage and skip breakdown, printed even when no pair was found.

    Without it an empty section would read as "no contradiction exists" when it
    may only mean "nothing was comparable".
    """
    stats = graph.assessment_stats
    if not stats:
        # A pre-P5 or unassessed run is not "no contradictions found": the
        # assessment never happened. Say so, or the empty section is read as a
        # result rather than a missing step.
        return ["No contradiction assessment was run for this run.", ""]
    judged = stats.get("judged", stats.get("evaluated", 0))
    lines = [
        f"Assessed {judged} of {stats.get('total_before_cap', 0)} "
        f"candidate pairs (coverage {float(stats.get('coverage', 0.0)):.0%})."
    ]
    reasons = (
        ("skipped_missing_dataset", "without a dataset"),
        ("skipped_missing_metric", "without a metric"),
        ("skipped_self_prefilter", "self pairs without a dataset or metric"),
        ("skipped_same_value", "with an identical value"),
        ("skipped_cap", "over the pair cap"),
    )
    failed = stats.get("failed_pairs", 0)
    if failed:
        # A raised pair was attempted and lost, not skipped: "Skipped" is the
        # bucket this change exists to keep it out of.
        lines.append(f"Not judged: {failed} (the assessor raised).")
    dropped = stats.get("dropped", 0)
    if dropped:
        # The batch was refused as cross-run: nothing was written, and calling that
        # "skipped" would blame the cascade for a storage problem.
        lines.append(f"Not written: {dropped} (rejected as cross-run).")
    skipped = [f"{stats[key]} {label}" for key, label in reasons if stats.get(key)]
    if skipped:
        lines.append("Skipped: " + ", ".join(skipped) + ".")
    lines.append("")
    return lines


def _render_contradictions(graph: RunGraph) -> list[str]:
    lines = ["# Contradictions and Open Questions", ""]
    lines.extend(_stats_lines(graph))
    if not graph.assessments:
        stats = graph.assessment_stats
        dropped = stats.get("dropped", 0)
        failed = stats.get("failed_pairs", 0)
        attempted = stats.get("evaluated", 0)
        if dropped:
            lines.append(
                f"{dropped} assessment(s) were rejected as cross-run; "
                "see the run's failure events."
            )
        elif failed:
            lines.append("No pair produced a judgement; see the run's failure events.")
        elif attempted:
            # "Assessed 10 of 10" followed by "nothing was comparable" would
            # contradict itself: the pairs WERE comparable, the cascade declined.
            lines.append(
                f"All {attempted} evaluated pairs were skipped and produced no judgement."
            )
        else:
            lines.append("No comparable claim pair in this run.")
        lines.append("")
        return lines

    by_type: dict[ContradictionType, list] = {}
    for item in graph.assessments:
        by_type.setdefault(item.relationship, []).append(item)

    for relation in _ORDER:
        items = by_type.get(relation, [])
        lines.append(f"## {_HEADINGS[relation]} ({len(items)})")
        lines.append("")
        if not items:
            continue
        # Order by content before the display cap: otherwise the first-20
        # slice picks a different subset depending on insertion order, and the
        # rendered memo (and its char count) is not reproducible across runs.
        # The cap itself stays in place below; determinism is not "drop the cap".
        items.sort(key=lambda it: _assessment_content_key(graph, it))
        if relation is ContradictionType.COMPLEMENTARY:
            # Folding these into a count used to drop both claim ids and their
            # evidence locations. A complementary verdict is still a relation
            # between two claims and must be as locatable as any other type.
            lines.append(f"- {len(items)} pair(s) agree across different scopes.")
        for item in items[:20]:
            if relation is not ContradictionType.COMPLEMENTARY:
                lines.append(f"- {item.explanation}")
            else:
                lines.append(f"  - {item.explanation}")
            disp_a, disp_b = _ordered_endpoint_ids(graph, item)
            lines.append(f"  - A: `{disp_a}` — {_claim_location(graph, disp_a)}")
            lines.append(f"  - B: `{disp_b}` — {_claim_location(graph, disp_b)}")
        if len(items) > 20:
            lines.append(f"- … {len(items) - 20} more (locations omitted above the display cap)")
        lines.append("")
    return lines


def _render_scope(graph: RunGraph) -> list[str]:
    """The scope paragraph, derived from what this run did (D7).

    A local run keeps the Week-1 sentence because for a local run it is true.
    Branching on the presence of a discovery event — rather than deleting the
    line — is what keeps both entries honest.
    """
    if not graph.discovery_stats:
        return [
            "Week-1 vertical slice: fixed local sources only. No live search was performed; "
            "search snippets were never used as evidence. Sources are treated as verified local files."
        ]
    stats = graph.discovery_stats
    providers = ", ".join(stats.get("providers") or []) or "unspecified"
    queries = stats.get("queries") or []
    # Counted from the final state, not from events: a paper that was previewed and
    # then also read (PDF succeeded) must NOT be reported as "previewed but not
    # read". `preview_path and not local_path` is exactly the set whose Sources row
    # carries `(preview only: …)`.
    previewed_only = sum(
        1
        for sv in graph.sources
        if getattr(sv, "preview_path", None) and not sv.local_path
    )
    preview_clause = (
        f"{previewed_only} source(s) were previewed as text but not read. "
        if previewed_only
        else ""
    )
    return [
        f"Live discovery ran through {providers} with {len(queries)} query(ies): "
        f"{stats.get('candidates', 0)} candidates -> {stats.get('works', 0)} works "
        f"({stats.get('verified', 0)} verified, {stats.get('unverified', 0)} unverified). "
        f"{graph.fetch_stats.get('fetched', 0)} full text(s) were fetched and read; "
        f"{graph.fetch_stats.get('failed', 0)} could not be read. "
        + preview_clause
        # The selection rule, stated because "1 of 33 read" is meaningless if the
        # reader cannot tell whether it was the most readable source or the one
        # that happened to sort first.
        + "Sources were read most-readable-first: a version with a resolvable PDF address "
        "before one without, then publisher tier, year, and arXiv id / DOI / URL. "
        "Search snippets were never used as evidence."
    ]


def _render_gaps(graph: RunGraph) -> list[str]:
    """Three facts this run can count.

    Not research advice: the old text promised 'Weeks 2–4' work, which was true
    when it was written and is noise now.
    """
    unsupported_scope = sum(1 for c in graph.claims if not c.scope)
    return [
        f"- Sources that could not be read: {graph.fetch_stats.get('failed', 0)}",
        f"- Claims with no scope recorded: {unsupported_scope}",
        f"- TRUE_CONTRADICTION pairs: "
        f"{sum(1 for a in graph.assessments if a.relationship == ContradictionType.TRUE_CONTRADICTION)}",
        "",
        "These three are counted from this run's records; they are not research recommendations.",
    ]


def _render_falsification(graph: RunGraph) -> list[str]:
    """Counter-searches, labelled as leads rather than verdicts (P7 review P1-07).

    The wording is deliberately weaker than the data: a keyword match in a title
    or abstract is not a refutation, and the memo must not read as if the system
    had decided one.
    """
    if not graph.falsification:
        return ["Falsification was not run for this run."]
    claims_by_id = {claim.id: claim for claim in graph.claims}
    queries = sum(len(attempt.query.split(" | ")) if attempt.query else 0 for attempt in graph.falsification)
    lines = [
        f"Searched for counter-evidence to {len(graph.falsification)} supported claim(s) "
        f"(title/abstract level, {queries} queries)."
    ]
    for attempt in graph.falsification:
        claim = claims_by_id.get(attempt.claim_id)
        label = _render_text(claim.text) if claim is not None else attempt.claim_id
        lines.append(
            f"- {label} — {len(attempt.query.split(' | ')) if attempt.query else 0} quer(ies), "
            f"{attempt.candidates_seen} new candidate(s), {len(attempt.leads)} lead(s)"
        )
        for lead in attempt.leads:
            matched = ", ".join(lead.get("matched") or []) or "keyword"
            lines.append(f"  - [{lead.get('title')}]({lead.get('url')}) — matched: {matched} ({lead.get('basis')})")
    lines.append("Leads are keyword matches, not verdicts: read the paper before calling a claim refuted.")
    return lines


def render_memo(graph: RunGraph) -> str:
    lines: list[str] = []
    lines.append("# Research Question")
    lines.append("")
    lines.append(graph.question_text)
    lines.append("")
    lines.append("# Executive Conclusion")
    supported = [c for c in graph.claims if c.status == ClaimStatus.SUPPORTED]
    unsupported = [c for c in graph.claims if c.status != ClaimStatus.SUPPORTED]
    lines.append("")
    # "N local source(s)" is true for the slice (every listed file was parsed) and
    # false for a live run, where the list holds everything discovery verified but
    # only the fetched few were read. Saying "verified ... of which M were read"
    # keeps the count and the claim from contradicting each other.
    if graph.discovery_stats:
        read = graph.fetch_stats.get("fetched", 0)
        lines.append(
            f"This memo reports {len(graph.claims)} claims synthesized from {len(graph.sources)} verified "
            f"source(s), of which {read} were read in full, and {len(graph.evidence)} evidence objects. "
            f"{len(supported)} claim(s) are supported by direct evidence; {len(unsupported)} claim(s) are "
            "marked unsupported/uncertain."
        )
    else:
        lines.append(
            f"This memo reports {len(graph.claims)} claims synthesized from {len(graph.sources)} local source(s) "
            f"and {len(graph.evidence)} evidence objects. {len(supported)} claim(s) are supported by direct "
            f"evidence; {len(unsupported)} claim(s) are marked unsupported/uncertain."
        )
    lines.append("")
    lines.append("# Scope and Search Strategy")
    lines.append("")
    lines.extend(_render_scope(graph))
    lines.append("")
    lines.append("# Key Findings")
    lines.append("")
    for i, claim in enumerate(graph.claims, start=1):
        lines.append(f"## Finding {i}")
        lines.append("")
        lines.append(f"**Claim:** {_render_text(claim.text)}")
        lines.append("")
        lines.append(f"- Scope: {claim.scope or 'undetermined'}")
        if claim.conditions:
            lines.append(f"- Conditions: {', '.join(claim.conditions)}")
        lines.append(f"- Grounding: {_grounding_of(claim, graph)}")
        lines.append(f"- Status: {claim.status.value} · Confidence: {_confidence_of(claim)}")
        lines.append("")
        lines.append("**Evidence:**")
        supporting = graph.supports.get(claim.id, [])
        if supporting:
            for ev in supporting:
                lines.append(
                    f"- {_render_text(ev.text)}  _(source {ev.source_version_id}; {_location(ev)})_"
                    f"{_quant_suffix(graph.quantitative.get(ev.id, []))}"
                )
        else:
            lines.append("- _None._")
        counter = graph.counterevidence.get(claim.id, [])
        if counter:
            lines.append("")
            lines.append("**Counterevidence:**")
            for ev in counter:
                lines.append(f"- {_render_text(ev.text)}  _(source {ev.source_version_id}; {_location(ev)})_")
        lines.append("")
    lines.extend(_render_kept_separate(graph.claims))
    lines.extend(_render_quantitative_section(graph))
    lines.extend(_render_methods_section(graph))
    lines.extend(_render_contradictions(graph))
    lines.append("# Uncertainty")
    lines.append("")
    unsupported_texts = [c.text for c in unsupported]
    if unsupported_texts:
        for t in unsupported_texts:
            lines.append(f"- Unsupported/uncertain: {t}")
    else:
        lines.append("- No unsupported claims detected.")
    lines.append("")
    # Between Uncertainty and Gaps: it belongs with what the system does *not*
    # know, not with what it recommends reading next.
    lines.append("# Falsification")
    lines.append("")
    lines.extend(_render_falsification(graph))
    lines.append("")
    lines.append("# Candidate Research Gaps")
    lines.append("")
    lines.extend(_render_gaps(graph))
    lines.append("")
    lines.append("# Sources")
    lines.append("")
    for sv in graph.sources:
        location = sv.local_path or sv.url or "no location"
        # A preview is not a read: saying so here is what keeps "1 of 54 read"
        # from silently including papers whose text was never chunked.
        # `getattr` because this renderer is also handed lighter graph stand-ins in
        # tests; a missing preview field must not turn a memo into a crash.
        if getattr(sv, "preview_path", None) and not sv.local_path:
            location = f"{location} (preview only: {sv.preview_path})"
        lines.append(f"- {sv.title} ({sv.source_type.value}) — {location}")
    return "\n".join(lines) + "\n"


def build_memo_from_run(session: Session, run_id: str) -> str | None:
    graph = collect_run_graph(session, run_id)
    if graph is None:
        return None
    return render_memo(graph)


def _conclusion_prose(graph: RunGraph) -> str:
    """Body between ``# Executive Conclusion`` and the next heading.

    Read straight off ``render_memo`` so the sidecar cannot drift from the prose
    the memo actually prints; ``render_memo`` itself is left byte-identical.
    """
    memo = render_memo(graph)
    lines = memo.splitlines()
    start = next(i for i, line in enumerate(lines) if line.strip() == "# Executive Conclusion")
    end = next(
        (i for i in range(start + 1, len(lines)) if lines[i].startswith("# ")),
        len(lines),
    )
    return " ".join(" ".join(lines[start + 1 : end]).split())


def collect_conclusion_basis(graph: RunGraph) -> dict:
    """Conclusion prose -> SUPPORTED claim sidecar, independent of memo bytes.

    The conclusion is aggregated count prose (two sentences in both branches),
    so there is no per-sentence claim mapping to recover; each sentence carries
    the run's SUPPORTED claim ids, ordered by the stable content key.
    """
    prose = _conclusion_prose(graph)
    supported = [c for c in graph.claims if c.status == ClaimStatus.SUPPORTED]
    supported_ids = sorted(
        (c.id for c in supported),
        key=lambda cid: _claim_content_key(graph, cid),
    )
    sentences: list[dict[str, Any]] = []
    for raw in prose.split(". "):
        text = raw.strip()
        if not text:
            continue
        if text.endswith("."):
            text = text[:-1]
        text = " ".join(text.split())
        sentences.append({"text": text, "claim_ids": list(supported_ids)})
    return {
        "sentences": sentences,
        "claim_count": len(graph.claims),
        "supported_count": len(supported),
    }


def record_conclusion_basis(session: Session, run_id: str, graph: RunGraph) -> dict:
    """Persist one idempotent ``CONCLUSION_BASIS`` event for the run.

    The sidecar event lives in the event log, never in the memo text; a second
    call for the same run returns the stored payload instead of writing again.
    """
    repo = SqlEventRepository(session)
    existing = [
        event
        for event in repo.list_by_run(run_id)
        if event.event_type == EventType.CONCLUSION_BASIS
    ]
    if existing:
        return dict(existing[-1].payload)
    basis = collect_conclusion_basis(graph)
    repo.create(
        ResearchEvent(
            run_id=run_id,
            event_type=EventType.CONCLUSION_BASIS,
            message="conclusion -> claim basis sidecar",
            payload=basis,
        )
    )
    return basis


def inspect_claim(session: Session, run_id: str, claim_id: str) -> dict | None:
    """Expose the full trace chain for one claim (invariant 2.2):
    claim -> relation -> evidence -> source version -> location."""
    graph = collect_run_graph(session, run_id)
    if graph is None:
        return None
    claim = next((c for c in graph.claims if c.id == claim_id), None)
    if claim is None:
        return None
    supports = graph.supports.get(claim_id, [])
    sources_by_id = {s.id: s for s in graph.sources}
    chain = []
    for ev in supports:
        sv = sources_by_id.get(ev.source_version_id)
        chain.append(
            {
                "evidence_id": ev.id,
                "evidence_text": ev.text,
                "source_version_id": ev.source_version_id,
                "source_title": sv.title if sv else None,
                "source_location": _location(ev),
                "chunk_id": ev.chunk_id,
                "section": ev.section,
                "page_label": ev.page_label,
                "page_index": ev.page_index,
                "char_range": [ev.char_start, ev.char_end]
                if ev.char_start is not None and ev.char_end is not None
                else None,
                "content_hash": ev.content_hash,
                "quantitative": [
                    {
                        "dataset": fact.dataset,
                        "metric": fact.metric,
                        "value": fact.value,
                        "delta": fact.delta,
                        "comparator_value": fact.comparator_value,
                        "unit": fact.unit,
                    }
                    for fact in graph.quantitative.get(ev.id, [])
                ],
                "local_path": sv.local_path if sv else None,
            }
        )
    return {
        "claim_id": claim.id,
        "claim_text": claim.text,
        "status": claim.status.value,
        "confidence": claim.confidence_label.value,
        "scope": claim.scope,
        "conditions": claim.conditions,
        "identity_key": claim.identity_key,
        "grounding": _grounding_of(claim, graph),
        "contradictions": [
            {
                "claim_id": other_id,
                "relationship": item.relationship.value,
                "explanation": item.explanation,
                "confidence": item.confidence_label.value,
            }
            for item in graph.assessments
            for other_id in (
                [item.claim_b_id]
                if item.claim_a_id == claim_id
                else [item.claim_a_id]
                if item.claim_b_id == claim_id
                else []
            )
        ],
        "chain": chain,
    }

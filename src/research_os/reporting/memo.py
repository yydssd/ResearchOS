"""Markdown research memo (plan §18).

The memo is derived from the persisted graph — question, sources, evidence,
claims, and claim-evidence relations — so every major finding keeps its
provenance chain.
"""

from __future__ import annotations

import hashlib
import math
import re
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy.orm import Session

from research_os.domain.enums import (
    ClaimStatus,
    ContradictionType,
    EventType,
    EvidenceRelation,
    EvidenceType,
    FailureType,
)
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
from research_os.research.table_evidence import identify_noise_sigma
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
    # Tables that were present but yielded no numeric row. Kept separate from
    # "no table at all", because the facts exist on the page and the reader is
    # owed an explicit "not extracted" rather than a silent zero.
    table_gaps: list[dict] = field(default_factory=list)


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


def _table_gaps(session: Session, run_id: str) -> list[dict]:
    """Tables the extractor saw but could not turn into rows, from run events."""
    gaps: list[dict] = []
    seen: set[tuple[str, tuple[str, ...]]] = set()
    for event in SqlEventRepository(session).list_by_run(run_id):
        if event.event_type != EventType.FAILURE:
            continue
        if event.failure_type != FailureType.TABLE_UNPARSEABLE:
            continue
        payload = dict(event.payload or {})
        key = (str(payload.get("table", "")), tuple(payload.get("notes") or []))
        if key in seen:
            continue
        seen.add(key)
        gaps.append(payload)
    return gaps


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
        table_gaps=_table_gaps(session, run_id),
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


def _unit_suffix(unit: str | None) -> str:
    if unit == "dB":
        return " dB"
    if unit == "percent":
        return "%"
    return f" {unit}" if unit else ""


def _format_fact_value(fact: QuantitativeEvidence, *, with_metric: bool = True) -> str:
    """Render one numeric fact, including the metric-less delta rows (P4 spec §7).

    A delta row has no metric and often no absolute value: it records "a 0.11 dB
    improvement", which is a gain, not a measurement on a dataset.
    """
    unit = _unit_suffix(fact.unit)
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


_LOWER_IS_BETTER = (
    "runtime",
    "latency",
    "time",
    "memory",
    "params",
    "parameters",
    "flops",
    "cost",
    "error",
    "loss",
    "rmse",
    "mae",
    "fid",
    "fvd",
    "wer",
    "eer",
)
_METRIC_STOP_TOKENS = {"the", "of", "on", "in", "and", "for", "with", "average", "mean", "y", "ms"}


def _metric_tokens(name: str | None) -> set[str]:
    tokens = set(re.findall(r"[a-z0-9]+", (name or "").lower()))
    return {token for token in tokens if len(token) > 1 and token not in _METRIC_STOP_TOKENS}


def _table_facts(graph: RunGraph) -> list[QuantitativeEvidence]:
    return [
        fact
        for facts in graph.quantitative.values()
        for fact in facts
        if fact.table and fact.value is not None
    ]


def _fact_number(fact: QuantitativeEvidence) -> str:
    unit = "%" if fact.unit in {"%", "percent"} else f" {fact.unit}" if fact.unit else ""
    return f"{fact.value:g}{unit}"


def _table_method(fact: QuantitativeEvidence) -> str:
    return (fact.method or fact.row or "").strip()


def _group_table_facts(
    facts: list[QuantitativeEvidence],
) -> dict[tuple[str, str], dict[str, list[QuantitativeEvidence]]]:
    """(table, metric) -> method -> every matching fact.

    The same metric can appear once per dataset column ("Snow100K", "Average").
    Keeping the list lets the answer pick the average column when the question
    asks for it instead of silently taking whichever cell came last.
    """
    groups: dict[tuple[str, str], dict[str, list[QuantitativeEvidence]]] = {}
    for fact in facts:
        method = _table_method(fact)
        if not method:
            continue
        key = (fact.table or "", fact.column or fact.metric or "")
        groups.setdefault(key, {}).setdefault(method, []).append(fact)
    return groups


def _lower_is_better(metric: str) -> bool:
    return any(token in _metric_tokens(metric) for token in _LOWER_IS_BETTER)


def _choose_fact(candidates: list[QuantitativeEvidence], wants_average: bool) -> QuantitativeEvidence:
    if wants_average:
        average = [
            fact for fact in candidates if (fact.dataset or "").lower() in {"average", "avg"}
        ]
        if average:
            return average[0]
    without_dataset = [fact for fact in candidates if not fact.dataset]
    if without_dataset:
        return without_dataset[0]
    return sorted(candidates, key=lambda fact: (fact.dataset or "", fact.col_index or 0))[0]


def _choose_methods(
    methods: set[str], question: str, common: set[str]
) -> list[str]:
    """Prefer the two methods the question names; otherwise the first two."""
    tokens = _metric_tokens(question)
    def explicitly_named(method: str) -> bool:
        name = method.rstrip(" †‡*∗")
        return bool(name and re.search(rf"(?<![\w+-]){re.escape(name)}(?![\w+-])", question, re.I))

    exact = sorted(method for method in methods if explicitly_named(method))
    if len(exact) >= 2:
        return exact[:2]
    scored = sorted(
        methods,
        key=lambda method: (not explicitly_named(method), -len(_metric_tokens(method) & tokens), method),
    )
    named = [method for method in scored if _metric_tokens(method) & tokens]
    if len(named) >= 2:
        return named[:2]
    if len(common) >= 2:
        return sorted(common)[:2]
    return sorted(methods)[:2]


def has_table_facts(graph: RunGraph) -> bool:
    """True when at least one parsed table cell can answer a comparison."""
    return bool(_table_facts(graph))


def question_asks_for_table(graph: RunGraph) -> bool:
    """True when the question names a metric found in the tables, or asks for a
    comparison. The memo uses this gate so an insufficient table answer is still
    printed; the brief additionally requires two methods to compare."""
    if not has_table_facts(graph):
        # A table that exists but yielded no row still owes the reader the gap,
        # but only when the question asked for a comparison. Otherwise the block
        # would appear on every paper with an unparsed table.
        return bool(graph.table_gaps) and bool(
            re.search(
                r"(?i)\b(?:compar\w*|better|faster|slower|outperform\w*|beat|versus|vs\.?)\b",
                graph.question_text,
            )
        )
    if re.search(
        r"(?i)\b(?:compar\w*|better|faster|slower|outperform\w*|beat|versus|vs\.?)\b",
        graph.question_text,
    ):
        return True
    question_tokens = _metric_tokens(graph.question_text)
    if not question_tokens:
        return False
    groups = _group_table_facts(_table_facts(graph))
    return any(_metric_tokens(metric) & question_tokens for (_, metric) in groups)


def has_question_table_answer(graph: RunGraph) -> bool:
    """True when the question names a metric that at least two methods share.

    The full memo shows the table block whenever the question asks for a table
    metric (or a comparison); the brief only shows it when the question actually
    asks for one of those metrics and there is something to compare, otherwise
    every table-heavy paper would carry an unrelated comparison.
    """
    if not question_asks_for_table(graph):
        return False
    groups = _group_table_facts(_table_facts(graph))
    if re.search(
        r"(?i)\b(?:compar\w*|better|faster|slower|outperform\w*|beat|versus|vs\.?)\b",
        graph.question_text,
    ):
        return any(len(methods) >= 2 for methods in groups.values())
    question_tokens = _metric_tokens(graph.question_text)
    return any(
        _metric_tokens(metric) & question_tokens and len(methods) >= 2
        for (_, metric), methods in groups.items()
    )


def _named_table_datasets(facts: list[QuantitativeEvidence], question: str) -> set[str]:
    names = {(fact.dataset or "").strip().casefold() for fact in facts}
    return {name for name in names if name and name not in {"average", "avg", "overall", "mean"} and
            re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", question, re.I)}


_TRAIN_CUE = re.compile(r"\b(?:trained|training|train)\s+on\s+(?:the\s+)?", re.I)
_TRAIN_CUE_ZH = re.compile(r"\u5728\s*([^,\u3002\uff0c\uff1b;]{1,45}?)\s*\u4e0a\u8bad\u7ec3")


_DIRECTED_DATASETS = re.compile(r"(?<![\w.-])([\w][\w.-]*)\s*(?:\u2192|->)\s*([\w][\w.-]*)(?![\w.-])")


def _training_request(
    facts: list[QuantitativeEvidence], question: str,
) -> tuple[bool, set[str], str]:
    """Separate a named training scope from the requested test dataset."""
    directed = list(_DIRECTED_DATASETS.finditer(question))
    if directed:
        requested = {(m[1].casefold(), m[2].casefold()) for m in directed}
        established = {((f.train_dataset or "").strip().casefold(), (f.dataset or "").strip().casefold())
                       for f in facts if f.train_dataset and f.dataset}
        if len(requested) != 1 or not requested <= established:
            return True, set(), question
        question = _DIRECTED_DATASETS.sub(lambda m: f"trained on {m[1]}, tested on {m[2]}", question)
    cues = list(_TRAIN_CUE.finditer(question))
    zh = list(_TRAIN_CUE_ZH.finditer(question))
    if not cues and not zh:
        return False, set(), question
    names = sorted({f.train_dataset.strip().casefold() for f in facts if f.train_dataset},
                   key=lambda name: (-len(name), name))
    selected: set[str] = set()
    spans = []
    for cue in cues:
        tail = question[cue.end():]
        match = next((m for n in names if (m := re.match(rf"{re.escape(n)}(?![\w+-])", tail, re.I))), None)
        if match is None:
            return True, set(), question
        end = cue.end() + match.end()
        # An explicit list is not a request to pick its first condition.
        if any(re.match(rf"\s*(?:[,/]|\band\b|\bor\b|\bversus\b)\s*(?:the\s+)?"
                        rf"{re.escape(n)}(?![\w+-])", question[end:], re.I) for n in names):
            return True, set(), question
        selected.add(match[0].casefold())
        spans.append((cue.start(), end))
    for item in zh:
        name = item[1].strip().removesuffix("\u6570\u636e\u96c6").strip().casefold()
        if name not in names:
            return True, set(), question
        selected.add(name)
        spans.append(item.span())
    for start, end in sorted(spans, reverse=True):
        question = question[:start] + " " + question[end:]
    return True, selected, question


def _explicit_test_dataset_missing(facts: list[QuantitativeEvidence], question: str) -> bool:
    # A request that names an unknown test set must not fall back to a known one.
    cues = re.finditer(
        r"\b(?:tested|testing|evaluated)\s+on\s+(?:the\s+)?|\u6d4b\u8bd5\u96c6\s*(?:\u4e3a|\u662f|[:=\uff1a])\s*", question, re.I,
    )
    names = {(f.dataset or "").strip() for f in facts} - {""}
    return any(not any(re.match(rf"{re.escape(name)}(?![\w+-])", question[cue.end():], re.I)
                       for name in names) for cue in cues)


def asks_for_parameter_psnr(question: str) -> bool:
    """Recognize the two axes independently, even when a run found neither."""
    return bool(
        re.search(r"\b(?:params?|parameters?)\b|参数", question, re.IGNORECASE)
        and re.search(r"\bPSNR(?:-Y)?\b", question, re.IGNORECASE)
    )


def render_parameter_psnr_answer(graph: RunGraph | None, question: str) -> list[str] | None:
    """Answer only from an exact pair of method rows in a named source table.

    Row alignment, dataset, column, units and qualifiers are checked before
    comparing. Table facts are observations, not synthesized report claims.
    There is no zero-shot equivalence across papers or definition of a
    'competitive' drop hidden in this renderer.
    """
    if not asks_for_parameter_psnr(question):
        return None
    facts = _table_facts(graph) if graph is not None else []
    param_names = {"param", "params", "parameter", "parameters", "parameter count"}

    def metric(fact: QuantitativeEvidence) -> str:
        return (fact.metric or "").strip().lower()

    parameters = [fact for fact in facts if metric(fact) in param_names]
    quality = [fact for fact in facts if metric(fact) in {"psnr", "psnr-y"}]
    if re.search(r"\bpsnr-y\b", question, re.I):
        quality = [fact for fact in quality if metric(fact) == "psnr-y"]
    asks_sigma, sigma = identify_noise_sigma(question)
    if asks_sigma:
        quality = [fact for fact in quality if sigma is not None and fact.noise_sigma == sigma]
    asks_train, train, data_question = _training_request(facts, question)
    if asks_train:
        if len(train) != 1:
            return ["**Answer: Insufficient evidence.** No unique verified training dataset matches the request."]
        quality = [fact for fact in quality if _fact_train(fact) in train]
    if _explicit_test_dataset_missing(facts, data_question):
        return ["**Answer: Insufficient evidence.** No verified table matches the requested test dataset."]
    named = _named_table_datasets(facts, data_question)
    if named:
        quality = [fact for fact in quality if (fact.dataset or "").strip().casefold() in named]
    if not parameters or not quality:
        missing = " and ".join(
            axis for axis, present in [("parameter counts", parameters), ("PSNR readings", quality)] if not present
        )
        return [
            f"**Answer: Insufficient evidence.** The extracted tables lack {missing} needed for the joint comparison.",
            "Neither metric on its own answers whether an all-in-one model retains quality while using fewer parameters.",
        ]

    methods = {}
    for fact in parameters + quality:
        method = fact.method
        if not method or len(method.strip()) < 2:
            continue
        match = re.search(rf"(?<![\w-]){re.escape(method.strip())}(?![\w-])", question, re.I)
        if match:
            methods[method.strip().casefold()] = match.start()
    if len(methods) != 2:
        return [
            "**Answer: Insufficient evidence for a class-wide conclusion.**",
            "The extracted values do not establish which single-task baseline and all-in-one model form a controlled pair.",
        ]

    first, second = sorted(methods, key=methods.__getitem__)
    assert graph is not None  # facts always came from this graph
    evidence = {row.id: row for row in graph.evidence}
    sources = {source.id for source in graph.sources if source.verified}
    rows: dict[tuple[str, str, str], dict[str, list[QuantitativeEvidence]]] = {}
    for fact in parameters + quality:
        row = evidence.get(fact.evidence_id)
        method = (fact.method or "").strip().casefold()
        if (
            row is None or row.evidence_type != EvidenceType.TABLE
            or row.source_version_id not in sources or not row.chunk_id
            or row.table != fact.table or method not in methods
            or (row.page_label is None and row.page_index is None)
            or row.char_start is None or row.char_end is None or row.char_end <= row.char_start
            or fact.row_index is None or fact.col_index is None
            or fact.marker or fact.footnote or fact.comparator is not None
            or fact.delta is not None or fact.value is None or not math.isfinite(fact.value)
        ):
            continue
        key = (row.source_version_id, row.chunk_id, fact.table or "")
        rows.setdefault(key, {}).setdefault(method, []).append(fact)

    def dataset(fact: QuantitativeEvidence) -> str:
        return (fact.dataset or "").strip().casefold()

    def unit(fact: QuantitativeEvidence) -> str:
        return (fact.unit or "").strip().casefold()

    def column(fact: QuantitativeEvidence) -> tuple:
        return (metric(fact), fact.col_index, dataset(fact), unit(fact),
                fact.protocol, fact.noise_sigma, _fact_train(fact) or None)

    def on_row(items: list[QuantitativeEvidence]) -> dict[tuple, QuantitativeEvidence]:
        # The same model label can appear twice for different checkpoints or
        # settings. Avoid picking one when row identity is ambiguous.
        if len({(item.evidence_id, item.row_index) for item in items}) != 1:
            return {}
        result = {column(item): item for item in items}
        return result if len(result) == len(items) else {}

    lines: list[str] = []
    for (source, _chunk, table), per_method in sorted(rows.items()):
        left = on_row(per_method.get(first, []))
        right = on_row(per_method.get(second, []))
        shared = left.keys() & right.keys()
        for key in sorted(shared, key=lambda entry: entry[:4]):
            psnr, _, data, psnr_unit, protocol, noise_sigma, train_dataset = key
            if psnr not in {"psnr", "psnr-y"} or data in {"", "average", "avg", "overall", "mean"}:
                continue
            if psnr_unit not in {"db", ""}:
                continue
            params = [
                k for k in shared
                if k[0] in param_names and k[2] in {"", data}
                and k[3] in {"k", "m", "g", "parameters", "params", "count"}
                and (k[4] is None or k[4] == protocol)
                and (k[5] is None or k[5] == noise_sigma)
                and (k[6] is None or k[6] == train_dataset)
            ]
            if len(params) != 1:
                continue
            a, b = left[key], right[key]
            pa, pb = left[params[0]], right[params[0]]
            if min(pa.value, pb.value) <= 0 or min(a.value, b.value) <= 0:
                continue
            delta = a.value - b.value
            if pa.value >= pb.value:
                verdict = f"{a.method} does not reduce parameters relative to {b.method} in this comparison."
            elif delta >= 0:
                verdict = f"{a.method} uses fewer parameters without a lower {psnr.upper()} in this comparison."
            else:
                verdict = (
                    f"{a.method} uses fewer parameters but has lower {psnr.upper()}; "
                    "whether that loss is competitive requires an explicit tolerance."
                )
            row_a, row_b = evidence[a.evidence_id], evidence[b.evidence_id]
            if (row_a.page_label, row_a.page_index) != (row_b.page_label, row_b.page_index):
                continue
            location = row_a.page_label or f"page {row_a.page_index + 1}"
            scope_label = _fact_dataset(a)
            lines.append(
                f"- {scope_label}, {table}, {location} (source version {source}): "
                f"{a.method} {_fact_number(pa)} / {_fact_number(a)} vs "
                f"{b.method} {_fact_number(pb)} / {_fact_number(b)} "
                f"(Params / {psnr.upper()}). {verdict} "
                f"_(table evidence \u0060{row_a.id}\u0060, \u0060{row_b.id}\u0060; "
                f"row offsets {row_a.char_start}:{row_a.char_end}, {row_b.char_start}:{row_b.char_end})_"
            )

    if not lines:
        return [
            "**Answer: Insufficient evidence.** No traceable pair provides both parameter counts and "
            "the same PSNR metric on one dataset under the same reported table conditions.",
            "Do not combine numbers from different papers, tables, columns, or qualified rows.",
        ]
    limit = 4
    return [
        "**Answer: The two metrics are comparable only in the source-local settings below.** "
        "It does not establish an all-in-one advantage in general.",
        "",
        *lines[:limit],
        *([f"- {len(lines) - limit} additional comparable settings are available in Table Evidence."] if len(lines) > limit else []),
    ]


def _scoped_reporting_disagreements(
    graph: RunGraph, facts: list[QuantitativeEvidence], pair: list[str],
) -> list[str]:
    """Report divergent source values without assuming identical protocols."""
    evidence = {ev.id: ev for ev in graph.evidence}
    sources = {source.id: source for source in graph.sources}
    question_metrics = _metric_tokens(graph.question_text)
    pairs = set(pair)
    if any(not re.search(
        rf"(?<![\w+-]){re.escape(name.rstrip(' \u2020\u2021*\u2217'))}(?![\w+-])",
        graph.question_text, re.I,
    ) for name in pair):
        return []

    observations: dict[tuple, list[tuple[QuantitativeEvidence, Evidence, SourceVersion]]] = {}
    slots: dict[tuple, set[str]] = {}
    for f in facts:
        method = _table_method(f)
        key = (
            (f.dataset or "").strip().casefold(), f.noise_sigma, _fact_train(f),
            (f.metric or "").strip().casefold(), (f.unit or "").strip().casefold(),
            f.protocol or "", f.marker or "", f.footnote or "",
        )
        ev = evidence.get(f.evidence_id)
        source = sources.get(ev.source_version_id) if ev else None
        if (method not in pairs or not key[0] or key[1] is None
                or not key[4] or not (_metric_tokens(key[3]) & question_metrics)
                or f.value is None or not math.isfinite(f.value) or f.delta is not None
                or ev is None or ev.evidence_type != EvidenceType.TABLE or source is None
                or not source.work_id or not ev.chunk_id or not ev.page_label
                or ev.table != f.table or not ev.table or f.col_index is None
                or ev.char_start is None or ev.char_end is None or not 0 <= ev.char_start < ev.char_end):
            continue
        observations.setdefault((method, key), []).append((f, ev, source))
        slot = (key, source.id, ev.chunk_id, ev.page_label, ev.table, f.col_index)
        slots.setdefault(slot, set()).add(method)
    # At least one source must physically compare the named pair. A shared
    # dataset and noise level alone are not enough to fabricate a comparison.
    anchors = {slot[:2] for slot, methods in slots.items() if pairs <= methods}

    def different_work(a: SourceVersion, b: SourceVersion) -> bool:
        return (
            a.work_id != b.work_id
            and not (a.doi and b.doi and a.doi.casefold() == b.doi.casefold())
            and not (a.arxiv_id and b.arxiv_id
                     and re.sub(r"v\d+$", "", a.arxiv_id) == re.sub(r"v\d+$", "", b.arxiv_id))
        )

    rows = set()
    for (method, key), observed in observations.items():
        for i, (first, ev_a, src_a) in enumerate(observed):
            for second, ev_b, src_b in observed[i + 1:]:
                if ((key, src_a.id) not in anchors and (key, src_b.id) not in anchors
                        or not different_work(src_a, src_b)
                        or math.isclose(first.value, second.value, rel_tol=0, abs_tol=1e-9)):
                    continue
                values = sorted(
                    (f"{source.title or source.id} ({ev.page_label}, {ev.table}) "
                     f"{_fact_number(fact)} _(evidence `{ev.id}`)_")
                    for fact, ev, source in ((first, ev_a, src_a), (second, ev_b, src_b))
                )
                rows.add(
                    f"- Source disagreement for {method}, {first.metric} "
                    f"({_fact_dataset(first)}): {'; '.join(values)}."
                )
    return sorted(rows)


def render_table_answer(graph: RunGraph) -> list[str]:
    """Answer the question from table rows, or say explicitly that it cannot.

    The point is not to summarize the table: it is to state whether the requested
    comparison holds. "Faster but less accurate" is a valid answer; silently
    printing two numbers and letting the reader assume both point the same way
    is not.
    """
    lines = ["# Table Answer", ""]
    facts = _table_facts(graph)
    if not facts:
        lines.append(
            "- 不足以判断：解析出的来源里没有可用的表格数值。"
            if graph.table_gaps
            else "- 不足以判断：解析出的来源里没有表格数值。"
        )
        for gap in graph.table_gaps:
            label = gap.get("table", "unknown table")
            lines.append(f"- 表格 {label} 存在，但未能解析出行列数值，因此缺证。")
        lines.append("")
        return lines

    asks_sigma, sigma = identify_noise_sigma(graph.question_text)
    if asks_sigma:
        facts = [f for f in facts if sigma is not None and f.noise_sigma == sigma]
        if not facts:
            return [*lines, "- Cannot compare: no verified values at the requested noise level.", ""]
    all_facts = _table_facts(graph)
    asks_train, train, data_question = _training_request(all_facts, graph.question_text)
    if asks_train:
        if len(train) != 1:
            return [*lines, "- Cannot compare: no unique verified training dataset matches the request.", ""]
        facts = [f for f in facts if _fact_train(f) in train]
        if not facts:
            return [*lines, "- Cannot compare: no values meet the requested training and noise settings.", ""]
    if _explicit_test_dataset_missing(all_facts, data_question):
        return [*lines, "- Cannot compare: no verified table matches the requested test dataset.", ""]
    named = _named_table_datasets(all_facts, data_question)
    if len(named) > 1:
        return [*lines, "- Cannot compare: choose a single dataset for a column-specific comparison.", ""]
    if named:
        facts = [f for f in facts if (f.dataset or "").strip().casefold() in named]
        if not facts:
            why = (
                "for the requested training and test datasets" if asks_train
                else "at the requested noise level" if asks_sigma else "for the requested test dataset"
            )
            return [*lines, f"- Cannot compare: no verified values {why}.", ""]
    groups = _group_table_facts(facts)
    question_tokens = _metric_tokens(graph.question_text)
    requested = [
        key for key, methods in groups.items() if _metric_tokens(key[1]) & question_tokens and len(methods) >= 2
    ]
    if not requested:
        requested = [key for key, methods in groups.items() if len(methods) >= 2]
    if not requested:
        lines.append("- 不足以判断：每项指标只对应一个方法，无法构成比较。")
        for key, methods in sorted(groups.items()):
            lines.append(f"- {key[1] or '未命名指标'}：只有 {', '.join(sorted(methods))}。")
        lines.append("")
        return lines

    common: set[str] = set.intersection(*(set(groups[key]) for key in requested))
    chosen = _choose_methods(set().union(*(set(groups[key]) for key in requested)), graph.question_text, common)
    if len(chosen) < 2:
        lines.append("- 不足以判断：没有两个方法同时出现在所需指标上。")
        lines.append("")
        return lines

    if named and asks_sigma:
        disagreements = _scoped_reporting_disagreements(graph, facts, chosen)
        if disagreements:
            return [*lines, *disagreements,
                    "- Cannot declare a winner: the sources report different values under the named conditions; "
                    "an identical experimental protocol has not been established.", ""]

    wants_average = "average" in graph.question_text.lower() or "avg" in graph.question_text.lower()
    compared: list[
        tuple[str, str, str, str, QuantitativeEvidence, QuantitativeEvidence]
    ] = []
    evidence_by_id = {ev.id: ev for ev in graph.evidence}
    def source_scope(fact: QuantitativeEvidence) -> tuple[str | None, ...] | None:
        ev = evidence_by_id.get(fact.evidence_id)
        if ev is None:
            return None
        return ev.source_version_id, ev.chunk_id, ev.page_label

    for key in sorted(requested):
        table, metric = key
        methods = groups[key]
        if not all(method in methods for method in chosen):
            continue
        first, second = chosen[0], chosen[1]
        figure_a = _choose_fact(methods[first], wants_average)
        figure_b = _choose_fact(methods[second], wants_average)
        if figure_a.unit and figure_b.unit and figure_a.unit != figure_b.unit:
            lines.append(f"- 不足以判断：{metric} 的两个值单位不同（{figure_a.unit} vs {figure_b.unit}）。")
            continue
        # Same table and same metric is not yet the same condition. A table whose
        # columns are datasets (Snow100K / Average) can hold one method on the
        # first column and the other on the second; comparing those two numbers
        # would report a tradeoff that no row ever measured.
        if (
            figure_a.dataset
            and figure_b.dataset
            and figure_a.dataset.lower() != figure_b.dataset.lower()
        ):
            lines.append(
                f"- 不足以判断：{metric} 的两个值来自不同数据集"
                f"（{figure_a.dataset} vs {figure_b.dataset}）。"
            )
            continue
        # Numeric equality or a shared benchmark does not identify a
        # physical column: repeated columns can mean different noise levels.
        # Also disallow Table 1 from two different PDFs becoming one table.
        norm_dataset = lambda fact: (fact.dataset or "").strip().casefold()
        ev_a = evidence_by_id.get(figure_a.evidence_id)
        ev_b = evidence_by_id.get(figure_b.evidence_id)
        # A repeated method on the very same column can also be measured in
        # distinct settings (for example, unmarked versus a retraining note).
        # The PDF row, not a shared method name, identifies the observation.
        ambiguous = any(
            len({
                (f.evidence_id, f.row_index, f.col_index, f.marker, f.footnote, f.protocol,
                 f.noise_sigma, _fact_train(f))
                for f in pool if norm_dataset(f) == norm_dataset(selected)
            }) > 1
            for selected, pool in ((figure_a, methods[first]), (figure_b, methods[second]))
        )
        different_table = bool(ev_a and ev_b and (
            ev_a.source_version_id != ev_b.source_version_id
            or (ev_a.chunk_id and ev_b.chunk_id and ev_a.chunk_id != ev_b.chunk_id)
            or (ev_a.page_label and ev_b.page_label and ev_a.page_label != ev_b.page_label)
        ))
        if (ambiguous or different_table or norm_dataset(figure_a) != norm_dataset(figure_b)
            or figure_a.col_index != figure_b.col_index or figure_a.protocol != figure_b.protocol
            or figure_a.noise_sigma != figure_b.noise_sigma or _fact_train(figure_a) != _fact_train(figure_b)):
            lines.append(
                f"- Cannot compare {metric}: the source table, experiment row or metric column is not uniquely aligned."
            )
            continue
        if figure_a.marker != figure_b.marker:
            # Some markers are merely attribution. Treat a marker as an
            # experimental split only when the source actually prints separate
            # observations of one same method under those row markers.
            endpoints = {figure_a.marker, figure_b.marker}
            scope = source_scope(figure_a)
            if any(
                endpoints <= {
                    f.marker for f in pool
                    if source_scope(f) == scope
                    and norm_dataset(f) == norm_dataset(figure_a)
                    and f.col_index == figure_a.col_index
                }
                for pool in methods.values()
            ):
                lines.append(f"- Cannot compare {metric}: the rows have different marked experiment settings.")
                continue
        compared.append((table, metric, first, second, figure_a, figure_b))

    if not compared:
        lines.append("- 不足以判断：所选的两个方法没有在同一张表的同一指标上同时有数值。")
        lines.append("")
        return lines

    verdicts: dict[str, int] = {}
    ties = 0
    for table, metric, first, second, figure_a, figure_b in compared:
        if figure_a.value == figure_b.value:
            ties += 1
            where = f"（{_fact_dataset(figure_a)}）" if figure_a.dataset else ""
            lines.append(
                f"- {table} · {metric}{where}：{first} {_fact_number(figure_a)} vs "
                f"{second} {_fact_number(figure_b)}；按原表报告精度持平。"
                f" _(evidence `{figure_a.evidence_id}`, `{figure_b.evidence_id}`)_"
            )
            continue
        lower = _lower_is_better(metric)
        winner = first if (figure_a.value < figure_b.value) == lower else second
        loser = second if winner == first else first
        verdicts[winner] = verdicts.get(winner, 0) + 1
        win_fact = figure_a if winner == first else figure_b
        lose_fact = figure_b if winner == first else figure_a
        delta = abs((figure_a.value or 0) - (figure_b.value or 0))
        where = f"（{_fact_dataset(win_fact)}）" if win_fact.dataset else ""
        direction = "更低" if lower else "更高"
        lines.append(
            f"- {table} · {metric}{where}：{winner} {_fact_number(win_fact)} vs "
            f"{loser} {_fact_number(lose_fact)}；{winner} {direction} {delta:g}"
            f"{' 个百分点' if win_fact.unit in {'%', 'percent'} else (' ' + win_fact.unit) if win_fact.unit else ''}。"
            f" _(evidence `{win_fact.evidence_id}`, `{lose_fact.evidence_id}`)_"
        )

    markers: dict[str, str] = {}
    for _, _, _, _, figure_a, figure_b in compared:
        for fact in (figure_a, figure_b):
            if fact.marker:
                markers[_table_method(fact)] = fact.footnote or "（脚注文字未解析）"

    asked = {metric for _, metric, *_ in compared}
    # A metric family covers its variants: if PSNR-Y was compared, a "PSNR"
    # column that only one method reports is not a missing part of the question.
    # Before this, the FReSH-IR answer printed both PSNR-Y numbers and then said
    # "insufficient: PSNR has no comparable values" in the same breath.
    asked_tokens = {token for metric in asked for token in _metric_tokens(metric)}
    # Several tables can carry the same metric under the same name; list it once.
    missing = sorted(
        {
            key[1]
            for key in groups
            if _metric_tokens(key[1]) & question_tokens
            and not (_metric_tokens(key[1]) & asked_tokens)
        }
    )
    if missing:
        lines.append(f"- 不足以判断：问题中的 {', '.join(sorted(missing))} 没有两个方法的可比数值。")

    if not verdicts:
        lines.append("- 结论：按原表报告精度，所列可比指标均持平。")
    elif ties:
        breakdown = "，".join(f"{row} 在 {count} 项领先" for row, count in sorted(verdicts.items()))
        lines.append(f"- 结论：{breakdown}，有 {ties} 项按原表报告精度持平。")
    elif len(verdicts) > 1:
        winners = ", ".join(f"{row} 在 {count} 项领先" for row, count in sorted(verdicts.items()))
        lines.append(f"- 结论：问题要求的联合比较不成立——{winners}。")
    else:
        winner = next(iter(verdicts))
        if len(compared) == 1:
            lines.append(f"- 结论：仅一项指标可比较，{winner} 在该项领先；其余不足以判断。")
        else:
            lines.append(f"- 结论：{winner} 在所有可比指标上领先。")

    if markers:
        lines.append("")
        lines.append("**Footnotes:**")
        for row, note in sorted(markers.items()):
            lines.append(f"- {row}：{note}")
    lines.append("")
    return lines


def _fact_train(fact: QuantitativeEvidence) -> str:
    return (fact.train_dataset or "").strip().casefold()


def _fact_dataset(fact: QuantitativeEvidence, default: str = "") -> str:
    dataset = fact.dataset or default
    if fact.noise_sigma is not None:
        dataset = f"{dataset} (\u03c3={fact.noise_sigma:g})"
    return f"{dataset} (trained on {fact.train_dataset})" if fact.train_dataset else dataset


def _render_table_evidence(graph: RunGraph) -> list[str]:
    lines = ["# Table Evidence", ""]
    facts = _table_facts(graph)
    if not facts:
        lines.append("- No table facts were extracted.")
        for gap in graph.table_gaps:
            label = gap.get("table", "unknown table")
            notes = "; ".join(gap.get("notes") or [])
            lines.append(f"- {label} was present but no numeric row was parsed. {notes}".rstrip())
        lines.append("")
        return lines

    lines.append(
        "Each row keeps the table, row, column, unit and footnote marker, so a number can be "
        "checked against its cell instead of against a flattened sentence."
    )
    lines.append("")
    lines.append("| Table | Row | Column | Dataset | Value | Marker | Footnote | Evidence |")
    lines.append("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for fact in sorted(facts, key=lambda f: (f.table or "", f.row_index or 0, f.col_index or 0)):
        marker = fact.marker or "—"
        footnote = fact.footnote or ("（未解析）" if fact.marker else "—")
        dataset = fact.dataset or "—"
        lines.append(
            f"| {fact.table} | {fact.row} | {fact.column} | {_fact_dataset(fact, dataset)} | {_fact_number(fact)} | "
            f"{marker} | {footnote} | {fact.evidence_id} |"
        )
    for gap in graph.table_gaps:
        label = gap.get("table", "unknown table")
        notes = "; ".join(gap.get("notes") or [])
        lines.append(f"\n- {label} was present but no numeric row was parsed. {notes}".rstrip())
    lines.append("")
    return lines


def _render_quantitative_section(graph: RunGraph) -> list[str]:
    """Group numbers by dataset+metric; ungrouped numbers invite bad comparisons."""
    lines = ["# Quantitative Evidence", ""]
    grouped: dict[tuple[str, str], list[tuple[str, QuantitativeEvidence]]] = {}
    for evidence_id, facts in graph.quantitative.items():
        for fact in facts:
            key = (_fact_dataset(fact, "unspecified"), fact.metric or fact.unit or "unspecified")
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
    total = stats.get("total_before_cap", 0)
    attempted = stats.get("evaluated", 0)
    # `judged`/`coverage` count a pair skipped for a missing dataset as judged,
    # so "Assessed N of N (coverage 100%)" could sit above zero actual relations.
    # Report what was attempted and what produced a judgment as two numbers.
    emitted = stats.get("emitted", stats.get("assessments", sum(stats.get("by_type", {}).values())))
    rate = float(stats.get("judgment_rate", emitted / total if total else 0.0))
    lines = [
        f"Attempted {attempted} of {total} candidate pairs; "
        f"{emitted} produced a judgment (judgment rate {rate:.0%})."
    ]
    reasons = (
        ("skipped_missing_dataset", "with no benchmark named"),
        ("skipped_missing_metric", "with no metric named"),
        ("skipped_missing_scope", "with neither a benchmark nor a metric"),
        ("skipped_aggregate", "with an average over tasks/settings on one side"),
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
            # "Attempted 10 of 10" followed by "nothing was comparable" would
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
        else:
            # A large block of "average over tasks" verdicts is a scope fact
            # repeated, not a list of findings. Say how many there are before the
            # list, so the reader does not mistake volume for evidence.
            averaged = sum(1 for it in items if "average over tasks/settings" in it.explanation)
            if averaged:
                lines.append(
                    f"- {averaged} of {len(items)} pair(s) differ only because one side reports "
                    "an average over tasks/settings, not a single benchmark."
                )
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


def render_memo(graph: RunGraph, *, task=None) -> str:
    # Circular at import time (`artifacts` imports RunGraph from here), so the
    # selector is pulled in at call time. The memo expands the report-selected
    # claims, not the whole ledger: after method claims were admitted the ledger
    # reached 100+ claims and one paper's memo passed half a megabyte.
    from research_os.reporting.artifacts import select_report_claims

    # The benchmark scores `render_research_report(task=...)`; the memo is what a
    # reader actually opens. Without the task the memo and the scorecard could pick
    # different 12 claims, so the artifact that was measured was not the artifact
    # that shipped (aioir_002 cf3 was in the scored report but not in its memo).
    findings = select_report_claims(graph, max_claims=12, task=task)
    lines: list[str] = []
    lines.append("# Research Question")
    lines.append("")
    lines.append(graph.question_text)
    lines.append("")
    lines.append("# Executive Conclusion")
    supported = [c for c in graph.claims if c.status == ClaimStatus.SUPPORTED]
    unsupported = [c for c in graph.claims if c.status != ClaimStatus.SUPPORTED]
    lines.append("")
    joint_answer = render_parameter_psnr_answer(graph, graph.question_text)
    if joint_answer is not None:
        lines.extend([*joint_answer, ""])
    # "N local source(s)" is true for the slice (every listed file was parsed) and
    # false for a live run, where the list holds everything discovery verified but
    # only the fetched few were read. Naming the read subset (and the metadata
    # verified total separately) keeps the count and the claim from contradicting
    # each other.
    if graph.discovery_stats:
        read = graph.fetch_stats.get("fetched", 0)
        verified = sum(1 for source in graph.sources if getattr(source, "verified", False))
        was_were = "was" if read == 1 else "were"
        lines.append(
            f"This memo expands {len(findings)} report claim(s) selected from a {len(graph.claims)}-claim ledger "
            f"synthesized from {len(graph.sources)} candidate source(s) ({verified} metadata-verified), "
            f"of which {read} {was_were} read in full, and {len(graph.evidence)} evidence objects. "
            f"{len(supported)} claim(s) are supported by direct evidence; {len(unsupported)} claim(s) are "
            "marked unsupported/uncertain."
        )
    else:
        lines.append(
            f"This memo expands {len(findings)} report claim(s) selected from a {len(graph.claims)}-claim ledger "
            f"synthesized from {len(graph.sources)} local source(s) and {len(graph.evidence)} evidence objects. "
            f"{len(supported)} claim(s) are supported by direct evidence; {len(unsupported)} claim(s) are "
            "marked unsupported/uncertain."
        )
    lines.append("")
    # A table question is answered by the cells, not by a prose claim that may
    # only cover one axis. The table block (or its explicit "insufficient"
    # message) takes the lead; the extractive statement is for everything else.
    asks_for_table = joint_answer is None and question_asks_for_table(graph)
    if findings and not asks_for_table and joint_answer is None:
        lead = findings[0]
        lines.append(
            f"**Lead statement (extractive):** {_render_text(lead.text)} "
            f"_(claim `{lead.id}`; {lead.status.value} · "
            f"{lead.confidence_label.value}; author-reported, no independent reproduction)_"
        )
        lines.append("")
    # Same gate as the briefing: a method question on a table-heavy paper must
    # not be answered with an unasked "the joint comparison does not hold".
    # Parsed cells stay in Table Evidence either way.
    if asks_for_table:
        lines.extend(render_table_answer(graph))
    lines.append("# Scope and Search Strategy")
    lines.append("")
    lines.extend(_render_scope(graph))
    lines.append("")
    lines.append("# Key Findings")
    lines.append("")
    for i, claim in enumerate(findings, start=1):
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
    lines.append("# Claim Ledger")
    lines.append("")
    lines.append(
        f"- {len(graph.claims)} claim(s) in total: {len(supported)} SUPPORTED, "
        f"{len(unsupported)} unsupported/uncertain."
    )
    lines.append(f"- Expanded above: {len(findings)} (the report selection, at most 12).")
    lines.append(
        f"- The rest remain machine-readable: `research-os claims {graph.run_id}` lists them, "
        f"`research-os inspect-claim {graph.run_id} <claim_id>` traces one."
    )
    lines.append("")
    lines.extend(_render_kept_separate(graph.claims))
    lines.extend(_render_quantitative_section(graph))
    lines.extend(_render_table_evidence(graph))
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


def build_memo_from_run(session: Session, run_id: str, *, task=None) -> str | None:
    graph = collect_run_graph(session, run_id)
    if graph is None:
        return None
    return render_memo(graph, task=task)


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
    # The lead statement is a quoted claim with its own id, not aggregated
    # conclusion prose; counting it here would inflate the coverage denominator
    # without adding a sentence that needs a claim mapping.
    body = [
        line
        for line in lines[start + 1 : end]
        if not line.strip().startswith("**Lead statement")
    ]
    joint_answer = render_parameter_psnr_answer(graph, graph.question_text)
    if joint_answer is not None:
        # Scope and table observations get their own sidecar entries below;
        # the legacy count-prose mapping must not attach every claim to them.
        first = next((i for i, line in enumerate(body) if line), len(body))
        body = body[first + len(joint_answer) :]
    return " ".join(" ".join(body).split())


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
    for line in render_parameter_psnr_answer(graph, graph.question_text) or []:
        if not line.strip():
            continue
        match = re.search(r"_\(table evidence \x60([^\x60]+)\x60, \x60([^\x60]+)\x60;", line)
        sentences.append({
            "text": line,
            "claim_ids": [],
            "basis": "quantitative_table" if match else "answer_scope",
            "evidence_ids": list(match.groups()) if match else [],
        })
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


def _trace_chain(graph: RunGraph, claim_id: str) -> list[dict[str, Any]]:
    """claim -> evidence -> source version -> location, shared by inspect paths."""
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
    return chain


def inspect_claim(session: Session, run_id: str, claim_id: str) -> dict | None:
    """Expose the full trace chain for one claim (invariant 2.2):
    claim -> relation -> evidence -> source version -> location."""
    graph = collect_run_graph(session, run_id)
    if graph is None:
        return None
    claim = next((c for c in graph.claims if c.id == claim_id), None)
    if claim is None:
        return None
    chain = _trace_chain(graph, claim_id)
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


def inspect_conclusion(session: Session, run_id: str) -> dict | None:
    """Conclusion sentence -> claim -> evidence -> source location.

    The sidecar event maps each sentence to the supported claim ids; this
    inspector resolves those ids against the persisted graph and expands every
    claim with the same chain `inspect-claim` uses. It does not invent a
    stronger conclusion than the memo printed.
    """
    graph = collect_run_graph(session, run_id)
    if graph is None:
        return None
    events = [
        event
        for event in SqlEventRepository(session).list_by_run(run_id)
        if event.event_type == EventType.CONCLUSION_BASIS
    ]
    if not events:
        return {
            "run_id": run_id,
            "question": graph.question_text,
            "status": "NOT_MEASURED",
            "conclusion": {"sentences": [], "claim_count": 0, "supported_count": 0},
            "claims": [],
            "coverage": {"sentences": 0, "sentences_with_claims": 0, "claims": 0},
        }

    payload = dict(events[-1].payload or {})
    claims_by_id = {claim.id: claim for claim in graph.claims}
    supported_ids = {
        claim.id for claim in graph.claims if claim.status == ClaimStatus.SUPPORTED
    }
    sentences: list[dict[str, Any]] = []
    linked: set[str] = set()
    for item in payload.get("sentences", []):
        raw_ids = item.get("claim_ids", [])
        ids = [
            cid
            for cid in raw_ids
            if cid in claims_by_id and cid in supported_ids
        ]
        linked.update(ids)
        sentence = {"text": item.get("text", ""), "claim_ids": ids}
        if item.get("basis") in {"quantitative_table", "answer_scope"}:
            sentence["basis"] = item["basis"]
            by_id = {row.id: row for row in graph.evidence}
            sentence["table_evidence"] = [
                {
                    "evidence_id": row.id,
                    "source_version_id": row.source_version_id,
                    "table": row.table,
                    "page_label": row.page_label,
                    "page_index": row.page_index,
                    "chunk_id": row.chunk_id,
                    "char_start": row.char_start,
                    "char_end": row.char_end,
                }
                for evidence_id in item.get("evidence_ids", [])
                if (row := by_id.get(evidence_id)) is not None
                and row.evidence_type == EvidenceType.TABLE
            ]
        sentences.append(sentence)

    ordered = sorted(linked, key=lambda cid: _claim_content_key(graph, cid))
    claims = [
        {
            "claim_id": cid,
            "claim_text": claims_by_id[cid].text,
            "status": claims_by_id[cid].status.value,
            "confidence": claims_by_id[cid].confidence_label.value,
            "chain": _trace_chain(graph, cid),
        }
        for cid in ordered
    ]
    return {
        "run_id": run_id,
        "question": graph.question_text,
        "status": "MEASURED",
        "conclusion": {
            "sentences": sentences,
            "claim_count": payload.get("claim_count", len(graph.claims)),
            "supported_count": payload.get("supported_count", len(supported_ids)),
        },
        "claims": claims,
        "coverage": {
            "sentences": len(sentences),
            "sentences_with_claims": sum(1 for item in sentences if item["claim_ids"]),
            "claims": len(claims),
        },
    }

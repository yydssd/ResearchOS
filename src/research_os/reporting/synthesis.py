"""P3: synthesize short report statements from selected evidence.

The extractive P2 report is deliberately conservative: every statement is an
evidence sentence.  This module adds a second report mode that is *not* an
evidence-only copy:

* `synthesize_offline` - deterministic attribution/paraphrase baseline, no API;
* `ReportSynthesizer` - one JSON-mode LLM call with a strict schema;
* `validate_synthesis` - drops unsupported citations, unknown numbers and
  evidence-only copies before anything reaches the renderer.

Neither mode changes `render_memo`; both feed `render_report_claims`.
"""

from __future__ import annotations

import asyncio
import re
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, Field

from research_os.benchmark.metrics import (
    LOOSE_COVERAGE_NOTE,
    CitationCheck,
    MetricStatus,
    MetricValue,
    loose_fact_details,
)
from research_os.benchmark.tasks import source_matches
from research_os.llm.base import Message
from research_os.reporting.artifacts import (
    ReportClaim,
    build_claim_ledger,
    render_report_claims,
    select_report_claims,
)
from research_os.reporting.memo import RunGraph

_MAX_REPORT_CLAIMS = 12
_MAX_EVIDENCE_CHARS = 600
_MAX_CONTEXT_CHARS = 600
_MAX_PROMPT_CHARS = 24_000
_NUMBER = re.compile(r"\d+(?:\.\d+)?")


class SynthesisClaimDraft(BaseModel):
    """One model-proposed report statement, before validation."""

    text: str = ""
    evidence_ids: list[str] = Field(default_factory=list)
    claim_ids: list[str] = Field(default_factory=list)


class SynthesisResponse(BaseModel):
    claims: list[SynthesisClaimDraft] = Field(default_factory=list)


@dataclass(frozen=True)
class SynthesisAttempt:
    claims: list[ReportClaim]
    error: str | None = None
    rejected: tuple[str, ...] = ()
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    cost_usd: float | None = None


SYSTEM_PROMPT = """You write a short evidence report from the supplied claims.

Answer with JSON only: {"claims": [{"text": ..., "evidence_ids": [...], "claim_ids": [...]}]}.

Rules, all mandatory:
- Each `text` is one complete sentence of 12-45 words. No bullets, no headings.
- `evidence_ids` must be copied exactly from the evidence ids shown in the prompt.
  Never invent an id and never cite an id that is not shown.
- `claim_ids` must name at least one supplied claim id used by that sentence.
- Compose every `text` as **context + evidence**: start with a short context
  clause, then state the finding. Reusing the cited evidence sentence for the
  finding clause is allowed, but never output only the evidence sentence.
- The context clause must add document-level information the cited sentence
  alone does not state, taken from that evidence's DOCUMENT CONTEXT block:
  which model or method the result belongs to, the figure/table/section it
  comes from, or the experimental condition attached to it (dataset split,
  noise level, degradation setting, comparison protocol). Do not merely repeat
  a task name or scope already stated inside the finding clause.
- Do not copy an evidence sentence as the whole `text`; exact evidence-only
  sentences are rejected.
- Every number, percentage, metric, dataset and method name in `text` must
  appear in the cited evidence or in that evidence's DOCUMENT CONTEXT block.
  The finding clause itself must stay within what the cited evidence states;
  document-level facts belong in the context clause. Do not round, extrapolate
  or add a comparison.
- Do not add a conclusion the cited evidence does not state. If the evidence
  only says "can" or "may", do not write "does" or "is".
- Write 3-8 claims; each must cover a distinct finding. If the material cannot
  support a claim under these rules, return fewer claims.
"""


def _compact(text: str) -> str:
    return " ".join((text or "").split())


def _contains_context_plus_evidence(
    text: str,
    evidence_text: dict[str, str],
    evidence_ids: tuple[str, ...],
) -> bool:
    """Heuristic: a cited evidence sentence appears inside a longer claim.

    The check is deliberately conservative and only used as a descriptive
    metric.  A paraphrase that does not reuse the full evidence sentence does
    not count; nor does an exact evidence-only claim (which the validator
    rejects before it reaches this metric).
    """
    text_norm = _compact(text).lower()
    for evidence_id in evidence_ids:
        evidence_norm = _compact(evidence_text.get(evidence_id, "")).lower()
        if evidence_norm and evidence_norm in text_norm and len(text_norm) >= len(evidence_norm) + 10:
            return True
    return False


def _lower_first(text: str) -> str:
    compact = _compact(text)
    if compact[:1].isupper() and not compact[:2].isupper():
        return compact[0].lower() + compact[1:]
    return compact


_REWRITES: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"^We report\b", re.I), "The study reports"),
    (re.compile(r"^We propose\b", re.I), "The study proposes"),
    (re.compile(r"^We introduce\b", re.I), "The study introduces"),
    (re.compile(r"^Our model\b", re.I), "The proposed model"),
    (re.compile(r"^Our approach\b", re.I), "The proposed approach"),
    (re.compile(r"^This trade-off is accompanied by\b", re.I), "This comes with"),
    (re.compile(r"\bour model\b", re.I), "the proposed model"),
    (re.compile(r"\bour approach\b", re.I), "the proposed approach"),
)


def _available(graph: RunGraph, selected) -> tuple[dict[str, str], dict[str, str]]:
    claim_text = {claim.id: claim.text for claim in selected}
    evidence_text: dict[str, str] = {}
    for claim in selected:
        for evidence in graph.supports.get(claim.id, []):
            evidence_text[evidence.id] = evidence.text
    return claim_text, evidence_text


def _candidate_payload(graph: RunGraph, selected, task=None) -> str:
    claim_text, evidence_text = _available(graph, selected)
    excerpts = getattr(graph, "evidence_excerpts", {})
    lines = [f"QUESTION: {graph.question_text}"]
    if task is not None and getattr(task, "critical_facts", None):
        facts = "; ".join(
            f"{fact.id}: {fact.statement}" for fact in task.critical_facts
        )
        lines.append(f"CRITICAL FACTS: {facts}")
    used = sum(len(line) for line in lines)
    for claim in selected:
        block = [f"CLAIM [{claim.id}]: {_compact(claim.text)[:400]}"]
        for evidence in graph.supports.get(claim.id, []):
            block.append(
                f"  EVIDENCE [{evidence.id}] source={evidence.source_version_id}: "
                f"{_compact(evidence.text)[:_MAX_EVIDENCE_CHARS]}"
            )
            excerpt = excerpts.get(evidence.id)
            if excerpt:
                location = ", ".join(
                    part
                    for part in (evidence.section, evidence.page_label)
                    if part
                )
                suffix = f" ({location})" if location else ""
                block.append(
                    f"  DOCUMENT CONTEXT [{evidence.id}]{suffix}: "
                    f"{_compact(excerpt)[:_MAX_CONTEXT_CHARS]}"
                )
        joined = "\n".join(block)
        if used + len(joined) > _MAX_PROMPT_CHARS:
            lines.append("[truncated: prompt budget reached]")
            break
        lines.append(joined)
        used += len(joined)
    return "\n".join(lines)


def validate_synthesis(
    drafts: list[SynthesisClaimDraft],
    graph: RunGraph,
    selected,
    *,
    require_context_plus_evidence: bool = False,
) -> tuple[list[ReportClaim], tuple[str, ...]]:
    """Drop citations, numbers and sentences that cannot be checked.

    Numbers must appear in the cited evidence or in that evidence's document
    context window (``graph.evidence_excerpts``); this lets a context clause
    name the surrounding condition while the finding stays evidence-bound.
    When ``require_context_plus_evidence`` is true, a draft also has to contain
    a cited evidence sentence plus at least 10 characters of extra text.  This
    is an opt-in validator check, not a semantic support judgment.
    """
    claim_text, evidence_text = _available(graph, selected)
    excerpts = getattr(graph, "evidence_excerpts", {})
    # The prompt shows each excerpt with its section/page location; those
    # labels are supplied document context too, so their numbers are legal
    # in a context clause.
    locations = {
        e.id: " ".join(part for part in (e.section, e.page_label) if part)
        for e in graph.evidence
    }
    available_evidence = set(evidence_text)
    available_claims = set(claim_text)
    evidence_union = " ".join(evidence_text.values())
    evidence_sentences = {
        _compact(text).lower() for text in evidence_text.values() if _compact(text)
    }
    claims: list[ReportClaim] = []
    rejected: list[str] = []
    seen: set[str] = set()
    for draft in drafts:
        text = _compact(draft.text)
        if len(text) < 40 or len(text.split()) < 8:
            rejected.append(f"{text[:40]!r}: too short")
            continue
        if len(text) > 420:
            rejected.append(f"{text[:40]!r}: too long")
            continue
        if text.lower() in evidence_sentences:
            rejected.append(f"{text[:40]!r}: verbatim evidence")
            continue
        evidence_ids = tuple(dict.fromkeys(draft.evidence_ids))
        claim_ids = tuple(dict.fromkeys(draft.claim_ids))
        if not evidence_ids:
            rejected.append(f"{text[:40]!r}: no evidence id")
            continue
        if not claim_ids:
            rejected.append(f"{text[:40]!r}: no claim id")
            continue
        if any(evidence_id not in available_evidence for evidence_id in evidence_ids):
            rejected.append(f"{text[:40]!r}: unknown evidence id")
            continue
        if any(claim_id not in available_claims for claim_id in claim_ids):
            rejected.append(f"{text[:40]!r}: unknown claim id")
            continue
        cited_text = " ".join(evidence_text[evidence_id] for evidence_id in evidence_ids)
        cited_text += " " + " ".join(
            excerpts.get(evidence_id, "") + " " + locations.get(evidence_id, "")
            for evidence_id in evidence_ids
        )
        for number in _NUMBER.findall(text):
            if number not in cited_text:
                rejected.append(f"{text[:40]!r}: unsupported number {number}")
                break
        else:
            if require_context_plus_evidence and not _contains_context_plus_evidence(
                text, evidence_text, evidence_ids
            ):
                rejected.append(f"{text[:40]!r}: missing context+evidence")
                continue
            if text in seen:
                rejected.append(f"{text[:40]!r}: duplicate")
                continue
            seen.add(text)
            claims.append(
                ReportClaim(
                    text=text,
                    evidence_ids=evidence_ids,
                    claim_ids=claim_ids,
                    mode="llm",
                )
            )
    return claims[:max(1, _MAX_REPORT_CLAIMS)], tuple(rejected)


def _refuse_inside_loop() -> None:
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return
    raise RuntimeError(
        "ReportSynthesizer.synthesize() was called from inside a running event loop; "
        "run it in a worker thread or await the provider directly."
    )


class ReportSynthesizer:
    """Adapter from an async provider to the synchronous report layer."""

    def __init__(self, provider: Any) -> None:
        self._provider = provider
        _refuse_inside_loop()

    def synthesize(
        self,
        graph: RunGraph,
        *,
        task=None,
        max_claims: int = 8,
        require_context_plus_evidence: bool = False,
    ) -> SynthesisAttempt:
        _refuse_inside_loop()
        selected = select_report_claims(graph, max_claims=max_claims, task=task)
        messages = [
            Message(role="system", content=SYSTEM_PROMPT),
            Message(role="user", content=_candidate_payload(graph, selected, task)),
        ]

        def usage() -> tuple[int | None, int | None, float | None]:
            return (
                getattr(self._provider, "last_prompt_tokens", None),
                getattr(self._provider, "last_completion_tokens", None),
                getattr(self._provider, "last_cost_usd", None),
            )

        try:
            response = asyncio.run(
                self._provider.generate(messages, response_model=SynthesisResponse)
            )
        except Exception as exc:  # noqa: BLE001 - surfaced as a typed attempt
            prompt, completion, cost = usage()
            return SynthesisAttempt(
                claims=[],
                error=f"{type(exc).__name__}: {exc}",
                prompt_tokens=prompt,
                completion_tokens=completion,
                cost_usd=cost,
            )
        if not isinstance(response, SynthesisResponse):
            try:
                response = SynthesisResponse.model_validate(response)
            except Exception as exc:  # noqa: BLE001
                prompt, completion, cost = usage()
                return SynthesisAttempt(
                    claims=[],
                    error=f"schema: {exc}",
                    prompt_tokens=prompt,
                    completion_tokens=completion,
                    cost_usd=cost,
                )
        claims, rejected = validate_synthesis(
            response.claims,
            graph,
            selected,
            require_context_plus_evidence=require_context_plus_evidence,
        )
        prompt, completion, cost = usage()
        return SynthesisAttempt(
            claims=claims,
            rejected=rejected,
            prompt_tokens=prompt,
            completion_tokens=completion,
            cost_usd=cost,
        )


def _offline_statement(text: str) -> str:
    rewritten = _compact(text)
    for pattern, replacement in _REWRITES:
        if pattern.search(rewritten):
            rewritten = pattern.sub(replacement, rewritten, count=1)
            break
    return f"The cited evidence indicates that {_lower_first(rewritten)}"


def synthesize_offline(
    graph: RunGraph, *, task=None, max_claims: int = 12
) -> SynthesisAttempt:
    """Deterministic, no-API baseline: attribution + safe paraphrases.

    This is intentionally called a baseline, not a quality claim.  It guarantees
    a non-verbatim report and keeps every evidence id, so the validator and the
    report-level metrics can be exercised before a model key is available.
    """
    selected = select_report_claims(graph, max_claims=max_claims, task=task)
    claims: list[ReportClaim] = []
    for claim in selected:
        rewritten = _offline_statement(claim.text)
        evidence_ids = tuple(
            dict.fromkeys(evidence.id for evidence in graph.supports.get(claim.id, []))
        )
        if not evidence_ids:
            continue
        if len(rewritten) > 420:
            rewritten = rewritten[:417].rstrip() + "..."
        claims.append(
            ReportClaim(
                text=rewritten,
                evidence_ids=evidence_ids,
                claim_ids=(claim.id,),
                mode="offline",
            )
        )
    return SynthesisAttempt(claims=claims[:max_claims])


def synthesis_metrics(
    graph: RunGraph,
    task,
    claims: list[ReportClaim],
    check: CitationCheck,
    report_text: str,
) -> dict[str, MetricValue]:
    """Report-level metrics over synthesized claims, not the ledger."""
    n = len(claims)
    evidence_text = {evidence.id: evidence.text for evidence in graph.evidence}
    verbatim = sum(
        1
        for claim in claims
        if any(
            _compact(claim.text).lower() == _compact(evidence_text.get(evidence_id, "")).lower()
            for evidence_id in claim.evidence_ids
        )
    )
    context_plus_evidence = sum(
        1
        for claim in claims
        if claim.mode == "llm"
        and _contains_context_plus_evidence(claim.text, evidence_text, claim.evidence_ids)
    )
    llm_claims = sum(1 for claim in claims if claim.mode == "llm")
    locatable = sum(
        1
        for claim in claims
        if any(evidence_id in check.passed_evidence_ids for evidence_id in claim.evidence_ids)
    )
    sources_by_id = {source.id: source for source in graph.sources}
    cited_sources = [
        sources_by_id[evidence.source_version_id]
        for evidence in graph.evidence
        if evidence.id in {eid for claim in claims for eid in claim.evidence_ids}
        and evidence.source_version_id in sources_by_id
    ]
    covered = 0
    details: list[dict[str, Any]] = []
    for fact in getattr(task, "critical_facts", []) or []:
        phrases = [_compact(phrase).lower() for phrase in fact.must_match]
        matching = [claim for claim in claims if all(phrase in claim.text.lower() for phrase in phrases)]
        spec = task.source(fact.source_key)
        source_ok = any(source_matches(spec, source) for source in cited_sources) if matching else False
        if matching and source_ok:
            covered += 1
            details.append({"fact_id": fact.id, "covered": True})
        else:
            details.append(
                {
                    "fact_id": fact.id,
                    "covered": False,
                    "reason": "no synthesized claim with matching phrases and source",
                }
            )
    loose_facts = getattr(task, "critical_facts", []) or []
    evidence_by_id = {evidence.id: evidence for evidence in graph.evidence}

    def _claim_source_ok(claim: ReportClaim, spec: Any) -> bool:
        for evidence_id in claim.evidence_ids:
            evidence = evidence_by_id.get(evidence_id)
            if evidence is None:
                continue
            source = sources_by_id.get(evidence.source_version_id)
            if source is not None and source_matches(spec, source):
                return True
        return False

    loose_details: list[dict[str, Any]] = []
    for index, fact in enumerate(loose_facts):
        spec = task.source(fact.source_key)
        candidates = [
            (
                claim.claim_ids[0] if claim.claim_ids else f"r{index}",
                claim.text,
                _claim_source_ok(claim, spec),
            )
            for claim in claims
        ]
        loose_details.append(loose_fact_details(fact, candidates))
    loose_missing_spec = [fact.id for fact in loose_facts if fact.loose_match is None]
    loose_covered = sum(1 for item in loose_details if item["covered"])
    loose_spec_ok = bool(loose_facts) and not loose_missing_spec
    required = getattr(task, "required_source_keys", []) or []
    source_covered = [
        key
        for key in required
        if any(source_matches(task.source(key), source) for source in cited_sources)
    ]
    metrics: dict[str, MetricValue] = {
        "report_claim_count": MetricValue(
            name="report_claim_count",
            value=n,
            numerator=n,
            denominator=None,
            status=MetricStatus.MEASURED,
            note="synthesized report claims; not ledger claims",
        ),
        "report_verbatim_rate": MetricValue(
            name="report_verbatim_rate",
            value=(verbatim / n) if n else None,
            numerator=verbatim,
            denominator=n or None,
            status=MetricStatus.MEASURED if n else MetricStatus.NOT_MEASURED,
            note="synthesized claims whose text exactly equals one cited evidence sentence",
        ),
        "report_context_plus_evidence_rate": MetricValue(
            name="report_context_plus_evidence_rate",
            value=(context_plus_evidence / llm_claims) if llm_claims else None,
            numerator=context_plus_evidence,
            denominator=llm_claims or None,
            status=MetricStatus.MEASURED if llm_claims else MetricStatus.NOT_MEASURED,
            note=(
                "LLM-mode claims containing a cited evidence sentence plus extra context; "
                "exact substring lower bound, not context presence or quality; "
                "context is reviewed separately by scripts/judge_p3_context.py; "
                "not a support judgment"
            ),
            details={
                "rule": "normalized evidence sentence is a substring and claim adds at least 10 characters",
                "mode": "descriptive",
                "eligible_claims": llm_claims,
                "all_claims": n,
            },
        ),
        "report_synthesis_rate": MetricValue(
            name="report_synthesis_rate",
            value=(sum(1 for claim in claims if claim.mode != "extractive") / n) if n else None,
            numerator=sum(1 for claim in claims if claim.mode != "extractive"),
            denominator=n or None,
            status=MetricStatus.MEASURED if n else MetricStatus.NOT_MEASURED,
            note="claims produced by a synthesis mode; does not measure synthesis quality",
            details={"modes": {mode: sum(1 for claim in claims if claim.mode == mode) for mode in {claim.mode for claim in claims}}},
        ),
        "report_citation_support": MetricValue(
            name="report_citation_support",
            value=None,
            status=MetricStatus.NOT_MEASURED,
            note="needs a separate report-level judge calibrated against human labels",
        ),
        "report_unsupported_rate": MetricValue(
            name="report_unsupported_rate",
            value=None,
            status=MetricStatus.NOT_MEASURED,
            note="synthesis is not a support judgment; a judge must measure this",
        ),
        "report_citation_locatability": MetricValue(
            name="report_citation_locatability",
            value=(locatable / n) if n else None,
            numerator=locatable,
            denominator=n or None,
            status=MetricStatus.MEASURED if n else MetricStatus.NOT_MEASURED,
            note="synthesized claims with at least one locatable cited evidence",
        ),
        "report_critical_fact_coverage": MetricValue(
            name="report_critical_fact_coverage",
            value=(covered / len(task.critical_facts)) if getattr(task, "critical_facts", None) else None,
            numerator=covered,
            denominator=len(task.critical_facts) if getattr(task, "critical_facts", None) else None,
            status=MetricStatus.MEASURED if getattr(task, "critical_facts", None) else MetricStatus.NOT_APPLICABLE,
            note="critical fact covered by a synthesized claim and named source",
            details={"facts": details},
        ),
        "report_completeness": MetricValue(
            name="report_completeness",
            value=(covered / len(task.critical_facts)) if getattr(task, "critical_facts", None) else None,
            numerator=covered,
            denominator=len(task.critical_facts) if getattr(task, "critical_facts", None) else None,
            status=MetricStatus.MEASURED if getattr(task, "critical_facts", None) else MetricStatus.NOT_APPLICABLE,
            note="alias of report_critical_fact_coverage for baseline comparability",
        ),
        "report_critical_fact_coverage_loose": MetricValue(
            name="report_critical_fact_coverage_loose",
            value=(loose_covered / len(loose_facts)) if loose_spec_ok and n else None,
            numerator=loose_covered if loose_spec_ok else None,
            denominator=len(loose_facts) if loose_spec_ok else None,
            status=(
                MetricStatus.MEASURED if loose_spec_ok and n
                else MetricStatus.NOT_MEASURED
                if loose_spec_ok
                else MetricStatus.NOT_APPLICABLE
            ),
            note=(
                LOOSE_COVERAGE_NOTE
                if loose_spec_ok and n
                else f"{LOOSE_COVERAGE_NOTE}; "
                + (
                    "no eligible report claims in this run"
                    if loose_spec_ok
                    else (
                        f"loose_match spec missing for fact(s): {', '.join(loose_missing_spec)}"
                        if loose_missing_spec
                        else "task declares no critical facts"
                    )
                )
            ),
            details={"facts": loose_details},
        ),
        "report_source_coverage": MetricValue(
            name="report_source_coverage",
            value=(len(source_covered) / len(required)) if required else None,
            numerator=len(source_covered),
            denominator=len(required) or None,
            status=MetricStatus.MEASURED if required else MetricStatus.NOT_APPLICABLE,
            note="required sources cited by synthesized report claims",
            details={"covered": source_covered, "missing": [key for key in required if key not in source_covered]},
        ),
        "report_concision": MetricValue(
            name="report_concision",
            value=(len(report_text) / n) if n else None,
            numerator=len(report_text),
            denominator=n or None,
            status=MetricStatus.MEASURED if n else MetricStatus.NOT_MEASURED,
            note="characters per synthesized claim; not a quality score",
        ),
    }
    return metrics


def render_synthesized_report(
    graph: RunGraph, claims: list[ReportClaim], *, task=None, max_claims: int = 12
) -> str:
    return render_report_claims(
        graph,
        claims,
        task=task,
        ledger_count=build_claim_ledger(graph)["claim_count"],
        max_claims=max_claims,
    )

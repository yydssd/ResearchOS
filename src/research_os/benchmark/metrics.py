"""Deterministic scoring for P8 benchmark runs (plan §21).

Every number carries a status because the interesting part of an evaluation is
often *what it did not measure*. `citation_locatability` proves that a citation is
locatable, not that the evidence supports the claim; `source_coverage` is not
applicable when the corpus was supplied. Flattening those into `0` or `100%`
would turn a definition into a result.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from research_os.benchmark.tasks import BenchmarkTask, source_matches
from research_os.domain.enums import ClaimStatus
from research_os.domain.models import Claim, Evidence, SourceVersion
from research_os.reporting.memo import RunGraph, collect_run_graph, render_memo
from research_os.storage.repositories import (
    SqlChunkRepository,
    SqlEventRepository,
    SqlRunRepository,
)

# Same gate the P7 selector uses (`supervisor.py:141-142`). Kept here rather than
# imported from a private supervisor symbol: a benchmark that silently changes
# its definition of "major" when the pipeline changes is not a benchmark.
_NUMERIC_VALUE = re.compile(r"\d+(?:\.\d+)?\s*(?:dB|%)", re.IGNORECASE)
_TABLE_FRAGMENT = re.compile(r"(?:Rows|Cols)\s*=|^\s*Method\b", re.IGNORECASE)

_IDENTITY_FIELDS = ("subject", "task", "dataset", "metric", "direction", "conditions", "value_bucket")


class MetricStatus(StrEnum):
    MEASURED = "MEASURED"
    NOT_APPLICABLE = "NOT_APPLICABLE"
    NOT_MEASURED = "NOT_MEASURED"
    CORPUS_MISSING = "CORPUS_MISSING"
    RUN_FAILED = "RUN_FAILED"


@dataclass
class MetricValue:
    name: str
    value: float | None
    status: MetricStatus
    note: str
    numerator: int | None = None
    denominator: int | None = None
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "value": self.value,
            "status": self.status.value,
            "numerator": self.numerator,
            "denominator": self.denominator,
            "note": self.note,
            "details": self.details,
        }


@dataclass
class Scorecard:
    task_id: str
    run_id: str | None
    variant: str
    mode: str
    status: MetricStatus
    metrics: dict[str, MetricValue] = field(default_factory=dict)
    cost: dict[str, Any] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "task_id": self.task_id,
            "run_id": self.run_id,
            "variant": self.variant,
            "mode": self.mode,
            "status": self.status.value,
            "metrics": {name: metric.to_dict() for name, metric in self.metrics.items()},
            "cost": self.cost,
            "notes": self.notes,
        }

    def to_markdown(self) -> str:
        lines = [
            f"## {self.task_id} · {self.variant} · {self.mode}",
            "",
            f"- run: `{self.run_id or '-'}`",
            f"- status: `{self.status.value}`",
            "",
            "| metric | value | num/den | status | note |",
            "|---|---|---|---|---|",
        ]
        for metric in self.metrics.values():
            value = "-" if metric.value is None else f"{metric.value:.3f}"
            ratio = (
                "-"
                if metric.numerator is None or metric.denominator is None
                else f"{metric.numerator}/{metric.denominator}"
            )
            lines.append(f"| `{metric.name}` | {value} | {ratio} | {metric.status.value} | {metric.note} |")
        if self.cost:
            lines.append("")
            lines.append("| cost | value | status |")
            lines.append("|---|---|---|")
            for key, item in self.cost.items():
                if isinstance(item, dict):
                    lines.append(f"| `{key}` | {item.get('value')} | {item.get('status', '-')} |")
                else:
                    lines.append(f"| `{key}` | {item} | - |")
        if self.notes:
            lines.append("")
            lines.append("Notes:")
            lines.extend(f"- {note}" for note in self.notes)
        return "\n".join(lines)


def normalize_match_text(text: str) -> str:
    """NFKC, repair PDF line-break hyphens, collapse whitespace, lowercase.

    The corpus check and the claim check must use the same normalization or a
    fact can pass the checker and fail the run on a newline.
    """
    text = unicodedata.normalize("NFKC", text or "")
    text = re.sub(r"-\s+", "-", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip().lower()


def is_major_claim(text: str) -> bool:
    return bool(_NUMERIC_VALUE.search(text or "")) and not bool(_TABLE_FRAGMENT.search(text or ""))


def _claim_is_supported(claim: Claim) -> bool:
    return claim.status == ClaimStatus.SUPPORTED


def unsupported_claim_rate(claims: list[Claim]) -> MetricValue:
    major = [claim for claim in claims if is_major_claim(claim.text)]
    used = major
    note = "major claims carry a dB/% value and are not table fragments"
    if not major:
        used = claims
        note = "no major claim; denominator falls back to all claims"
    if not used:
        return MetricValue(
            name="unsupported_claim_rate",
            value=None,
            status=MetricStatus.NOT_APPLICABLE,
            note="no claims in this run",
        )
    unsupported = sum(1 for claim in used if not _claim_is_supported(claim))
    return MetricValue(
        name="unsupported_claim_rate",
        value=unsupported / len(used),
        numerator=unsupported,
        denominator=len(used),
        status=MetricStatus.MEASURED,
        note=note,
        details={"major_claims": len(major), "total_claims": len(claims)},
    )


@dataclass
class CitationCheck:
    passed: int
    total: int
    passed_evidence_ids: set[str]
    failures: list[dict[str, str]]


def check_citations(session: Session, graph: RunGraph) -> CitationCheck:
    """Mechanical locatability: the quoted text exists at the claimed offset.

    This is deliberately not a support judgment. A sentence can be quoted exactly
    and still be irrelevant to the claim; that is what a human or a model judge
    is for, and it is reported as `NOT_MEASURED` here.
    """
    chunks = SqlChunkRepository(session)
    sources = {source.id: source for source in graph.sources}
    seen: set[str] = set()
    passed = 0
    total = 0
    passed_ids: set[str] = set()
    failures: list[dict[str, str]] = []

    for claim_id, evidence_list in graph.supports.items():
        for evidence in evidence_list:
            if evidence.id in seen:
                continue
            seen.add(evidence.id)
            total += 1
            reason = _citation_failure_reason(evidence, chunks, sources)
            if reason is None:
                passed += 1
                passed_ids.add(evidence.id)
            else:
                failures.append(
                    {
                        "evidence_id": evidence.id,
                        "claim_id": claim_id,
                        "reason": reason,
                    }
                )
    return CitationCheck(
        passed=passed, total=total, passed_evidence_ids=passed_ids, failures=failures
    )


def _citation_failure_reason(
    evidence: Evidence,
    chunks: SqlChunkRepository,
    sources: dict[str, SourceVersion],
) -> str | None:
    if not evidence.chunk_id:
        return "no chunk_id"
    chunk = chunks.get(evidence.chunk_id)
    if chunk is None:
        return "chunk not stored"
    if chunk.source_version_id != evidence.source_version_id:
        return "chunk belongs to another source version"
    if evidence.char_start is None or evidence.char_end is None:
        return "no char offsets"
    if evidence.char_start < 0 or evidence.char_end > len(chunk.text):
        return "offsets out of range"
    if chunk.text[evidence.char_start : evidence.char_end] != evidence.text:
        return "offset text mismatch"
    source = sources.get(evidence.source_version_id)
    if source is None:
        return "source version not in run"
    if not source.verified:
        return "source not verified"
    return None


def citation_locatability(check: CitationCheck) -> MetricValue:
    if check.total == 0:
        return MetricValue(
            name="citation_locatability",
            value=None,
            status=MetricStatus.NOT_APPLICABLE,
            note="no supporting citations in this run",
        )
    return MetricValue(
        name="citation_locatability",
        value=check.passed / check.total,
        numerator=check.passed,
        denominator=check.total,
        status=MetricStatus.MEASURED,
        note=(
            "locatable citation: stored chunk + exact CHARACTER offset + verified source; "
            "does NOT test whether the evidence supports the claim"
        ),
        details={"failures": check.failures[:20], "failure_count": len(check.failures)},
    )


def citation_support_metric() -> MetricValue:
    """§21 citation correctness, split out because it needs a judgment.

    Keeping this as a visible `NOT_MEASURED` cell prevents a 100% locatability
    number from being read as a 100% support number.
    """
    return MetricValue(
        name="citation_support",
        value=None,
        status=MetricStatus.NOT_MEASURED,
        note=(
            "§21 asks whether the cited evidence actually supports the claim; "
            "that needs a human or model judgment, not an offset check"
        ),
    )


def citation_completeness(task: BenchmarkTask, graph: RunGraph) -> MetricValue:
    if not task.critical_facts:
        return MetricValue(
            name="citation_completeness",
            value=None,
            status=MetricStatus.NOT_APPLICABLE,
            note="task declares no critical facts",
        )
    covered = 0
    details: list[dict[str, Any]] = []
    for fact in task.critical_facts:
        phrases = [normalize_match_text(phrase) for phrase in fact.must_match]
        candidates = [
            claim
            for claim in graph.claims
            if all(phrase in normalize_match_text(claim.text) for phrase in phrases)
        ]
        if not candidates:
            details.append(
                {"fact_id": fact.id, "covered": False, "reason": "no claim contains all phrases"}
            )
            continue
        supported = [claim for claim in candidates if _claim_is_supported(claim)]
        if not supported:
            details.append(
                {"fact_id": fact.id, "covered": False, "reason": "matching claim not SUPPORTED"}
            )
            continue
        spec = task.source(fact.source_key)
        sources_by_id = {source.id: source for source in graph.sources}
        matched_source = False
        for claim in supported:
            for evidence in graph.supports.get(claim.id, []):
                source = sources_by_id.get(evidence.source_version_id)
                if source is not None and source_matches(spec, source):
                    matched_source = True
                    break
            if matched_source:
                break
        if not matched_source:
            details.append(
                {
                    "fact_id": fact.id,
                    "covered": False,
                    "reason": f"supporting evidence does not come from {fact.source_key}",
                }
            )
            continue
        covered += 1
        details.append({"fact_id": fact.id, "covered": True, "claim_ids": [c.id for c in supported]})
    return MetricValue(
        name="citation_completeness",
        value=covered / len(task.critical_facts),
        numerator=covered,
        denominator=len(task.critical_facts),
        status=MetricStatus.MEASURED,
        note="a critical fact needs one SUPPORTED claim containing every required phrase, backed by the named source",
        details={"facts": details},
    )


def source_coverage(task: BenchmarkTask, graph: RunGraph, *, mode: str) -> MetricValue:
    if mode != "live":
        return MetricValue(
            name="source_coverage",
            value=None,
            status=MetricStatus.NOT_APPLICABLE,
            note="local mode: sources were supplied, so 100% would measure the task file, not the system",
        )
    covered: list[str] = []
    missing: list[str] = []
    for key in task.required_source_keys:
        spec = task.source(key)
        if any(source_matches(spec, version) for version in graph.sources):
            covered.append(key)
        else:
            missing.append(key)
    if not task.required_source_keys:
        return MetricValue(
            name="source_coverage",
            value=None,
            status=MetricStatus.NOT_APPLICABLE,
            note="task declares no required sources",
        )
    return MetricValue(
        name="source_coverage",
        value=len(covered) / len(task.required_source_keys),
        numerator=len(covered),
        denominator=len(task.required_source_keys),
        status=MetricStatus.MEASURED,
        note="required sources recovered by live discovery",
        details={"covered": covered, "missing": missing},
    )


def _identity_fingerprint(identity_key: str | None) -> dict[str, set[str] | str]:
    parts = (identity_key or "").split("|")
    parts += [""] * (7 - len(parts))
    return {
        "subject": parts[0].strip().lower(),
        "task": parts[1].strip().lower(),
        "dataset": {item.strip().lower() for item in parts[2].split(",") if item.strip()},
        "metric": {item.strip().lower() for item in parts[3].split(",") if item.strip()},
        "direction": parts[4].strip().lower(),
        "conditions": {item.strip().lower() for item in parts[5].split(";") if item.strip()},
        "value_bucket": {item.strip().lower() for item in parts[6].split(";") if item.strip()},
    }


def _fingerprint_matches(probe: dict[str, str], claim: Claim) -> bool:
    fingerprint = _identity_fingerprint(claim.identity_key)
    for field_name, wanted in probe.items():
        if field_name not in _IDENTITY_FIELDS:
            continue
        actual = fingerprint[field_name]
        wanted_norm = normalize_match_text(wanted)
        if isinstance(actual, set):
            if wanted_norm not in actual:
                return False
        elif actual != wanted_norm:
            return False
    return True


def contradiction_recall(task: BenchmarkTask, graph: RunGraph) -> MetricValue:
    if not task.expected_contradictions:
        return MetricValue(
            name="contradiction_recall",
            value=None,
            status=MetricStatus.NOT_MEASURED,
            note=(
                "no labelled contradiction task set; the real corpus produced zero true "
                "contradictions (P5) and fixtures are excluded as a quality denominator"
            ),
        )
    detected = 0
    details: list[dict[str, Any]] = []
    for index, probe in enumerate(task.expected_contradictions):
        left = [claim for claim in graph.claims if _fingerprint_matches(probe.a, claim)]
        right = [claim for claim in graph.claims if _fingerprint_matches(probe.b, claim)]
        pair = None
        for a in left:
            for b in right:
                if a.id == b.id:
                    continue
                assessment = next(
                    (
                        item
                        for item in graph.assessments
                        if {item.claim_a_id, item.claim_b_id} == {a.id, b.id}
                        and item.relationship.value == probe.relationship
                    ),
                    None,
                )
                if assessment is not None:
                    pair = (a.id, b.id, assessment.relationship.value)
                    break
            if pair:
                break
        if pair:
            detected += 1
            details.append({"probe": index, "detected": True, "pair": pair})
        else:
            details.append(
                {
                    "probe": index,
                    "detected": False,
                    "left_candidates": [claim.id for claim in left],
                    "right_candidates": [claim.id for claim in right],
                }
            )
    return MetricValue(
        name="contradiction_recall",
        value=detected / len(task.expected_contradictions),
        numerator=detected,
        denominator=len(task.expected_contradictions),
        status=MetricStatus.MEASURED,
        note="expected claim pair with the declared relationship in the run's assessments",
        details={"probes": details},
    )


def forbidden_claim_rate(task: BenchmarkTask, graph: RunGraph) -> MetricValue:
    if not task.forbidden_claims:
        return MetricValue(
            name="forbidden_claims",
            value=None,
            status=MetricStatus.NOT_APPLICABLE,
            note="task declares no forbidden claims",
        )
    if not graph.claims:
        return MetricValue(
            name="forbidden_claims",
            value=None,
            status=MetricStatus.NOT_APPLICABLE,
            note="run has no claims, so there is no denominator",
        )
    violations: list[dict[str, str]] = []
    normalized_phrases = [normalize_match_text(phrase) for phrase in task.forbidden_claims]
    for claim in graph.claims:
        text = normalize_match_text(claim.text)
        for phrase in normalized_phrases:
            if phrase and phrase in text:
                violations.append({"claim_id": claim.id, "phrase": phrase})
    return MetricValue(
        name="forbidden_claims",
        value=len(violations) / len(graph.claims),
        numerator=len(violations),
        denominator=len(graph.claims),
        status=MetricStatus.MEASURED,
        note="claims containing a phrase the task forbids (expected 0)",
        details={"violations": violations[:20]},
    )


def cost_report(session: Session, graph: RunGraph, run_id: str) -> dict[str, Any]:
    run = SqlRunRepository(session).get(run_id)
    events = SqlEventRepository(session).list_by_run(run_id)
    wall_clock: float | None = None
    if len(events) >= 2:
        wall_clock = round(
            (max(event.created_at for event in events) - min(event.created_at for event in events))
            .total_seconds(),
            2,
        )
    budget = run.budget if run is not None else None
    return {
        "search_calls": {
            "value": getattr(budget, "search_calls", None),
            "status": MetricStatus.MEASURED.value,
        },
        "llm_calls": {
            "value": getattr(budget, "llm_calls", None),
            "status": MetricStatus.MEASURED.value,
        },
        "sources_deep_read": {
            "value": getattr(budget, "sources_deep_read", None),
            "status": MetricStatus.MEASURED.value,
        },
        "cost_usd": {
            "value": getattr(budget, "cost_usd", None),
            "status": MetricStatus.MEASURED.value,
        },
        "documents_read": {
            "value": sum(
                1
                for source in graph.sources
                if source.local_path and Path(source.local_path).exists()
            ),
            "status": MetricStatus.MEASURED.value,
            "note": (
                "only existing local paths count; in local mode this is the supplied corpus, "
                "not a discovery outcome"
            ),
        },
        "wall_clock_seconds": {"value": wall_clock, "status": MetricStatus.MEASURED.value},
        "memo_chars": {"value": len(render_memo(graph)), "status": MetricStatus.MEASURED.value},
        "llm_input_tokens": {
            "value": None,
            "status": MetricStatus.NOT_MEASURED.value,
            "note": "ResearchBudget has no token counters; the client does not return usage",
        },
        "llm_output_tokens": {
            "value": None,
            "status": MetricStatus.NOT_MEASURED.value,
            "note": "ResearchBudget has no token counters; the client does not return usage",
        },
    }


def method_acquisition_metric() -> MetricValue:
    """§21's L1-L4 block, honestly reported as unmeasured for the seed tasks.

    The 40-paper audit in `scripts/method_acquisition_audit.py` has a labelled
    corpus; these 15 seed papers do not. Reusing its numbers here would attach a
    different denominator to a different corpus.
    """
    return MetricValue(
        name="method_acquisition",
        value=None,
        status=MetricStatus.NOT_MEASURED,
        note=(
            "§21 L1-L4 needs a per-domain labelled corpus (present/absent/ambiguous + "
            "quote/location); the seed tasks have none, so no A/C/gaps are reported"
        ),
    )


def score_run(
    session: Session,
    task: BenchmarkTask,
    run_id: str,
    *,
    variant: str = "researchos",
    mode: str = "local",
) -> Scorecard:
    run = SqlRunRepository(session).get(run_id)
    graph = collect_run_graph(session, run_id)
    if run is None or graph is None:
        return Scorecard(
            task_id=task.id,
            run_id=run_id,
            variant=variant,
            mode=mode,
            status=MetricStatus.RUN_FAILED,
            notes=["run or graph not found"],
        )
    if run.status.value != "COMPLETED":
        return Scorecard(
            task_id=task.id,
            run_id=run_id,
            variant=variant,
            mode=mode,
            status=MetricStatus.RUN_FAILED,
            notes=[f"run status is {run.status.value}, not COMPLETED"],
        )

    check = check_citations(session, graph)
    metrics = {
        "unsupported_claim_rate": unsupported_claim_rate(graph.claims),
        "citation_locatability": citation_locatability(check),
        "citation_support": citation_support_metric(),
        "citation_completeness": citation_completeness(task, graph),
        "source_coverage": source_coverage(task, graph, mode=mode),
        "contradiction_recall": contradiction_recall(task, graph),
        "traceability": traceability(graph.claims, graph, check),
        "forbidden_claims": forbidden_claim_rate(task, graph),
        "method_acquisition": method_acquisition_metric(),
    }
    return Scorecard(
        task_id=task.id,
        run_id=run_id,
        variant=variant,
        mode=mode,
        status=MetricStatus.MEASURED,
        metrics=metrics,
        cost=cost_report(session, graph, run_id),
        notes=[],
    )


def traceability(claims: list[Claim], graph: RunGraph, check: CitationCheck) -> MetricValue:
    supported = [claim for claim in claims if _claim_is_supported(claim)]
    if not supported:
        return MetricValue(
            name="traceability",
            value=None,
            status=MetricStatus.NOT_APPLICABLE,
            note="no supported claims",
        )
    traced = 0
    missing: list[str] = []
    for claim in supported:
        evidence_ids = [evidence.id for evidence in graph.supports.get(claim.id, [])]
        if any(eid in check.passed_evidence_ids for eid in evidence_ids):
            traced += 1
        else:
            missing.append(claim.id)
    return MetricValue(
        name="traceability",
        value=traced / len(supported),
        numerator=traced,
        denominator=len(supported),
        status=MetricStatus.MEASURED,
        note="supported claim with at least one complete claim->evidence->chunk->source chain",
        details={"untraced_claim_ids": missing[:20]},
    )

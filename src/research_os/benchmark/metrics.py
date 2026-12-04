"""Deterministic scoring for P8 benchmark runs (plan §21).

Every number carries a status because the interesting part of an evaluation is
often *what it did not measure*. `citation_locatability` proves that a citation is
locatable, not that the evidence supports the claim; `source_coverage` is not
applicable when the corpus was supplied. Flattening those into `0` or `100%`
would turn a definition into a result.
"""

from __future__ import annotations

import importlib.util
import re
import unicodedata
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import Any, Iterable

from sqlalchemy.orm import Session

from research_os.benchmark.tasks import (
    IDENTITY_FIELDS,
    REPO_ROOT,
    BenchmarkTask,
    source_matches,
)
from research_os.domain.enums import ClaimStatus, EventType, FailureType
from research_os.domain.models import Claim, Evidence, SourceVersion
from research_os.reporting.memo import RunGraph, collect_run_graph, render_memo
from research_os.reporting.artifacts import (
    build_claim_ledger,
    render_research_report,
    select_report_claims,
)
from research_os.storage.repositories import (
    SqlChunkRepository,
    SqlEventRepository,
    SqlMethodProfileRepository,
    SqlRunRepository,
)

# Same gate the P7 selector uses (`supervisor.py:141-142`). Kept here rather than
# imported from a private supervisor symbol: a benchmark that silently changes
# its definition of "major" when the pipeline changes is not a benchmark.
_NUMERIC_VALUE = re.compile(r"\d+(?:\.\d+)?\s*(?:dB|%)", re.IGNORECASE)
_TABLE_FRAGMENT = re.compile(r"(?:Rows|Cols)\s*=|^\s*Method\b", re.IGNORECASE)
_NUMBER_TOKEN = re.compile(r"(?<![\d.])\d+(?:\.\d+)?(?![\d.])")

LOOSE_COVERAGE_NOTE = (
    "paraphrase-robust coverage proxy (all numbers + one anchor term + named source); "
    "not a semantic support judgment"
)

# Identity fields are the single-source-of-truth tuple in `tasks.py`; the
# whitelist must not be duplicated here or task loading and scoring can drift.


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
    model: str | None = None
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
            "model": self.model,
            "metrics": {name: metric.to_dict() for name, metric in self.metrics.items()},
            "cost": self.cost,
            "notes": self.notes,
        }

    def to_markdown(self) -> str:
        lines = [
            f"## {self.task_id} · {self.variant} · {self.mode}",
            "",
            f"- run: `{self.run_id or '-'}`",
            f"- model: `{self.model or '-'}`",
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


def corpus_texts(task: BenchmarkTask, *, root: Path = REPO_ROOT) -> dict[str, str]:
    """Normalized per-source bodies, keyed by task-local source key."""
    from research_os.documents.loader import load_document

    texts: dict[str, str] = {}
    for spec in task.sources:
        pages = load_document(spec.resolved(root), spec.source_type or "auto")
        texts[spec.key] = normalize_match_text(" ".join(page.text for page in pages))
    return texts


def loose_match_issues(task: BenchmarkTask, *, root: Path = REPO_ROOT) -> list[str]:
    """Validate each fact's `loose_match` spec against the local corpus.

    A number must appear as a whole numeric token; at least one anchor term
    must appear as a normalized substring. Facts without a spec are skipped
    (the metric reports them as NOT_APPLICABLE rather than failing the task).
    """
    issues: list[str] = []
    texts = corpus_texts(task, root=root)
    for fact in task.critical_facts:
        spec = fact.loose_match
        if spec is None:
            continue
        body = texts.get(fact.source_key, "")
        tokens = set(_NUMBER_TOKEN.findall(body))
        for number in spec.numbers:
            if number not in tokens:
                issues.append(
                    f"{fact.id}: loose number {number!r} not found in {fact.source_key}"
                )
        anchors = [normalize_match_text(anchor) for anchor in spec.any_of]
        if anchors and not any(anchor in body for anchor in anchors):
            issues.append(
                f"{fact.id}: loose anchor {spec.any_of!r} not found in {fact.source_key}"
            )
    return issues


def fact_matches_loose(fact: CriticalFact, text: str) -> tuple[bool, dict[str, Any]]:
    """Text-only loose match for one claim; source identity is checked elsewhere.

    The returned dict has the eight text-level keys (it does not know claims or
    sources): fact_id, covered, numbers_required, numbers_found,
    numbers_missing, any_of, any_of_found, reason.
    """
    spec = fact.loose_match
    numbers_required = list(spec.numbers) if spec else []
    anchors = list(spec.any_of) if spec else []
    details: dict[str, Any] = {
        "fact_id": fact.id,
        "covered": False,
        "numbers_required": numbers_required,
        "numbers_found": [],
        "numbers_missing": list(numbers_required),
        "any_of": anchors,
        "any_of_found": [],
        "reason": "",
    }
    if spec is None:
        details["reason"] = "fact has no loose_match spec"
        return False, details
    normalized = normalize_match_text(text)
    tokens = set(_NUMBER_TOKEN.findall(normalized))
    numbers_found = [number for number in numbers_required if number in tokens]
    numbers_missing = [number for number in numbers_required if number not in tokens]
    anchor_norm = [normalize_match_text(anchor) for anchor in anchors]
    any_of_found = [
        anchor for anchor, anchor_n in zip(anchors, anchor_norm) if anchor_n in normalized
    ]
    details["numbers_found"] = numbers_found
    details["numbers_missing"] = numbers_missing
    details["any_of_found"] = any_of_found
    if numbers_missing:
        details["reason"] = f"missing numbers: {', '.join(numbers_missing)}"
        return False, details
    if anchors and not any_of_found:
        details["reason"] = "no anchor term found in claim"
        return False, details
    details["covered"] = True
    details["reason"] = "all required numbers and at least one anchor term present"
    return True, details


def loose_fact_details(
    fact: CriticalFact,
    candidates: Iterable[tuple[str, str, bool]],
) -> dict[str, Any]:
    """Per-fact loose coverage over `(claim_id, text, source_matched)` candidates.

    A fact is covered only when at least one candidate both passes the text
    loose match and cites the named source. Returns the shared 10-key shape the
    metric layer and the offline recompute script must use identically.
    """
    spec = fact.loose_match
    numbers_required = list(spec.numbers) if spec else []
    anchors = list(spec.any_of) if spec else []
    details: dict[str, Any] = {
        "fact_id": fact.id,
        "covered": False,
        "matched_claim_ids": [],
        "numbers_required": numbers_required,
        "numbers_found": [],
        "numbers_missing": list(numbers_required),
        "any_of": anchors,
        "any_of_found": [],
        "source_matched": False,
        "reason": "",
    }
    if spec is None:
        details["reason"] = "fact has no loose_match spec"
        return details
    matched_ids: list[str] = []
    found_numbers: set[str] = set()
    found_anchors: set[str] = set()
    source_hit = False
    for claim_id, text, source_matched in candidates:
        if source_matched:
            source_hit = True
        _, per = fact_matches_loose(fact, text)
        found_numbers.update(per["numbers_found"])
        found_anchors.update(per["any_of_found"])
        if source_matched and per["covered"]:
            matched_ids.append(claim_id)
    details["numbers_found"] = sorted(found_numbers)
    details["numbers_missing"] = [n for n in numbers_required if n not in found_numbers]
    details["any_of_found"] = sorted(found_anchors)
    details["matched_claim_ids"] = matched_ids
    details["source_matched"] = source_hit
    if matched_ids:
        details["covered"] = True
        details["reason"] = (
            "covered by a claim matching all numbers, an anchor term, and the named source"
        )
    else:
        reasons: list[str] = []
        if details["numbers_missing"]:
            reasons.append(f"missing numbers: {', '.join(details['numbers_missing'])}")
        if anchors and not found_anchors:
            reasons.append("no anchor term found in claim")
        if not source_hit:
            reasons.append("no claim cites the named source")
        details["reason"] = "; ".join(reasons) if reasons else "no matching report claim"
    return details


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


def _span_text_matches(chunk_text: str, start: int, end: int, evidence_text: str) -> bool:
    """Compare the chunk span to the evidence text after an outer strip on both sides.

    Only leading/trailing whitespace is dropped from each side; characters
    inside the span are still compared verbatim. This deliberately does NOT use
    `normalize_match_text`: that would collapse inner whitespace, fold case or
    apply NFKC, which is a much weaker match than an offset check ought to be.
    """
    return chunk_text[start:end].strip() == evidence_text.strip()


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
    if not _span_text_matches(
        chunk.text, evidence.char_start, evidence.char_end, evidence.text
    ):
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


def ledger_metrics(graph: RunGraph, task: BenchmarkTask | None = None) -> dict[str, MetricValue]:
    """Diagnostics for the full claim ledger; never report-level quality."""
    ledger = build_claim_ledger(graph)
    claims = graph.claims
    total = len(claims)
    supported = sum(1 for claim in claims if _claim_is_supported(claim))
    verbatim = sum(1 for row in ledger["claims"] if row["verbatim_evidence"])
    texts = [normalize_match_text(claim.text) for claim in claims if claim.text.strip()]
    duplicates = len(texts) - len(set(texts))
    metrics = {
        "ledger_claim_count": MetricValue(
            name="ledger_claim_count",
            value=total,
            numerator=total,
            denominator=None,
            status=MetricStatus.MEASURED,
            note="all claims in the machine ledger; not a report claim count",
        ),
        "ledger_supported_rate": MetricValue(
            name="ledger_supported_rate",
            value=(supported / total) if total else None,
            numerator=supported,
            denominator=total or None,
            status=MetricStatus.MEASURED if total else MetricStatus.NOT_APPLICABLE,
            note="ledger diagnostic; not citation_support and not a report quality KPI",
        ),
        "ledger_unsupported_count": MetricValue(
            name="ledger_unsupported_count",
            value=total - supported,
            numerator=total - supported,
            denominator=total or None,
            status=MetricStatus.MEASURED if total else MetricStatus.NOT_APPLICABLE,
            note="all-claim ledger count; not the old major-claim denominator",
        ),
        "ledger_verbatim_rate": MetricValue(
            name="ledger_verbatim_rate",
            value=(verbatim / total) if total else None,
            numerator=verbatim,
            denominator=total or None,
            status=MetricStatus.MEASURED if total else MetricStatus.NOT_APPLICABLE,
            note="claim text equals a supporting evidence sentence; constructional ceiling",
        ),
        "ledger_duplicate_rate": MetricValue(
            name="ledger_duplicate_rate",
            value=(duplicates / total) if total else None,
            numerator=duplicates,
            denominator=total or None,
            status=MetricStatus.MEASURED if total else MetricStatus.NOT_APPLICABLE,
            note="normalized duplicate claims in the ledger",
        ),
        "ledger_claim_kind_counts": MetricValue(
            name="ledger_claim_kind_counts",
            value=None,
            status=MetricStatus.MEASURED if total else MetricStatus.NOT_APPLICABLE,
            note="table/figure/truncated claims stay in the ledger but are excluded from report metrics",
            details={"counts": ledger["claim_kind_counts"]},
        ),
    }
    if task is not None and task.critical_facts:
        metrics["ledger_claims_per_fact"] = MetricValue(
            name="ledger_claims_per_fact",
            value=total / len(task.critical_facts),
            numerator=total,
            denominator=len(task.critical_facts),
            status=MetricStatus.MEASURED,
            note="ledger over-expansion diagnostic; not a report completeness score",
        )
    return metrics


def _report_fact_coverage(
    task: BenchmarkTask, graph: RunGraph, selected: list[Claim]
) -> tuple[int, list[dict[str, Any]]]:
    covered = 0
    details: list[dict[str, Any]] = []
    sources_by_id = {source.id: source for source in graph.sources}
    for fact in task.critical_facts:
        phrases = [normalize_match_text(phrase) for phrase in fact.must_match]
        candidates = [
            claim
            for claim in selected
            if all(phrase in normalize_match_text(claim.text) for phrase in phrases)
        ]
        if not candidates:
            details.append(
                {"fact_id": fact.id, "covered": False, "reason": "no report claim contains all phrases"}
            )
            continue
        spec = task.source(fact.source_key)
        matched_source = False
        for claim in candidates:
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
                    "reason": f"report evidence does not come from {fact.source_key}",
                }
            )
            continue
        covered += 1
        details.append(
            {"fact_id": fact.id, "covered": True, "claim_ids": [claim.id for claim in candidates]}
        )
    return covered, details


def _loose_report_fact_details(
    task: BenchmarkTask, graph: RunGraph, selected: list[Claim]
) -> list[dict[str, Any]]:
    sources_by_id = {source.id: source for source in graph.sources}
    details: list[dict[str, Any]] = []
    for fact in task.critical_facts:
        spec = task.source(fact.source_key)
        candidates: list[tuple[str, str, bool]] = []
        for claim in selected:
            matched = any(
                source_matches(spec, sources_by_id[evidence.source_version_id])
                for evidence in graph.supports.get(claim.id, [])
                if evidence.source_version_id in sources_by_id
            )
            candidates.append((claim.id, claim.text, matched))
        details.append(loose_fact_details(fact, candidates))
    return details


def _loose_coverage_metric(
    task: BenchmarkTask, graph: RunGraph, selected: list[Claim], *, n: int
) -> MetricValue:
    facts = task.critical_facts
    missing_spec = [fact.id for fact in facts if fact.loose_match is None]
    if not facts or missing_spec:
        detail = (
            f"loose_match spec missing for fact(s): {', '.join(missing_spec)}"
            if missing_spec
            else "task declares no critical facts"
        )
        return MetricValue(
            name="report_critical_fact_coverage_loose",
            value=None,
            status=MetricStatus.NOT_APPLICABLE,
            note=f"{LOOSE_COVERAGE_NOTE}; {detail}",
        )
    if n == 0:
        return MetricValue(
            name="report_critical_fact_coverage_loose",
            value=None,
            status=MetricStatus.NOT_MEASURED,
            note=f"{LOOSE_COVERAGE_NOTE}; no eligible report claims in this run",
        )
    details = _loose_report_fact_details(task, graph, selected)
    covered = sum(1 for item in details if item["covered"])
    return MetricValue(
        name="report_critical_fact_coverage_loose",
        value=covered / len(facts),
        numerator=covered,
        denominator=len(facts),
        status=MetricStatus.MEASURED,
        note=LOOSE_COVERAGE_NOTE,
        details={"facts": details},
    )


def _report_source_coverage(
    task: BenchmarkTask, graph: RunGraph, selected: list[Claim]
) -> MetricValue:
    if not task.required_source_keys:
        return MetricValue(
            name="report_source_coverage",
            value=None,
            status=MetricStatus.NOT_APPLICABLE,
            note="task declares no required sources",
        )
    sources_by_id = {source.id: source for source in graph.sources}
    selected_sources = [
        sources_by_id[evidence.source_version_id]
        for claim in selected
        for evidence in graph.supports.get(claim.id, [])
        if evidence.source_version_id in sources_by_id
    ]
    covered = [
        key
        for key in task.required_source_keys
        if any(source_matches(task.source(key), source) for source in selected_sources)
    ]
    missing = [key for key in task.required_source_keys if key not in covered]
    return MetricValue(
        name="report_source_coverage",
        value=len(covered) / len(task.required_source_keys),
        numerator=len(covered),
        denominator=len(task.required_source_keys),
        status=MetricStatus.MEASURED,
        note="distinct required sources cited by report claims; not a retrieval metric",
        details={"covered": covered, "missing": missing},
    )


def report_metrics(
    graph: RunGraph, task: BenchmarkTask, check: CitationCheck
) -> dict[str, MetricValue]:
    """Report-level metrics only; ledger diagnostics live in `ledger_metrics`."""
    selected = select_report_claims(graph, task=task)
    n = len(selected)
    verbatim = sum(
        1
        for claim in selected
        if any(ev.text.strip() == claim.text.strip() for ev in graph.supports.get(claim.id, []))
    )
    metrics: dict[str, MetricValue] = {
        "report_claim_count": MetricValue(
            name="report_claim_count",
            value=n,
            numerator=n,
            denominator=None,
            status=MetricStatus.MEASURED,
            note="selected, supported, report-eligible claims; excludes table/figure/truncated",
        ),
        "report_citation_support": MetricValue(
            name="report_citation_support",
            value=None,
            status=MetricStatus.NOT_MEASURED,
            note="needs a separate report-level judge calibrated against human labels",
        ),
        "report_verbatim_rate": MetricValue(
            name="report_verbatim_rate",
            value=(verbatim / n) if n else None,
            numerator=verbatim,
            denominator=n or None,
            status=MetricStatus.MEASURED if n else MetricStatus.NOT_MEASURED,
            note="report claims whose text equals a supporting evidence sentence",
        ),
    }
    if n == 0:
        metrics.update(
            {
                "report_unsupported_rate": MetricValue(
                    name="report_unsupported_rate",
                    value=None,
                    status=MetricStatus.NOT_MEASURED,
                    note="no eligible report claims in this run",
                ),
                "report_citation_locatability": MetricValue(
                    name="report_citation_locatability",
                    value=None,
                    status=MetricStatus.NOT_MEASURED,
                    note="no eligible report claims in this run",
                ),
                "report_critical_fact_coverage": MetricValue(
                    name="report_critical_fact_coverage",
                    value=None,
                    status=MetricStatus.NOT_MEASURED if task.critical_facts else MetricStatus.NOT_APPLICABLE,
                    note="no eligible report claims in this run",
                ),
                "report_completeness": MetricValue(
                    name="report_completeness",
                    value=None,
                    status=MetricStatus.NOT_MEASURED if task.critical_facts else MetricStatus.NOT_APPLICABLE,
                    note="no eligible report claims in this run",
                ),
                "report_critical_fact_coverage_loose": _loose_coverage_metric(
                    task, graph, [], n=0
                ),
                "report_source_coverage": _report_source_coverage(task, graph, []),
                "report_concision": MetricValue(
                    name="report_concision",
                    value=None,
                    status=MetricStatus.NOT_MEASURED,
                    note="no eligible report claims in this run",
                ),
            }
        )
        return metrics

    locatable = sum(
        1
        for claim in selected
        if any(ev.id in check.passed_evidence_ids for ev in graph.supports.get(claim.id, []))
    )
    covered, fact_details = _report_fact_coverage(task, graph, selected)
    report_text = render_research_report(graph, task=task)
    metrics.update(
        {
            "report_unsupported_rate": MetricValue(
                name="report_unsupported_rate",
                value=0.0,
                numerator=0,
                denominator=n,
                status=MetricStatus.MEASURED,
                note="report claims are selected only from SUPPORTED; zero is constructional, not a support judgment",
            ),
            "report_citation_locatability": MetricValue(
                name="report_citation_locatability",
                value=locatable / n,
                numerator=locatable,
                denominator=n,
                status=MetricStatus.MEASURED,
                note="report claims with at least one locatable supporting evidence",
                details={"claim_ids": [claim.id for claim in selected]},
            ),
            "report_critical_fact_coverage": MetricValue(
                name="report_critical_fact_coverage",
                value=(covered / len(task.critical_facts)) if task.critical_facts else None,
                numerator=covered,
                denominator=len(task.critical_facts) or None,
                status=MetricStatus.MEASURED if task.critical_facts else MetricStatus.NOT_APPLICABLE,
                note="critical fact covered by a selected report claim and named source",
                details={"facts": fact_details},
            ),
            "report_completeness": MetricValue(
                name="report_completeness",
                value=(covered / len(task.critical_facts)) if task.critical_facts else None,
                numerator=covered,
                denominator=len(task.critical_facts) or None,
                status=MetricStatus.MEASURED if task.critical_facts else MetricStatus.NOT_APPLICABLE,
                note="alias of report_critical_fact_coverage for baseline comparability",
            ),
            "report_critical_fact_coverage_loose": _loose_coverage_metric(
                task, graph, selected, n=n
            ),
            "report_source_coverage": _report_source_coverage(task, graph, selected),
            "report_concision": MetricValue(
                name="report_concision",
                value=len(report_text) / n,
                numerator=len(report_text),
                denominator=n,
                status=MetricStatus.MEASURED,
                note="characters per selected report claim; not a quality score",
            ),
        }
    )
    return metrics


def phrase_in_text(phrase: str, text: str) -> bool:
    """True when `phrase` occurs in `text` under hyphen-tolerant matching.

    PDF extraction leaves a hyphen where a word was split across a line
    (`irrel- evant`, `denois- ing`) but keeps it for real compounds
    (`multi-stage`). A single rule cannot tell the two apart without a
    dictionary, so both readings are accepted: hyphen kept, and hyphen dropped
    on both sides. Matching `irrelevant` against `irrel- evant` should not fail
    because of a typesetting artifact.
    """
    wanted = normalize_match_text(phrase)
    body = normalize_match_text(text)
    if wanted in body:
        return True
    return wanted.replace("-", "") in body.replace("-", "")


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
        candidates = [
            claim
            for claim in graph.claims
            if all(phrase_in_text(phrase, claim.text) for phrase in fact.must_match)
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
        if field_name not in IDENTITY_FIELDS:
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


def _reachable_local_path(local_path: str | None) -> bool:
    """True if `local_path` points at an existing file on disk.

    Relative paths resolve against `REPO_ROOT`, not the process CWD: the
    benchmark can be launched from an arbitrary working directory, and the CWD
    is not an anchor of the corpus's identity. Absolute paths are used as-is;
    unreachable paths do not count as documents read. A directory is not a
    document, so an existing directory on disk does not count either.
    """
    if not local_path:
        return False
    path = Path(local_path)
    if not path.is_absolute():
        path = REPO_ROOT / path
    return path.is_file()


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
    llm_calls = getattr(budget, "llm_calls", None)
    input_tokens = getattr(budget, "llm_input_tokens", None)
    output_tokens = getattr(budget, "llm_output_tokens", None)
    complete = getattr(budget, "llm_token_usage_complete", None)
    both_present = input_tokens is not None and output_tokens is not None
    cost_value = getattr(budget, "cost_usd", None)
    cost_configured = bool(getattr(budget, "cost_price_configured", False)) or (
        cost_value is not None and cost_value > 0
    )

    def _token_status() -> str:
        # Three-state token accounting: no calls -> N/A; a known usage gap
        # (flag False) -> NOT_MEASURED; flag True, or a legacy row (None) with
        # both counters present -> MEASURED; otherwise NOT_MEASURED.
        if llm_calls == 0:
            return MetricStatus.NOT_APPLICABLE.value
        if complete is False:
            return MetricStatus.NOT_MEASURED.value
        if both_present:
            return MetricStatus.MEASURED.value
        return MetricStatus.NOT_MEASURED.value

    def _token_entry(tok: int | None) -> dict[str, Any]:
        status = _token_status()
        return {"value": tok if status == MetricStatus.MEASURED.value else None, "status": status}

    if _token_status() == MetricStatus.MEASURED.value:
        total_entry: dict[str, Any] = {
            "value": input_tokens + output_tokens,
            "status": MetricStatus.MEASURED.value,
        }
    else:
        total_entry = {"value": None, "status": _token_status()}
    cost_value = cost_value if cost_configured else None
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
            "value": cost_value,
            "status": (
                MetricStatus.NOT_APPLICABLE.value
                if cost_value is None
                else MetricStatus.MEASURED.value
            ),
            "note": (
                "price_per_million not configured; no USD estimate"
                if cost_value is None
                else "derived from configured price_per_million"
            ),
        },
        "documents_read": {
            "value": sum(
                1 for source in graph.sources if _reachable_local_path(source.local_path)
            ),
            "status": MetricStatus.MEASURED.value,
            "note": (
                "reachable local paths only (relative paths resolve against the repository "
                "root); in local mode this is the supplied corpus fed to the run, not a "
                "discovery outcome"
            ),
        },
        "wall_clock_seconds": {"value": wall_clock, "status": MetricStatus.MEASURED.value},
        "memo_chars": {"value": len(render_memo(graph)), "status": MetricStatus.MEASURED.value},
        "llm_input_tokens": _token_entry(input_tokens),
        "llm_output_tokens": _token_entry(output_tokens),
        "llm_total_tokens": total_entry,
    }


def _seed_method_report(labels_path: str | Path) -> dict[str, Any] | None:
    """Run the seed audit entry by file location; any failure -> None.

    The audit entry lives under ``scripts/`` as a CLI contract; the metric
    wraps it so the reported numbers are the audited seed counts rather than a
    second hand-computed copy. A missing file, a non-seed corpus, or any
    validation error degrades to NOT_MEASURED instead of raising: a benchmark
    scorecard must not crash on an optional label file.
    """
    script = REPO_ROOT / "scripts" / "audit_seed_methods.py"
    try:
        if not Path(labels_path).is_file():
            return None
        spec = importlib.util.spec_from_file_location("audit_seed_methods", script)
        if spec is None or spec.loader is None:
            return None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        labels = module.load_seed_labels(labels_path)
        return module.audit(labels)
    except Exception:
        return None


def method_acquisition_metric(labels_path: str | Path | None = None) -> MetricValue:
    """§21's L1-L4 block over the six-paper P8 seed (P2 closure).

    With a valid seed label file the six shared seed papers are audited
    directly (L1/L2/L4 only; L3 is CONFIG_GATED, describer=none, and stays out
    of the denominator). Without a usable seed file - no path, missing file, or
    a non-seed corpus - the metric stays NOT_MEASURED rather than borrowing
    the 40-paper domain numbers: that would attach a different denominator to
    a different corpus.
    """
    if labels_path:
        report = _seed_method_report(labels_path)
        if report is not None:
            cells = report["cells"]
            numerator = int(cells["present"])
            denominator = int(cells["denominator"])
            value = numerator / denominator if denominator else None
            note = (
                "6 篇种子（PROVISIONAL，model-annotated）L1/L2/L4 逐格核对；"
                "L3 CONFIG_GATED (describer=none)，单列且不进分母；"
                "本数字仅为 6 篇种子，非 40 篇域级，不可外推到全领域"
            )
            return MetricValue(
                name="method_acquisition",
                value=value,
                numerator=numerator,
                denominator=denominator,
                status=MetricStatus.MEASURED,
                note=note,
                details={
                    "corpus": report["corpus"],
                    "annotation_status": report["annotation_status"],
                    "l3_status": report["l3_status"],
                    "layers": report["layers"],
                },
            )
    return MetricValue(
        name="method_acquisition",
        value=None,
        status=MetricStatus.NOT_MEASURED,
        note=(
            "§21 L1-L4 needs a per-domain labelled corpus (present/absent/ambiguous + "
            "quote/location); the seed tasks have none, so no A/C/gaps are reported"
        ),
    )


def _method_description_coverage(
    profiles: list, events: list, llm_calls: int
) -> MetricValue:
    """How many papers actually got a validated L3 description.

    `llm_calls` alone cannot tell "3 calls succeeded" from "3 calls were refused
    for a dead key": in the 2026-12-04 real-model run both read as `3`, and only
    the events said 402. A profile counts as covered when `L3` left
    `missing_layers`, i.e. at least one point passed the four defences.
    """
    if not profiles:
        return MetricValue(
            name="method_description_coverage",
            value=None,
            status=MetricStatus.NOT_APPLICABLE,
            note="run registered no method profile, so there is no L3 denominator",
        )
    rejected = [e for e in events if e.failure_type == FailureType.METHOD_DESCRIPTION_REJECTED]
    skipped = [e for e in events if e.failure_type == FailureType.METHOD_DESCRIPTION_SKIPPED]
    if not llm_calls and not rejected and not skipped:
        return MetricValue(
            name="method_description_coverage",
            value=None,
            status=MetricStatus.NOT_APPLICABLE,
            note=(
                "describer not configured (llm_calls=0 and no L3 attempt); "
                "L3 stays CONFIG_GATED and is not counted as missing"
            ),
        )
    total = len(profiles)
    obtained = sum(1 for p in profiles if "L3" not in (p.missing_layers or []))
    kinds = sorted(
        {str(e.payload.get("error_kind")) for e in rejected if e.payload.get("error_kind")}
    )
    note = f"{obtained}/{total} 篇有通过校验的 L3 描述；失败调用 {len(rejected)} 次"
    if kinds:
        note += f"（{', '.join(kinds)}）"
    if skipped:
        note += f"；跳过 {len(skipped)} 篇"
    if rejected:
        note += f"；首条失败：{(rejected[0].message or '')[:160]}"
    return MetricValue(
        name="method_description_coverage",
        value=obtained / total,
        numerator=obtained,
        denominator=total,
        status=MetricStatus.MEASURED,
        note=note,
        details={
            "error_kinds": kinds,
            "rejected_calls": len(rejected),
            "skipped_profiles": len(skipped),
        },
    )


def method_description_coverage(session: Session, run_id: str, llm_calls: int) -> MetricValue:
    """Read the two tables the metric needs and score them."""
    profiles = SqlMethodProfileRepository(session).list_by_run(run_id)
    events = SqlEventRepository(session).list_by_run(run_id)
    return _method_description_coverage(profiles, events, llm_calls)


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
    l3_coverage = method_description_coverage(session, run_id, run.budget.llm_calls)
    notes: list[str] = []
    if (
        l3_coverage.status == MetricStatus.MEASURED
        and l3_coverage.denominator
        and l3_coverage.numerator < l3_coverage.denominator
    ):
        notes.append(f"L3 coverage {l3_coverage.note}")
    metrics = {
        "unsupported_claim_rate": unsupported_claim_rate(graph.claims),
        "citation_locatability": citation_locatability(check),
        "citation_support": citation_support_metric(),
        "citation_completeness": citation_completeness(task, graph),
        "source_coverage": source_coverage(task, graph, mode=mode),
        "contradiction_recall": contradiction_recall(task, graph),
        "traceability": traceability(graph.claims, graph, check),
        "conclusion_claim_coverage": conclusion_claim_coverage(session, graph, run_id),
        "forbidden_claims": forbidden_claim_rate(task, graph),
        "method_acquisition": method_acquisition_metric(),
        "method_description_coverage": l3_coverage,
    }
    metrics.update(ledger_metrics(graph, task))
    metrics.update(report_metrics(graph, task, check))
    return Scorecard(
        task_id=task.id,
        run_id=run_id,
        variant=variant,
        mode=mode,
        status=MetricStatus.MEASURED,
        metrics=metrics,
        cost=cost_report(session, graph, run_id),
        notes=notes,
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
        note=(
            "supported claim with at least one complete claim->evidence->chunk->source "
            "chain; the conclusion->claim hop is not tested (memo conclusion sentences "
            "carry no claim id)"
        ),
        details={"untraced_claim_ids": missing[:20]},
    )


def conclusion_claim_coverage(session: Session, graph: RunGraph, run_id: str) -> MetricValue:
    """Share of conclusion sentences carrying at least one SUPPORTED claim id.

    The conclusion paragraph is aggregated count prose (two sentences in both
    branches), so the denominator is near-degenerate: this ratio can count a
    sentence only against a claim that already exists in the graph as SUPPORTED,
    and it must not be read as evidence-level traceability.
    """
    note = (
        "结论段是聚合计数散文（2 句），该指标接近退化，不能当证据级 traceability; "
        "the conclusion paragraph is aggregated 2-sentence prose, so this near-degenerate "
        "ratio must not be read as evidence-level traceability"
    )
    events = [
        event
        for event in SqlEventRepository(session).list_by_run(run_id)
        if event.event_type == EventType.CONCLUSION_BASIS
    ]
    if not events:
        return MetricValue(
            name="conclusion_claim_coverage",
            value=None,
            status=MetricStatus.NOT_MEASURED,
            note=note,
        )
    payload = events[-1].payload or {}
    sentences = payload.get("sentences") or []
    supported_ids = {
        claim.id for claim in graph.claims if claim.status == ClaimStatus.SUPPORTED
    }
    denominator = len(sentences)
    if denominator == 0:
        return MetricValue(
            name="conclusion_claim_coverage",
            value=None,
            status=MetricStatus.NOT_MEASURED,
            note=note,
        )
    numerator = sum(
        1
        for sentence in sentences
        if any(
            claim_id in supported_ids
            for claim_id in (sentence.get("claim_ids") or [])
        )
    )
    return MetricValue(
        name="conclusion_claim_coverage",
        value=numerator / denominator,
        numerator=numerator,
        denominator=denominator,
        status=MetricStatus.MEASURED,
        note=note,
    )

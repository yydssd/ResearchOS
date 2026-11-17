"""Two deterministic extractive controls for P8.

A control answers a narrow question: *does the structured pipeline recover the
critical facts that a plain concatenation of the same corpus contains?* It is
not Baseline A/B (those need an LLM and are `NOT_MEASURED`), and its citations
are verbatim by construction, so `unsupported_claim_rate` cannot fail. Reporting
that limitation is part of the result, not a footnote.
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass
from pathlib import Path

from research_os.benchmark.metrics import (
    MetricStatus,
    MetricValue,
    Scorecard,
    citation_support_metric,
    method_acquisition_metric,
    normalize_match_text,
)
from research_os.benchmark.tasks import BenchmarkTask, REPO_ROOT
from research_os.documents.chunks import chunk_pages
from research_os.documents.loader import load_document
from research_os.research.evidence_extractor import HeuristicEvidenceExtractor

_STOPWORDS = {
    "a", "an", "the", "is", "are", "do", "does", "can", "could", "of", "for", "in", "on",
    "to", "and", "or", "with", "by", "as", "at", "from", "that", "this", "these", "those",
    "how", "what", "which", "when", "where", "why", "it", "its", "be", "been", "while",
    "into", "than", "then", "their", "there", "we", "our",
}


@dataclass
class ControlClaim:
    text: str
    source_key: str
    quote: str
    chunk_index: int
    char_start: int
    char_end: int


@dataclass
class ControlArtifact:
    task_id: str
    variant: str
    claims: list[ControlClaim]
    chars: int
    documents: int
    elapsed_seconds: float


def _load_claims(task: BenchmarkTask, root: Path) -> tuple[list[ControlClaim], int, float]:
    started = time.perf_counter()
    claims: list[ControlClaim] = []
    documents = 0
    extractor = HeuristicEvidenceExtractor()
    for spec in task.sources:
        path = spec.resolved(root)
        if not path.exists():
            continue
        pages = load_document(path, spec.source_type or "auto")
        chunks = chunk_pages(pages, f"control-{task.id}-{spec.key}")
        evidences = extractor.extract(chunks)
        documents += 1
        for evidence in evidences:
            claims.append(
                ControlClaim(
                    text=evidence.text,
                    source_key=spec.key,
                    quote=evidence.text,
                    chunk_index=evidence.chunk_index if hasattr(evidence, "chunk_index") else 0,
                    char_start=evidence.char_start or 0,
                    char_end=evidence.char_end or 0,
                )
            )
    return claims, documents, time.perf_counter() - started


def _tokens(text: str) -> set[str]:
    return {
        token
        for token in re.findall(r"[a-z0-9]+", text.lower())
        if token not in _STOPWORDS and len(token) > 1
    }


def build_concat_control(task: BenchmarkTask, *, root: Path = REPO_ROOT) -> ControlArtifact:
    claims, documents, elapsed = _load_claims(task, root)
    return ControlArtifact(
        task_id=task.id,
        variant="control_concat",
        claims=claims,
        chars=sum(len(claim.text) for claim in claims),
        documents=documents,
        elapsed_seconds=elapsed,
    )


def build_rag_control(
    task: BenchmarkTask, *, root: Path = REPO_ROOT, top_k: int = 12
) -> ControlArtifact:
    claims, documents, elapsed = _load_claims(task, root)
    question = _tokens(task.question)
    ranked = sorted(
        claims,
        key=lambda claim: (
            -len(question & _tokens(claim.text)),
            claim.source_key,
            claim.char_start,
        ),
    )
    selected = ranked[:top_k]
    selected.sort(key=lambda claim: (claim.source_key, claim.char_start))
    return ControlArtifact(
        task_id=task.id,
        variant="control_rag",
        claims=selected,
        chars=sum(len(claim.text) for claim in selected),
        documents=documents,
        elapsed_seconds=elapsed,
    )


def _fact_coverage(task: BenchmarkTask, artifact: ControlArtifact) -> MetricValue:
    if not task.critical_facts:
        return MetricValue(
            name="citation_completeness",
            value=None,
            status=MetricStatus.NOT_APPLICABLE,
            note="task declares no critical facts",
        )
    covered = 0
    details = []
    for fact in task.critical_facts:
        phrases = [normalize_match_text(phrase) for phrase in fact.must_match]
        candidates = [
            claim
            for claim in artifact.claims
            if claim.source_key == fact.source_key
            and all(phrase in normalize_match_text(claim.text) for phrase in phrases)
        ]
        if candidates:
            covered += 1
            details.append({"fact_id": fact.id, "covered": True})
        else:
            details.append({"fact_id": fact.id, "covered": False, "reason": "no matching sentence"})
    return MetricValue(
        name="citation_completeness",
        value=covered / len(task.critical_facts),
        numerator=covered,
        denominator=len(task.critical_facts),
        status=MetricStatus.MEASURED,
        note="critical fact present as one extracted sentence from the named source",
        details={"facts": details},
    )


def _forbidden(task: BenchmarkTask, artifact: ControlArtifact) -> MetricValue:
    if not task.forbidden_claims:
        return MetricValue(
            name="forbidden_claims",
            value=None,
            status=MetricStatus.NOT_APPLICABLE,
            note="task declares no forbidden claims",
        )
    if not artifact.claims:
        return MetricValue(
            name="forbidden_claims",
            value=None,
            status=MetricStatus.NOT_APPLICABLE,
            note="control has no claims, so there is no denominator",
        )
    violations = []
    phrases = [normalize_match_text(phrase) for phrase in task.forbidden_claims]
    for claim in artifact.claims:
        text = normalize_match_text(claim.text)
        for phrase in phrases:
            if phrase and phrase in text:
                violations.append({"text": claim.text, "phrase": phrase})
    return MetricValue(
        name="forbidden_claims",
        value=len(violations) / len(artifact.claims),
        numerator=len(violations),
        denominator=len(artifact.claims),
        status=MetricStatus.MEASURED,
        note="expected 0; a dump can only repeat what the corpus says",
        details={"violations": violations[:20]},
    )


def score_control(task: BenchmarkTask, artifact: ControlArtifact) -> Scorecard:
    claims = len(artifact.claims)
    metrics = {
        "unsupported_claim_rate": MetricValue(
            name="unsupported_claim_rate",
            value=0.0 if claims else None,
            numerator=0 if claims else None,
            denominator=claims or None,
            status=MetricStatus.MEASURED if claims else MetricStatus.NOT_APPLICABLE,
            note="every control claim is a verbatim sentence; this metric cannot fail by construction",
            details={"major_claims": claims, "total_claims": claims},
        ),
        "citation_locatability": MetricValue(
            name="citation_locatability",
            value=1.0 if claims else None,
            numerator=claims if claims else None,
            denominator=claims or None,
            status=MetricStatus.MEASURED if claims else MetricStatus.NOT_APPLICABLE,
            note="quote is the sentence itself; locatability is assumed, not tested",
        ),
        "citation_support": citation_support_metric(),
        "citation_completeness": _fact_coverage(task, artifact),
        "source_coverage": MetricValue(
            name="source_coverage",
            value=None,
            status=MetricStatus.NOT_APPLICABLE,
            note="control reads every task source; coverage would measure the task file",
        ),
        "contradiction_recall": MetricValue(
            name="contradiction_recall",
            value=None,
            status=MetricStatus.NOT_APPLICABLE,
            note="an extractive control makes no contradiction assessment",
        ),
        "traceability": MetricValue(
            name="traceability",
            value=1.0 if claims else None,
            numerator=claims if claims else None,
            denominator=claims or None,
            status=MetricStatus.MEASURED if claims else MetricStatus.NOT_APPLICABLE,
            note="claim and quote are the same string by construction",
        ),
        "forbidden_claims": _forbidden(task, artifact),
        "method_acquisition": method_acquisition_metric(),
    }
    return Scorecard(
        task_id=task.id,
        run_id=None,
        variant=artifact.variant,
        mode="local",
        status=MetricStatus.MEASURED,
        metrics=metrics,
        cost={
            "claims": {"value": claims, "status": MetricStatus.MEASURED.value},
            "chars": {"value": artifact.chars, "status": MetricStatus.MEASURED.value},
            "documents_read": {"value": artifact.documents, "status": MetricStatus.MEASURED.value},
            "wall_clock_seconds": {
                "value": round(artifact.elapsed_seconds, 2),
                "status": MetricStatus.MEASURED.value,
            },
        },
        notes=["extractive control, NOT Baseline A/B; no model rewrote the text"],
    )


def control_scorecards(task: BenchmarkTask, *, root: Path = REPO_ROOT) -> list[Scorecard]:
    return [
        score_control(task, build_concat_control(task, root=root)),
        score_control(task, build_rag_control(task, root=root)),
    ]

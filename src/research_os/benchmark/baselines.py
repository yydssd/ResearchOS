"""Baseline A/B interfaces for P8 — prompts and recorded reports only.

Baseline A (search -> concatenate -> one-shot report) and Baseline B (search ->
RAG -> report) both need a language model to write the report. This machine has
no model credential, so the harness must not invent baseline numbers. What it
can do:
- build the exact prompts (reviewable, testable);
- read a report recorded once by an external model and score it deterministically.

`run_baseline` is therefore a `NOT_MEASURED` scorecard unless a recorded report
exists, and the scorecard says which model produced it (or that none did).
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from pydantic import BaseModel, Field

from research_os.benchmark.metrics import (
    MetricStatus,
    MetricValue,
    Scorecard,
    citation_support_metric,
    method_acquisition_metric,
    normalize_match_text,
)
from research_os.benchmark.tasks import BenchmarkTask, REPO_ROOT
from research_os.documents.loader import load_document

_SYSTEM = (
    "You are a research assistant writing a short evidence report. "
    "You may only use the supplied material; you have no tools and no memory of other papers. "
    "Every claim must end with a citation of the form [source_key] and must include a verbatim "
    "quote of at most 25 words from that source. If the material does not support a claim, omit it. "
    "Return JSON only: {\"claims\": [{\"text\": str, \"source_key\": str, \"quote\": str}]}."
)


class BaselineClaim(BaseModel):
    text: str = Field(min_length=1)
    source_key: str = Field(min_length=1)
    quote: str = Field(min_length=1)


class BaselineReport(BaseModel):
    task_id: str
    variant: str = Field(pattern="^baseline_[ab]$")
    model: str
    created_at: str
    claims: list[BaselineClaim] = Field(min_length=2)


def _digest(task: BenchmarkTask, root: Path, max_chars: int = 1200) -> list[dict[str, str]]:
    digest = []
    for spec in task.sources:
        path = spec.resolved(root)
        pages = load_document(path, spec.source_type or "auto")
        body = re.sub(r"\s+", " ", " ".join(page.text for page in pages))
        digest.append({"source_key": spec.key, "title": spec.title, "text": body[:max_chars]})
    return digest


def build_baseline_a_prompt(
    task: BenchmarkTask, *, root: Path = REPO_ROOT, max_chars: int = 1200
) -> list[dict[str, str]]:
    """All retrieved material stuffed into one prompt — the honest Baseline A."""
    material = _digest(task, root, max_chars=max_chars)
    body = "\n\n".join(
        f"[{item['source_key']}] {item['title']}\n{item['text']}" for item in material
    )
    user = (
        f"Question: {task.question}\n\nMaterial:\n{body}\n\n"
        "Write at most 6 claims. Prefer quantitative findings tied to a dataset. "
        "Every quote must be a contiguous substring of the material above."
    )
    return [{"role": "system", "content": _SYSTEM}, {"role": "user", "content": user}]


def build_baseline_b_prompt(
    task: BenchmarkTask, *, root: Path = REPO_ROOT, top_k: int = 8
) -> list[dict[str, str]]:
    """Chunk-level retrieval before the one-shot answer — the honest Baseline B."""
    from research_os.benchmark.controls import build_rag_control

    artifact = build_rag_control(task, root=root, top_k=top_k)
    material = "\n\n".join(
        f"[{claim.source_key}] {claim.text}" for claim in artifact.claims
    )
    user = (
        f"Question: {task.question}\n\nRetrieved passages:\n{material}\n\n"
        "Write at most 6 claims. Every claim needs a [source_key] citation and a quote "
        "that is a contiguous substring of one retrieved passage."
    )
    return [{"role": "system", "content": _SYSTEM}, {"role": "user", "content": user}]


def read_recorded_report(path: str | Path) -> BaselineReport:
    return BaselineReport.model_validate(json.loads(Path(path).read_text(encoding="utf-8")))


def _corpus_texts(task: BenchmarkTask, root: Path) -> dict[str, str]:
    texts = {}
    for spec in task.sources:
        pages = load_document(spec.resolved(root), spec.source_type or "auto")
        texts[spec.key] = normalize_match_text(" ".join(page.text for page in pages))
    return texts


def _quote_ok(quote: str, body: str) -> bool:
    return normalize_match_text(quote) in body


def score_recorded_baseline(
    task: BenchmarkTask,
    report: BaselineReport,
    *,
    root: Path = REPO_ROOT,
) -> Scorecard:
    if report.task_id != task.id:
        return Scorecard(
            task_id=report.task_id,
            run_id=None,
            variant=report.variant,
            mode="recorded",
            status=MetricStatus.RUN_FAILED,
            notes=[f"report task_id {report.task_id} does not match {task.id}"],
        )
    texts = _corpus_texts(task, root)
    supported = [
        claim
        for claim in report.claims
        if claim.source_key in texts and _quote_ok(claim.quote, texts[claim.source_key])
    ]
    unsupported = len(report.claims) - len(supported)
    fact_covered = 0
    fact_details = []
    for fact in task.critical_facts:
        phrases = [normalize_match_text(phrase) for phrase in fact.must_match]
        hit = next(
            (
                claim
                for claim in supported
                if claim.source_key == fact.source_key
                and all(phrase in normalize_match_text(claim.text) for phrase in phrases)
            ),
            None,
        )
        fact_covered += 1 if hit else 0
        fact_details.append(
            {"fact_id": fact.id, "covered": bool(hit), "claim": hit.text if hit else None}
        )
    metrics = {
        "unsupported_claim_rate": MetricValue(
            name="unsupported_claim_rate",
            value=unsupported / len(report.claims),
            numerator=unsupported,
            denominator=len(report.claims),
            status=MetricStatus.MEASURED,
            note="a claim is supported only if its quote appears verbatim in the named source",
        ),
        "citation_locatability": MetricValue(
            name="citation_locatability",
            value=len(supported) / len(report.claims),
            numerator=len(supported),
            denominator=len(report.claims),
            status=MetricStatus.MEASURED,
            note="recorded report: quote substring check only; offsets are unavailable",
        ),
        "citation_support": citation_support_metric(),
        "citation_completeness": MetricValue(
            name="citation_completeness",
            value=fact_covered / len(task.critical_facts) if task.critical_facts else None,
            numerator=fact_covered,
            denominator=len(task.critical_facts) or None,
            status=MetricStatus.MEASURED if task.critical_facts else MetricStatus.NOT_APPLICABLE,
            note="critical fact stated by a supported claim from the named source",
            details={"facts": fact_details},
        ),
        "source_coverage": MetricValue(
            name="source_coverage",
            value=None,
            status=MetricStatus.NOT_APPLICABLE,
            note="recorded report does not expose discovery; coverage is not measurable",
        ),
        "contradiction_recall": MetricValue(
            name="contradiction_recall",
            value=None,
            status=MetricStatus.NOT_APPLICABLE,
            note="a one-shot report has no structured contradiction assessment",
        ),
        "traceability": MetricValue(
            name="traceability",
            value=len(supported) / len(report.claims),
            numerator=len(supported),
            denominator=len(report.claims),
            status=MetricStatus.MEASURED,
            note="quote resolves to the named source; no claim-level offsets exist",
        ),
        "forbidden_claims": MetricValue(
            name="forbidden_claims",
            value=None,
            status=MetricStatus.NOT_APPLICABLE,
            note="recorded report is short; forbidden-claim scan is not run",
        ),
        "method_acquisition": method_acquisition_metric(),
    }
    return Scorecard(
        task_id=task.id,
        run_id=None,
        variant=report.variant,
        mode="recorded",
        status=MetricStatus.MEASURED,
        metrics=metrics,
        cost={
            "claims": {"value": len(report.claims), "status": MetricStatus.MEASURED.value},
            "chars": {
                "value": sum(len(claim.text) for claim in report.claims),
                "status": MetricStatus.MEASURED.value,
            },
            "model": {"value": report.model, "status": MetricStatus.MEASURED.value},
        },
        notes=["recorded external baseline; deterministic quote check, not a live run"],
    )


def run_baseline(
    task: BenchmarkTask,
    variant: str,
    *,
    recorded_path: str | Path | None = None,
    root: Path = REPO_ROOT,
) -> Scorecard:
    if recorded_path is None:
        return Scorecard(
            task_id=task.id,
            run_id=None,
            variant=variant,
            mode="recorded",
            status=MetricStatus.NOT_MEASURED,
            notes=["no recorded baseline report and no LLM credential; nothing was run"],
        )
    return score_recorded_baseline(task, read_recorded_report(recorded_path), root=root)

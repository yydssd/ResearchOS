"""Baseline A/B interfaces for P8 — prompts and recorded reports only.

Baseline A (search -> concatenate -> one-shot report) and Baseline B (search ->
chunk-level RAG -> report) both need a language model to write the report. This
machine has no model credential, so the harness must not invent baseline numbers.
What it can do:
- build the exact prompts (reviewable, testable);
- read a report recorded once by an external model and score it deterministically.

`run_baseline` is therefore a `NOT_MEASURED` scorecard unless a recorded report
exists, and the scorecard says which model produced it (or that none did).

Baseline A feeds the whole supplied corpus into one prompt under an explicit
character budget; the audit records per-source lengths, what was truncated and
the corpus share. Baseline B chunks every source and retrieves the top-k chunks
by a deterministic token-overlap score; it does NOT reuse the extractive
`build_rag_control` sentences.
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

#: Default full-corpus budget for Baseline A. The corpus is ~180k-216k chars
#: per task, so this does not truncate in practice; it exists so a prompt can
#: still be audited when a caller passes a smaller explicit budget.
BASELINE_A_BUDGET_CHARS: int = 1_000_000

_STOPWORDS = {
    "a", "an", "the", "is", "are", "do", "does", "can", "could", "of", "for", "in", "on",
    "to", "and", "or", "with", "by", "as", "at", "from", "that", "this", "these", "those",
    "how", "what", "which", "when", "where", "why", "it", "its", "be", "been", "while",
    "into", "than", "then", "their", "there", "we", "our",
}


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


def _corpus_bodies(task: BenchmarkTask, root: Path) -> dict[str, str]:
    """Normalized per-source bodies, keyed by task-local source key."""
    bodies: dict[str, str] = {}
    for spec in task.sources:
        pages = load_document(spec.resolved(root), spec.source_type or "auto")
        bodies[spec.key] = normalize_match_text(" ".join(page.text for page in pages))
    return bodies


def _source_sections(task: BenchmarkTask, root: Path) -> dict[str, str | None]:
    sections: dict[str, str | None] = {}
    for spec in task.sources:
        pages = load_document(spec.resolved(root), spec.source_type or "auto")
        labels = [page.section for page in pages if page.section]
        sections[spec.key] = labels[0] if labels else None
    return sections


def _tokens(text: str) -> set[str]:
    return {
        token
        for token in re.findall(r"[a-z0-9]+", text.lower())
        if token not in _STOPWORDS and len(token) > 1
    }


# --------------------------------------------------------------------------- #
# Baseline A: full corpus under an explicit, auditable budget
# --------------------------------------------------------------------------- #


def build_baseline_a_bundle(
    task: BenchmarkTask,
    *,
    root: Path = REPO_ROOT,
    max_chars: int | None = None,
) -> tuple[list[dict[str, str]], dict]:
    """All retrieved material stuffed into one prompt — the honest Baseline A.

    Returns the chat messages plus an audit describing the budget, per-source
    lengths, truncation and the share of the corpus actually included. The
    prompt and the audit are built from the same material list, so the audit
    cannot claim text the prompt did not receive.
    """
    budget = BASELINE_A_BUDGET_CHARS if max_chars is None else max_chars
    bodies = _corpus_bodies(task, root)

    per_source: list[dict] = []
    material: list[tuple[str, str, str]] = []
    truncated_sources: list[str] = []
    remaining = budget

    for spec in task.sources:
        body = bodies[spec.key]
        truncated = False
        if len(body) <= remaining:
            included = body
        else:
            truncated = True
            included = body[: max(remaining, 0)]
        chars = len(included)
        remaining -= chars
        per_source.append(
            {"source_key": spec.key, "title": spec.title, "chars": chars, "truncated": truncated}
        )
        if truncated:
            truncated_sources.append(spec.key)
        if included:
            material.append((spec.key, spec.title, included))

    corpus_chars = sum(len(body) for body in bodies.values())
    total_chars = sum(entry["chars"] for entry in per_source)
    audit = {
        "variant": "baseline_a",
        "budget_chars": budget,
        "total_chars": total_chars,
        "corpus_chars": corpus_chars,
        "corpus_share": (total_chars / corpus_chars) if corpus_chars else 1.0,
        "per_source": per_source,
        "truncated_sources": truncated_sources,
    }

    body_blocks = "\n\n".join(f"[{key}] {title}\n{text}" for key, title, text in material)
    user = (
        f"Question: {task.question}\n\nMaterial:\n{body_blocks}\n\n"
        "Write at most 6 claims. Prefer quantitative findings tied to a dataset. "
        "Every quote must be a contiguous substring of the material above."
    )
    messages = [{"role": "system", "content": _SYSTEM}, {"role": "user", "content": user}]
    return messages, audit


def build_baseline_a_prompt(
    task: BenchmarkTask, *, root: Path = REPO_ROOT, max_chars: int | None = None
) -> list[dict[str, str]]:
    """All retrieved material stuffed into one prompt — the honest Baseline A."""
    messages, _audit = build_baseline_a_bundle(task, root=root, max_chars=max_chars)
    return messages


# --------------------------------------------------------------------------- #
# Baseline B: chunk-level retrieval, independent of the extractive control
# --------------------------------------------------------------------------- #


def _chunk_windows(body: str, chunk_chars: int, stride: int) -> list[tuple[int, int, int]]:
    """Fixed-overlap windows over one normalized body; offsets slice that body."""
    windows: list[tuple[int, int, int]] = []
    total = len(body)
    if total == 0:
        return windows
    start = 0
    index = 0
    while start < total:
        end = min(start + chunk_chars, total)
        windows.append((index, start, end))
        if end == total:
            break
        start += stride
        index += 1
    return windows


def build_baseline_b_bundle(
    task: BenchmarkTask,
    *,
    root: Path = REPO_ROOT,
    top_k: int = 12,
    chunk_chars: int = 800,
    stride: int | None = None,
) -> tuple[list[dict[str, str]], dict]:
    """Chunk-level retrieval before the one-shot answer — the honest Baseline B.

    Every source is chunked into fixed windows over its normalized body; chunks
    are ranked by deterministic question-token overlap. At least one chunk from
    each source is retained so no source drops out of the retrieval pool.
    """
    actual_stride = chunk_chars // 2 if stride is None else stride
    bodies = _corpus_bodies(task, root)
    sections = _source_sections(task, root)
    question_tokens = _tokens(task.question)

    candidates: list[dict] = []
    for spec in task.sources:
        body = bodies[spec.key]
        for index, start, end in _chunk_windows(body, chunk_chars, actual_stride):
            chunk_text = body[start:end]
            score = len(question_tokens & _tokens(chunk_text))
            candidates.append(
                {
                    "chunk_id": f"chk_{spec.key}_{index}",
                    "source_key": spec.key,
                    "section": sections.get(spec.key),
                    "char_start": start,
                    "char_end": end,
                    "score": score,
                    "text": chunk_text,
                }
            )

    def _rank_key(item: dict) -> tuple[int, str, int]:
        return (-item["score"], item["source_key"], item["char_start"])

    ranked = sorted(candidates, key=_rank_key)

    selected: dict[str, dict] = {}
    # Guarantee each source keeps its best chunk, then fill the remaining slots
    # from the global ranking.
    best_per_source: dict[str, dict] = {}
    for item in ranked:
        best_per_source.setdefault(item["source_key"], item)
    for item in best_per_source.values():
        selected[item["chunk_id"]] = item
    for item in ranked:
        if len(selected) >= top_k:
            break
        selected.setdefault(item["chunk_id"], item)

    retrieved = sorted(selected.values(), key=lambda item: (item["source_key"], item["char_start"]))
    audit = {
        "variant": "baseline_b",
        "top_k": top_k,
        "chunk_chars": chunk_chars,
        "stride": actual_stride,
        "total_chunks": len(candidates),
        "retrieved": [
            {
                "chunk_id": item["chunk_id"],
                "source_key": item["source_key"],
                "section": item["section"],
                "char_start": item["char_start"],
                "char_end": item["char_end"],
                "score": item["score"],
            }
            for item in retrieved
        ],
        "retrieved_chars": sum(item["char_end"] - item["char_start"] for item in retrieved),
    }

    blocks: list[str] = []
    for item in retrieved:
        section = f" · {item['section']}" if item["section"] else ""
        blocks.append(f"[{item['source_key']}]{section}\n{item['text']}")
    material = "\n\n".join(blocks)
    user = (
        f"Question: {task.question}\n\nRetrieved passages:\n{material}\n\n"
        "Write at most 6 claims. Every claim needs a [source_key] citation and a quote "
        "that is a contiguous substring of one retrieved passage."
    )
    messages = [{"role": "system", "content": _SYSTEM}, {"role": "user", "content": user}]
    return messages, audit


def build_baseline_b_prompt(
    task: BenchmarkTask, *, root: Path = REPO_ROOT, top_k: int = 12
) -> list[dict[str, str]]:
    """Chunk-level retrieval before the one-shot answer — the honest Baseline B."""
    messages, _audit = build_baseline_b_bundle(task, root=root, top_k=top_k)
    return messages


# --------------------------------------------------------------------------- #
# Recorded-report reading and deterministic scoring (unchanged semantics)
# --------------------------------------------------------------------------- #


def read_recorded_report(path: str | Path) -> BaselineReport:
    return BaselineReport.model_validate(json.loads(Path(path).read_text(encoding="utf-8")))


# Strip only a letter-to-letter discretionary hyphen at an actual PDF
# line wrap. Preserve the original match path for true compound words.
_PDF_WORD_WRAP = re.compile(r"(?<=[A-Za-z]{2})-[ 	]*\r?\n[ 	]*(?=[a-z]{2})")


def _corpus_texts(
    task: BenchmarkTask, root: Path
) -> tuple[dict[str, str], dict[str, tuple[tuple[str, str], ...]]]:
    texts: dict[str, str] = {}
    wrap_alternatives: dict[str, tuple[tuple[str, str], ...]] = {}
    for spec in task.sources:
        path = spec.resolved(root)
        st = (spec.source_type or "auto").lower()
        pages = load_document(path, st)
        texts[spec.key] = normalize_match_text(" ".join(page.text for page in pages))
        if st == "pdf" or (st == "auto" and path.suffix.lower() == ".pdf"):
            alternatives = []
            for page in pages:
                if page.table is not None:
                    continue
                repaired, wraps = _PDF_WORD_WRAP.subn("", page.text)
                if wraps:
                    alternatives.append((page.page_label, normalize_match_text(repaired)))
            wrap_alternatives[spec.key] = tuple(alternatives)
    return texts, wrap_alternatives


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
    texts, alternatives = _corpus_texts(task, root)
    supported = []
    wrap_matches = []
    for position, claim in enumerate(report.claims, start=1):
        quote = normalize_match_text(claim.quote)
        if not quote or claim.source_key not in texts:
            continue
        if quote in texts[claim.source_key]:
            supported.append(claim)
            continue
        page = next(
            (label for label, body in alternatives.get(claim.source_key, ()) if quote in body),
            None,
        )
        if page is not None:
            supported.append(claim)
            wrap_matches.append({"claim_index": position, "source_key": claim.source_key, "page": page})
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
            note="legacy proxy: quote not located in its named source; not semantic support",
        ),        "citation_locatability": MetricValue(
            name="citation_locatability",
            value=len(supported) / len(report.claims),
            numerator=len(supported),
            denominator=len(report.claims),
            status=MetricStatus.MEASURED,
            note="recorded report: substring or PDF word-wrap match; offsets are unavailable",
            details={"pdf_word_wrap_matches": wrap_matches},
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
    metrics.update(
        {
            "report_claim_count": MetricValue(
                name="report_claim_count",
                value=len(report.claims),
                numerator=len(report.claims),
                denominator=None,
                status=MetricStatus.MEASURED,
                note="recorded baseline report claim count",
            ),
            "report_unsupported_rate": MetricValue(
                name="report_unsupported_rate",
                value=unsupported / len(report.claims),
                numerator=unsupported,
                denominator=len(report.claims),
                status=MetricStatus.MEASURED,
                note="recorded baseline: quote not found in named source",
            ),
            "report_citation_locatability": MetricValue(
                name="report_citation_locatability",
                value=len(supported) / len(report.claims),
                numerator=len(supported),
                denominator=len(report.claims),
                status=MetricStatus.MEASURED,
                note="recorded baseline: substring or PDF word-wrap match (not semantic support)",
                details={"pdf_word_wrap_matches": wrap_matches},
            ),
            "report_citation_support": citation_support_metric(),
            "report_critical_fact_coverage": MetricValue(
                name="report_critical_fact_coverage",
                value=fact_covered / len(task.critical_facts) if task.critical_facts else None,
                numerator=fact_covered,
                denominator=len(task.critical_facts) or None,
                status=MetricStatus.MEASURED if task.critical_facts else MetricStatus.NOT_APPLICABLE,
                note="critical fact stated by a supported baseline claim from the named source",
                details={"facts": fact_details},
            ),
        }
    )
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

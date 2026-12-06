"""Retrieval-layer relevance evaluator for Baseline B (P6).

This measures only the chunk-level retrieval step that precedes the report:
whether the top-k chunks surfaced by ``build_baseline_b_bundle`` already contain
each critical fact, and how many required sources those chunks cover. It does
NOT score any report, claim, quote or completeness judgment, and it makes no
LLM or network call.

A fact hits only when one single retrieved chunk from the fact's named
``source_key`` contains every ``must_match`` phrase at once (case-insensitive,
whitespace-normalized, via the shared ``normalize_match_text``); phrases split
across several chunks do not count.

CLI:
    python scripts/eval_baseline_b_retrieval.py --tasks benchmarks/tasks --out report.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from research_os.benchmark.baselines import build_baseline_b_bundle  # noqa: E402
from research_os.benchmark.metrics import normalize_match_text  # noqa: E402
from research_os.benchmark.tasks import REPO_ROOT, load_tasks  # noqa: E402
from research_os.documents.loader import load_document  # noqa: E402

DEFAULT_KS: tuple[int, ...] = (6, 12, 24)

_BODY_CACHE: dict[tuple[str, str, int, int], str] = {}

NOTE = (
    "retrieval-layer metric only; not the Baseline B report score. "
    "A fact hits when a single retrieved chunk from the fact's named source "
    "contains every must_match phrase (case-insensitive, whitespace-normalized); "
    "cross-chunk concatenation does not count. No report/claim/completeness score is computed."
)


def _normalized_body(spec, root: Path) -> str:
    """One source's normalized body, cached by path + mtime + size."""
    path = spec.resolved(root)
    source_type = spec.source_type or "auto"
    stat = path.stat()
    key = (str(path), source_type, stat.st_mtime_ns, stat.st_size)
    body = _BODY_CACHE.get(key)
    if body is None:
        pages = load_document(path, source_type)
        body = normalize_match_text(" ".join(page.text for page in pages))
        _BODY_CACHE[key] = body
    return body


def _normalized_bodies(task, root: Path) -> dict[str, str]:
    """Per-source normalized bodies, matching the bundle's own corpus prep."""
    return {spec.key: _normalized_body(spec, root) for spec in task.sources}


def _fact_hits(fact, chunks: list[dict]) -> bool:
    """True iff one chunk from the fact's source holds every phrase together."""
    phrases = [normalize_match_text(phrase) for phrase in fact.must_match]
    phrases = [phrase for phrase in phrases if phrase]
    if not phrases:
        return False
    for chunk in chunks:
        if chunk["source_key"] != fact.source_key:
            continue
        text = normalize_match_text(chunk["text"])
        if all(phrase in text for phrase in phrases):
            return True
    return False


def _retrieved_chunks(task, bodies: dict[str, str], top_k: int) -> list[dict]:
    """Top-k chunks from the Baseline B bundle, with reconstructed chunk text."""
    _messages, audit = build_baseline_b_bundle(task, root=REPO_ROOT, top_k=top_k)
    chunks: list[dict] = []
    for entry in audit["retrieved"]:
        body = bodies[entry["source_key"]]
        text = body[entry["char_start"]:entry["char_end"]]
        chunks.append({"source_key": entry["source_key"], "text": text})
    return chunks


def evaluate(
    tasks_dir: str,
    ks: tuple[int, ...] = DEFAULT_KS,
    task_ids: set[str] | None = None,
) -> dict:
    """Evaluate retrieval-layer fact recovery and source coverage per task.

    Tasks are read from ``tasks_dir`` and ordered by ``task_id``. For every k in
    ``ks`` the bundle retrieves its top-k chunks; per-task and pooled totals are
    returned alongside the raw retrieved character counts. ``task_ids`` is an
    optional filter for callers that need the original five-task P8 slice rather
    than the full benchmark registry.
    """
    tasks = sorted(load_tasks(tasks_dir, root=REPO_ROOT), key=lambda task: task.id)
    if task_ids is not None:
        tasks = [task for task in tasks if task.id in task_ids]

    report_tasks: dict[str, dict] = {}
    totals_hits: dict[str, int] = {str(k): 0 for k in ks}
    total_facts = 0

    for task in tasks:
        bodies = _normalized_bodies(task, REPO_ROOT)
        facts = task.critical_facts
        total_facts += len(facts)
        required_limit = len(task.required_source_keys)

        hits_by_k: dict[str, int] = {}
        coverage_by_k: dict[str, int] = {}
        chars_by_k: dict[str, int] = {}

        for k in ks:
            chunks = _retrieved_chunks(task, bodies, top_k=k)
            hits = sum(1 for fact in facts if _fact_hits(fact, chunks))
            covered = len({chunk["source_key"] for chunk in chunks})
            if required_limit:
                covered = min(covered, required_limit)
            chars = sum(len(chunk["text"]) for chunk in chunks)

            key = str(k)
            hits_by_k[key] = hits
            coverage_by_k[key] = covered
            chars_by_k[key] = chars
            totals_hits[key] += hits

        denominator = len(facts)
        report_tasks[task.id] = {
            "facts": denominator,
            "hits": hits_by_k,
            "fact_chunk_hit_rate": {
                key: (hits_by_k[key] / denominator) if denominator else 0.0
                for key in hits_by_k
            },
            "source_coverage": coverage_by_k,
            "retrieved_chars": chars_by_k,
        }

    totals_denominator = total_facts
    totals = {
        "fact_chunk_hit_rate": {
            key: (totals_hits[key] / totals_denominator) if totals_denominator else 0.0
            for key in totals_hits
        },
        "hits": totals_hits,
        "facts": totals_denominator,
    }

    return {
        "ks": list(ks),
        "tasks": report_tasks,
        "totals": totals,
        "note": NOTE,
    }


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Baseline B retrieval-layer relevance evaluator (offline, deterministic)."
    )
    parser.add_argument("--tasks", required=True, help="directory containing task JSON files")
    parser.add_argument("--out", required=True, help="path to write the JSON report")
    return parser.parse_args()


def main() -> int:
    args = _parse_args()
    report = evaluate(args.tasks)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

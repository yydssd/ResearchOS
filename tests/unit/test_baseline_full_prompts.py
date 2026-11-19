"""Red cases for the frozen Baseline A/B contract (P8 full-corpus A, chunk B).

Baseline A must carry the whole corpus (or an explicit budget with an audit of
what was truncated); Baseline B must retrieve chunks, not the extractive
sentences returned by `build_rag_control`. These tests lock the contract the
encoding agent implements against; they are expected to fail against the
current implementation.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from research_os.benchmark.metrics import normalize_match_text
from research_os.benchmark.tasks import REPO_ROOT, BenchmarkTask, load_task
from research_os.documents.loader import load_document

TASK_PATH = REPO_ROOT / "benchmarks" / "tasks" / "aioir_001.json"


def _load_task() -> BenchmarkTask:
    return load_task(TASK_PATH, root=REPO_ROOT)


def _normalized_body(task: BenchmarkTask, spec, root: Path = REPO_ROOT) -> str:
    pages = load_document(spec.resolved(root), spec.source_type or "auto")
    return normalize_match_text(" ".join(page.text for page in pages))


def _user_content(messages: list[dict]) -> str:
    assert messages[0]["role"] == "system"
    assert messages[1]["role"] == "user"
    return messages[1]["content"]


# --------------------------------------------------------------------------- #
# Baseline A: full corpus, auditable budget, no 1200-char per-source cap
# --------------------------------------------------------------------------- #


def test_baseline_a_default_budget_constant_is_one_million() -> None:
    from research_os.benchmark import baselines

    assert baselines.BASELINE_A_BUDGET_CHARS == 1_000_000


def test_baseline_a_uses_full_corpus_without_truncation() -> None:
    from research_os.benchmark.baselines import (
        build_baseline_a_bundle,
        build_baseline_a_prompt,
    )

    task = _load_task()
    messages, audit = build_baseline_a_bundle(task)

    assert audit["variant"] == "baseline_a"
    assert audit["truncated_sources"] == []

    per_source = {entry["source_key"]: entry for entry in audit["per_source"]}
    corpus_chars = 0
    for spec in task.sources:
        body = _normalized_body(task, spec)
        corpus_chars += len(body)
        entry = per_source[spec.key]
        assert entry["chars"] == len(body), f"{spec.key}: chars != normalized body length"
        assert entry["truncated"] is False

    assert audit["corpus_chars"] == corpus_chars
    assert audit["total_chars"] >= corpus_chars * 0.99

    user = _user_content(messages)
    prompt_user = _user_content(build_baseline_a_prompt(task))
    for spec in task.sources:
        body = _normalized_body(task, spec)
        assert body[-120:] in user, f"{spec.key}: tail 120 chars missing from bundle prompt"
        assert body[-120:] in prompt_user, f"{spec.key}: tail 120 chars missing from a_prompt"


def test_baseline_a_budget_caps_total_and_records_truncated_sources() -> None:
    from research_os.benchmark.baselines import build_baseline_a_bundle

    task = _load_task()
    _, audit = build_baseline_a_bundle(task, max_chars=3000)

    assert audit["budget_chars"] == 3000
    assert audit["total_chars"] <= 3000
    assert audit["truncated_sources"], "a capped budget must list truncated source keys"
    allowed = {spec.key for spec in task.sources}
    assert set(audit["truncated_sources"]) <= allowed


def test_baseline_a_is_not_capped_at_1200_chars_per_source() -> None:
    from research_os.benchmark.baselines import build_baseline_a_bundle

    task = _load_task()
    _, audit = build_baseline_a_bundle(task)

    assert any(entry["chars"] > 1200 for entry in audit["per_source"])


# --------------------------------------------------------------------------- #
# Baseline B: chunk retrieval, independent of the extractive RAG control
# --------------------------------------------------------------------------- #


def test_baseline_b_retrieves_chunks_and_ignores_rag_control(monkeypatch) -> None:
    from research_os.benchmark.baselines import (
        build_baseline_b_bundle,
        build_baseline_b_prompt,
    )

    task = _load_task()

    def _raiser(*args, **kwargs) -> None:
        raise AssertionError("Baseline B must not call build_rag_control")

    monkeypatch.setattr("research_os.benchmark.controls.build_rag_control", _raiser)

    messages, audit = build_baseline_b_bundle(task)

    assert audit["variant"] == "baseline_b"
    assert len(audit["retrieved"]) <= 12

    bodies = {spec.key: _normalized_body(task, spec) for spec in task.sources}
    source_keys = set(bodies)

    for entry in audit["retrieved"]:
        chunk_id = entry["chunk_id"]
        source_key = entry["source_key"]
        assert source_key in source_keys
        assert re.match(rf"^chk_{re.escape(source_key)}_\d+$", chunk_id), chunk_id
        body = bodies[source_key]
        start, end = entry["char_start"], entry["char_end"]
        assert 0 <= start < end <= len(body)
        chunk_text = body[start:end]
        assert len(chunk_text) == end - start

    assert {entry["source_key"] for entry in audit["retrieved"]} == source_keys
    assert audit["total_chunks"] >= len(audit["retrieved"])

    # The prompt builder must also stay independent of the extractive control.
    prompt = build_baseline_b_prompt(task)
    assert isinstance(prompt, list)
    assert prompt[0]["role"] == "system"
    assert prompt[1]["role"] == "user"


def test_baseline_b_prompt_contains_retrieved_chunk_text() -> None:
    from research_os.benchmark.baselines import build_baseline_b_bundle

    task = _load_task()
    messages, audit = build_baseline_b_bundle(task)

    first = audit["retrieved"][0]
    body = _normalized_body(task, task.source(first["source_key"]))
    chunk_text = body[first["char_start"] : first["char_end"]]
    head = chunk_text[:80]

    assert head in _user_content(messages)

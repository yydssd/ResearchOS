"""The five seed tasks must be checkable against the real local corpus.

This test is skipped when `data/` is absent (it is gitignored by design). When
the corpus is present, every `must_match` has to be a literal substring after the
same normalization the scorer uses; a seed fact that a human wrote from memory
must fail here rather than quietly lower the benchmark's coverage number.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from research_os.benchmark.metrics import normalize_match_text
from research_os.benchmark.tasks import REPO_ROOT, corpus_issues, load_tasks
from research_os.documents.loader import load_document

TASK_DIR = REPO_ROOT / "benchmarks" / "tasks"
CORE_TASK_IDS = {"aioir_001", "aioir_002", "aioir_003", "aioir_004", "aioir_005"}


def _tasks():
    tasks = [task for task in load_tasks(TASK_DIR) if task.id in CORE_TASK_IDS]
    issues = [issue for task in tasks for issue in corpus_issues(task, root=REPO_ROOT)]
    if issues:
        pytest.skip(f"benchmark corpus absent: {issues[0].path}")
    return tasks


def test_every_core_task_has_three_facts_and_scope_issues() -> None:
    """The task contract, not the corpus — must run on a fresh clone too."""
    tasks = [task for task in load_tasks(TASK_DIR) if task.id in CORE_TASK_IDS]
    assert len(tasks) == 5
    for task in tasks:
        assert len(task.critical_facts) == 3
        assert task.expected_scope_issues, f"{task.id}: §22 expects scope issues"
        assert task.required_source_keys


def test_every_benchmark_source_is_hash_pinned() -> None:
    """A path alone is not a corpus: another machine must be able to verify it."""
    tasks = load_tasks(TASK_DIR)
    assert tasks
    for task in tasks:
        for spec in task.sources:
            assert spec.sha256, f"{task.id}/{spec.key}: no sha256"


def test_the_same_file_carries_one_hash_across_tasks() -> None:
    hashes: dict[str, str] = {}
    for task in load_tasks(TASK_DIR):
        for spec in task.sources:
            seen = hashes.setdefault(spec.path, spec.sha256)
            assert seen == spec.sha256, f"{spec.path} is pinned to two different files"


def test_all_critical_facts_exist_in_named_corpus() -> None:
    tasks = _tasks()
    cache: dict[str, str] = {}
    for task in tasks:
        for fact in task.critical_facts:
            spec = task.source(fact.source_key)
            path = spec.resolved(REPO_ROOT)
            key = str(path)
            if key not in cache:
                pages = load_document(path, spec.source_type or "auto")
                cache[key] = normalize_match_text(" ".join(page.text for page in pages))
            body = cache[key]
            missing = [
                phrase
                for phrase in fact.must_match
                if normalize_match_text(phrase) not in body
            ]
            assert not missing, f"{task.id}/{fact.id}: missing phrases {missing}"

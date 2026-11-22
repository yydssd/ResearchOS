"""Benchmark task-file validation (P8 plan §2.1)."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from research_os.benchmark.tasks import (
    REPO_ROOT,
    BenchmarkTask,
    CriticalFact,
    SourceSpec,
    load_task,
    load_tasks,
    source_matches,
)

_LOOSE_NUMBER_TOKEN = re.compile(r"^\d+(?:\.\d+)?$")


def _write_task(tmp_path: Path, **overrides) -> tuple[Path, Path]:
    corpus = tmp_path / "corpus.md"
    corpus.write_text("# Paper\n\nWe report 0.44 dB on SIDD.\n", encoding="utf-8")
    digest = hashlib.sha256(corpus.read_bytes()).hexdigest()
    data = {
        "id": "tiny_001",
        "question": "Does the method improve SIDD?",
        "sources": [
            {
                "key": "paper",
                "title": "A Paper",
                "path": str(corpus),
                "sha256": digest,
            }
        ],
        "required_source_keys": ["paper"],
        "critical_facts": [
            {
                "id": "cf1",
                "statement": "0.44 dB on SIDD",
                "source_key": "paper",
                "must_match": ["0.44 dB", "SIDD"],
            }
        ],
        "forbidden_claims": [],
        "expected_contradictions": [],
    }
    data.update(overrides)
    task_path = tmp_path / "task.json"
    task_path.write_text(json.dumps(data), encoding="utf-8")
    return task_path, corpus


def test_load_task_accepts_valid_file(tmp_path: Path) -> None:
    task_path, _ = _write_task(tmp_path)
    task = load_task(task_path, check_corpus=True)
    assert task.id == "tiny_001"
    assert task.source("paper").title == "A Paper"


def test_load_task_rejects_unknown_required_key(tmp_path: Path) -> None:
    task_path, _ = _write_task(tmp_path, required_source_keys=["missing"])
    with pytest.raises(ValueError, match="required source key"):
        load_task(task_path)


def test_load_task_rejects_duplicate_source_key(tmp_path: Path) -> None:
    task_path, _ = _write_task(tmp_path)
    data = json.loads(task_path.read_text(encoding="utf-8"))
    data["sources"].append(dict(data["sources"][0]))
    task_path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate source key"):
        load_task(task_path)


def test_load_task_rejects_unknown_fact_source(tmp_path: Path) -> None:
    task_path, _ = _write_task(tmp_path)
    data = json.loads(task_path.read_text(encoding="utf-8"))
    data["critical_facts"][0]["source_key"] = "missing"
    task_path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="unknown source"):
        load_task(task_path)


def test_corpus_sha256_mismatch(tmp_path: Path) -> None:
    task_path, _ = _write_task(tmp_path, sources=[
        {"key": "paper", "title": "A Paper", "path": str(tmp_path / "corpus.md"), "sha256": "0" * 64}
    ])
    with pytest.raises(ValueError, match="sha256 mismatch"):
        load_task(task_path, check_corpus=True)


def test_corpus_missing(tmp_path: Path) -> None:
    task_path, _ = _write_task(tmp_path, sources=[
        {"key": "paper", "title": "A Paper", "path": str(tmp_path / "absent.md")}
    ])
    with pytest.raises(ValueError, match="missing"):
        load_task(task_path, check_corpus=True)


def test_source_matches_arxiv_and_title() -> None:
    spec = SourceSpec(key="p", title="Any Image Restoration", path="x", arxiv_id="2504.14249")
    assert source_matches(spec, SimpleNamespace(title="different", arxiv_id="2504.14249")) is True
    assert source_matches(spec, SimpleNamespace(title="Any Image Restoration", arxiv_id=None)) is True
    assert source_matches(spec, SimpleNamespace(title="Other", arxiv_id=None)) is False


def test_source_matches_identifier_conflict_beats_similar_title() -> None:
    spec = SourceSpec(key="p", title="Same Title", path="x", doi="10.1/a")
    version = SimpleNamespace(title="Same Title", doi="10.1/b", arxiv_id=None)
    assert source_matches(spec, version) is False


def test_task_source_lookup_raises() -> None:
    task = BenchmarkTask(
        id="t",
        question="Does it work?",
        sources=[SourceSpec(key="p", title="P", path="x")],
        critical_facts=[CriticalFact(id="f", statement="s", source_key="p", must_match=["x"])],
    )
    with pytest.raises(KeyError):
        task.source("nope")


def test_load_tasks_rejects_duplicate_task_id_across_files(tmp_path: Path) -> None:
    task_path, _ = _write_task(tmp_path)
    directory = tmp_path / "tasks"
    directory.mkdir()
    body = task_path.read_text(encoding="utf-8")
    (directory / "first.json").write_text(body, encoding="utf-8")
    (directory / "second.json").write_text(body, encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate task id"):
        load_tasks(directory)


def test_task_question_too_short() -> None:
    with pytest.raises(ValidationError):
        BenchmarkTask(
            id="t",
            question="ab",
            sources=[SourceSpec(key="p", title="P", path="x")],
            critical_facts=[],
        )


def test_task_rejects_duplicate_fact_id() -> None:
    with pytest.raises(ValueError, match="duplicate critical-fact id"):
        BenchmarkTask(
            id="t",
            question="Does it work?",
            sources=[SourceSpec(key="p", title="P", path="x")],
            critical_facts=[
                CriticalFact(id="f", statement="s", source_key="p", must_match=["x"]),
                CriticalFact(id="f", statement="s2", source_key="p", must_match=["y"]),
            ],
        )


# --------------------------------------------------------------------------- #
# P3c T1: loose_match schema, validation and corpus anchor checks.
# --------------------------------------------------------------------------- #


def test_real_tasks_all_facts_declare_loose_match() -> None:
    from research_os.benchmark.tasks import LooseMatch  # noqa: F401

    core_task_ids = {"aioir_001", "aioir_002", "aioir_003", "aioir_004", "aioir_005"}
    tasks = [
        task
        for task in load_tasks(REPO_ROOT / "benchmarks" / "tasks")
        if task.id in core_task_ids
    ]
    assert len(tasks) == 5
    facts = [fact for task in tasks for fact in task.critical_facts]
    assert len(facts) == 15
    for task in tasks:
        for fact in task.critical_facts:
            assert fact.loose_match is not None, f"{task.id}/{fact.id} missing loose_match"
            assert (
                fact.loose_match.numbers or fact.loose_match.any_of
            ), f"{task.id}/{fact.id} loose_match spec is empty"
            for number in fact.loose_match.numbers:
                assert _LOOSE_NUMBER_TOKEN.fullmatch(
                    number
                ), f"{task.id}/{fact.id}: bad number token {number!r}"


def test_loose_match_rejects_numbers_carrying_units_or_empty_string() -> None:
    from research_os.benchmark.tasks import LooseMatch

    for bad in ("24.75 dB", "84%", "0.30 dB", ""):
        with pytest.raises(ValidationError):
            CriticalFact(
                id="cf1",
                statement="s",
                source_key="p",
                must_match=["x"],
                loose_match=LooseMatch(numbers=[bad], any_of=["PSNR"]),
            )


def test_loose_match_rejects_spec_without_numbers_or_anchors() -> None:
    from research_os.benchmark.tasks import LooseMatch

    with pytest.raises(ValidationError):
        CriticalFact(
            id="cf1",
            statement="s",
            source_key="p",
            must_match=["x"],
            loose_match=LooseMatch(numbers=[], any_of=[]),
        )


def test_loose_match_issues_empty_for_real_tasks() -> None:
    from research_os.benchmark.metrics import loose_match_issues

    tasks = load_tasks(REPO_ROOT / "benchmarks" / "tasks")
    for task in tasks:
        assert loose_match_issues(task) == [], f"{task.id}: {loose_match_issues(task)}"


def test_fact_without_loose_match_still_loads_for_backward_compat(tmp_path: Path) -> None:
    task_path, _ = _write_task(tmp_path)
    task = load_task(task_path)
    assert task.critical_facts[0].loose_match is None

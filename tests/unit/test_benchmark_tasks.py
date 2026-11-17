"""Benchmark task-file validation (P8 plan §2.1)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from research_os.benchmark.tasks import (
    BenchmarkTask,
    CriticalFact,
    SourceSpec,
    load_task,
    source_matches,
)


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

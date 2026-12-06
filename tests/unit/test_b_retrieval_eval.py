"""Red tests for the Baseline B chunk-retrieval relevance evaluator (P6).

These pin the frozen contract for ``scripts/eval_baseline_b_retrieval.py``:

- retrieval-layer metric only; no LLM / network calls;
- per-task fact chunk hit rate and source coverage at k = 6, 12, 24;
- a fact hits only when one single chunk contains every ``must_match`` string
  (case-insensitive, whitespace-normalized); cross-chunk concatenation does not
  count;
- deterministic, tasks ordered by ``task_id``;
- must not reuse the evidence-sentence RAG control.

The evaluator script does not exist yet, so every test here is expected to
fail as a true red until P8 implements the script. This test file must not
change ``src/`` or ``scripts/``.
"""

from __future__ import annotations

import functools
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from research_os.benchmark.tasks import corpus_issues, load_tasks

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "scripts" / "eval_baseline_b_retrieval.py"
TASKS_DIR = REPO_ROOT / "benchmarks" / "tasks"
DEFAULT_KS = (6, 12, 24)
CORE_TASK_IDS = {"aioir_001", "aioir_002", "aioir_003", "aioir_004", "aioir_005"}
NOTE_MARKER = "not the Baseline B report score"


@pytest.fixture(scope="module", autouse=True)
def _require_corpus():
    """The evaluator parses the gitignored corpus; skip on a fresh clone."""
    tasks = [task for task in load_tasks(TASKS_DIR) if task.id in CORE_TASK_IDS]
    issues = [issue for task in tasks for issue in corpus_issues(task, root=REPO_ROOT)]
    if issues:
        pytest.skip(f"benchmark corpus absent: {issues[0].path}")


@functools.lru_cache(maxsize=1)
def _load_module():
    """Load the evaluator script by file location, as the T1 contract requires."""
    spec = importlib.util.spec_from_file_location("eval_baseline_b_retrieval", SCRIPT)
    assert spec is not None, f"evaluator script not found: {SCRIPT}"
    assert spec.loader is not None, f"no loader for {SCRIPT}"
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _task_payload(task_id: str) -> dict:
    return json.loads((TASKS_DIR / f"{task_id}.json").read_text(encoding="utf-8"))


def test_t1_module_imports_and_exposes_evaluate():
    """T1: the script is importable from its path and exposes ``evaluate``."""
    spec = importlib.util.spec_from_file_location("eval_baseline_b_retrieval", SCRIPT)
    assert spec is not None, f"script not found: {SCRIPT}"
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None, f"no loader for {SCRIPT}"
    spec.loader.exec_module(module)
    assert callable(getattr(module, "evaluate", None))


def test_t2_five_tasks_three_facts_each_and_fifteen_total():
    """T2: the original five P8 tasks have ``facts == 3`` and 15 facts total."""
    module = _load_module()
    report = module.evaluate(str(TASKS_DIR), task_ids=CORE_TASK_IDS)

    assert report["ks"] == list(DEFAULT_KS)
    tasks = report["tasks"]

    on_disk = sorted(
        path.stem for path in TASKS_DIR.glob("*.json") if path.stem in CORE_TASK_IDS
    )
    assert len(tasks) == len(on_disk) == 5
    assert list(tasks.keys()) == sorted(tasks.keys()) == on_disk

    for task_id, block in tasks.items():
        assert block["facts"] == 3
        payload = _task_payload(task_id)
        assert len(payload["critical_facts"]) == 3

    totals = report["totals"]
    assert totals["facts"] == 15


def test_t3_hit_rates_in_range_and_monotonic_non_decreasing():
    """T3: rates within [0, 1]; larger k never lowers the hit rate."""
    module = _load_module()
    report = module.evaluate(str(TASKS_DIR))
    ks = report["ks"]

    def _check(block: dict, denominator: int) -> None:
        hits = block["hits"]
        rates = block["fact_chunk_hit_rate"]
        rate_values = [rates[str(k)] for k in ks]
        assert all(0.0 <= value <= 1.0 for value in rate_values)
        assert rate_values[0] <= rate_values[1] <= rate_values[2]
        for k in ks:
            assert 0 <= hits[str(k)] <= denominator
            assert rates[str(k)] == pytest.approx(hits[str(k)] / denominator)

    for block in report["tasks"].values():
        _check(block, block["facts"])
    _check(report["totals"], report["totals"]["facts"])


def test_t4_source_coverage_within_required_source_keys():
    """T4: coverage per task never exceeds its ``required_source_keys`` count."""
    module = _load_module()
    report = module.evaluate(str(TASKS_DIR))

    for task_id, block in report["tasks"].items():
        required = _task_payload(task_id)["required_source_keys"]
        limit = len(required)
        for k in report["ks"]:
            coverage = block["source_coverage"][str(k)]
            assert 0 <= coverage <= limit


def test_t5_two_runs_are_fully_deterministic():
    """T5: repeated ``evaluate`` calls return an equal dict."""
    module = _load_module()
    first = module.evaluate(str(TASKS_DIR))
    second = module.evaluate(str(TASKS_DIR))
    assert first == second


def test_t6_cli_writes_json_report_with_totals_and_note(tmp_path):
    """T6: ``--tasks <dir> --out <json>`` exits 0 and writes the report."""
    task_dir = tmp_path / "tasks"
    task_dir.mkdir()
    shutil.copy(TASKS_DIR / "aioir_001.json", task_dir / "aioir_001.json")
    out_file = tmp_path / "report.json"
    proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--tasks",
            str(task_dir),
            "--out",
            str(out_file),
        ],
        capture_output=True,
        text=True,
        cwd=str(REPO_ROOT),
    )
    assert proc.returncode == 0, f"stdout={proc.stdout}\nstderr={proc.stderr}"
    payload = json.loads(out_file.read_text(encoding="utf-8"))

    assert payload["totals"]["facts"] == 3
    assert "totals" in payload
    assert "note" in payload
    assert NOTE_MARKER in payload["note"]


def test_t7_script_does_not_reuse_rag_control():
    """T7: the Baseline B evaluator must not import the evidence-sentence control."""
    assert SCRIPT.exists(), f"script not found: {SCRIPT}"
    text = SCRIPT.read_text(encoding="utf-8")
    assert "build_rag_control" not in text
    assert "research_os.benchmark.controls" not in text


def test_t8_hit_requires_all_phrases_in_one_chunk():
    """T8: a fact hits only when every ``must_match`` phrase co-occurs in one chunk."""
    from types import SimpleNamespace

    module = _load_module()
    source = "src"
    fact = SimpleNamespace(source_key=source, must_match=["alpha", "beta"])

    cross_chunk = [
        {"source_key": source, "text": "alpha only"},
        {"source_key": source, "text": "beta only"},
    ]
    assert module._fact_hits(fact, cross_chunk) is False, (
        "all phrases must co-occur in one chunk; phrases split across chunks do not count"
    )

    single_chunk = [{"source_key": source, "text": "alpha ... beta"}]
    assert module._fact_hits(fact, single_chunk) is True, (
        "all phrases must co-occur in one chunk; phrase order does not matter"
    )

    reversed_chunk = [{"source_key": source, "text": "beta and alpha together"}]
    assert module._fact_hits(fact, reversed_chunk) is True, (
        "all phrases must co-occur in one chunk; phrase order does not matter"
    )

    partial_chunk = [{"source_key": source, "text": "alpha only"}]
    assert module._fact_hits(fact, partial_chunk) is False, (
        "all phrases must co-occur in one chunk; matching any single phrase is not enough"
    )

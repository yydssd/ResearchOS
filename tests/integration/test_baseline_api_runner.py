"""Red cases for the Baseline A/B API runner and CLI (P8).

The runner talks to an OpenAI-compatible endpoint through an injected
`httpx` transport; these cases use `httpx.MockTransport` and never touch the
network. Contract:
- no credential -> NOT_MEASURED, no request is sent;
- one failed task/variant -> RUN_FAILED, the rest keep running;
- every report lands under `out/<variant>/<task_id>.json`, the summary under
  `out/scorecards.json`, and no file may contain the api_key literal;
- the CLI reads the key only from the environment and exits 3 without one.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import httpx
import pytest

from research_os.benchmark.metrics import normalize_match_text
from research_os.benchmark.tasks import REPO_ROOT, BenchmarkTask, corpus_issues, load_tasks
from research_os.documents.loader import load_document

FAKE_KEY = "sk-test-SECRET"


def _tasks() -> list[BenchmarkTask]:
    all_tasks = load_tasks(REPO_ROOT / "benchmarks" / "tasks")
    clean = [task for task in all_tasks if not corpus_issues(task, root=REPO_ROOT)]
    if len(clean) < 2:
        pytest.skip("benchmark corpus absent; cannot build real quotes")
    return clean[:2]


def _corpus_bodies(tasks: list[BenchmarkTask]) -> dict[str, str]:
    bodies: dict[str, str] = {}
    for task in tasks:
        for spec in task.sources:
            pages = load_document(spec.resolved(REPO_ROOT), spec.source_type or "auto")
            bodies[spec.key] = normalize_match_text(" ".join(page.text for page in pages))
    return bodies


def _openai_response(bodies: dict[str, str], request: httpx.Request, *, one_claim: bool = False) -> httpx.Response:
    raw = request.content.decode("utf-8", "ignore")
    keys = [key for key in bodies if re.search(rf"\[{re.escape(key)}\]", raw)]
    key = keys[0] if keys else next(iter(bodies))
    body = bodies[key]
    quote = body[len(body) // 2 : len(body) // 2 + 40]
    claims = [
        {"text": "A supported finding about the supplied source material.", "source_key": key, "quote": quote},
        {"text": "Another supported finding drawn from the same source.", "source_key": key, "quote": quote},
    ]
    if one_claim:
        claims = claims[:1]
    content = json.dumps({"claims": claims})
    return httpx.Response(
        200,
        json={"choices": [{"message": {"content": content}}], "usage": {"prompt_tokens": 10, "completion_tokens": 10}},
    )


def _handler(bodies: dict[str, str], mode: str, called: list[bool] | None = None):
    def handler(request: httpx.Request) -> httpx.Response:
        if called is not None:
            called.append(True)
        if mode == "http_500":
            return httpx.Response(500, json={"error": "boom"})
        if mode == "non_json":
            return httpx.Response(200, content="not json", headers={"content-type": "text/plain"})
        if mode == "schema_one_claim":
            return _openai_response(bodies, request, one_claim=True)
        return _openai_response(bodies, request)

    return handler


def _scorecard(entry: dict) -> dict:
    assert {"task_id", "variant", "scorecard"} <= set(entry)
    return entry["scorecard"]


def test_batch_happy_path_writes_reports_without_key_leak(tmp_path: Path) -> None:
    from research_os.benchmark.baseline_runner import run_baseline_batch

    tasks = _tasks()
    bodies = _corpus_bodies(tasks)
    out = tmp_path / "reports"
    transport = httpx.MockTransport(_handler(bodies, "ok"))

    entries = run_baseline_batch(
        tasks,
        ["baseline_a", "baseline_b"],
        out=out,
        model="test-model",
        base_url="https://example.invalid",
        api_key=FAKE_KEY,
        transport=transport,
    )

    assert len(entries) == len(tasks) * 2
    for entry in entries:
        card = _scorecard(entry)
        assert card["status"] == "MEASURED"
        assert {"task_id", "variant", "mode", "status", "metrics", "cost", "notes"} <= set(card)

    report_files = [path for path in out.rglob("*.json") if path.name != "scorecards.json"]
    assert len(report_files) == len(tasks) * 2
    assert (out / "scorecards.json").exists()

    for path in out.rglob("*"):
        if path.is_file():
            text = path.read_text(encoding="utf-8", errors="ignore")
            assert FAKE_KEY not in text, f"api_key literal leaked into {path}"


def test_no_credential_skips_model_and_marks_not_measured(tmp_path: Path) -> None:
    from research_os.benchmark.baseline_runner import run_baseline_batch

    tasks = _tasks()
    called: list[bool] = []
    transport = httpx.MockTransport(_handler({}, "ok", called=called))

    entries = run_baseline_batch(
        tasks,
        ["baseline_a"],
        out=tmp_path / "reports",
        model="test-model",
        base_url="https://example.invalid",
        api_key=None,
        transport=transport,
    )

    assert entries
    for entry in entries:
        card = _scorecard(entry)
        assert card["status"] == "NOT_MEASURED"
        assert any("no credential" in note for note in card["notes"])
    assert called == [], "no-credential run must not send any request"


def test_http_500_fails_one_entry_keeps_the_other(tmp_path: Path) -> None:
    from research_os.benchmark.baseline_runner import run_baseline_batch

    tasks = _tasks()
    bodies = _corpus_bodies(tasks)
    state = {"calls": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        state["calls"] += 1
        if state["calls"] == 1:
            return httpx.Response(500, json={"error": "boom"})
        return _openai_response(bodies, request)

    entries = run_baseline_batch(
        tasks,
        ["baseline_a"],
        out=tmp_path / "reports",
        model="test-model",
        base_url="https://example.invalid",
        api_key=FAKE_KEY,
        transport=httpx.MockTransport(handler),
    )

    failed = [entry for entry in entries if _scorecard(entry)["status"] == "RUN_FAILED"]
    ok = [entry for entry in entries if _scorecard(entry)["status"] == "MEASURED"]
    assert len(failed) == 1
    assert len(ok) == 1
    note = " ".join(_scorecard(failed[0])["notes"])
    assert "500" in note


def test_non_json_response_is_run_failed(tmp_path: Path) -> None:
    from research_os.benchmark.baseline_runner import run_baseline_batch

    tasks = _tasks()
    bodies = _corpus_bodies(tasks)
    transport = httpx.MockTransport(_handler(bodies, "non_json"))

    entries = run_baseline_batch(
        tasks,
        ["baseline_a"],
        out=tmp_path / "reports",
        model="test-model",
        base_url="https://example.invalid",
        api_key=FAKE_KEY,
        transport=transport,
    )

    assert entries
    for entry in entries:
        assert _scorecard(entry)["status"] == "RUN_FAILED"
        assert _scorecard(entry)["notes"]


def test_schema_invalid_one_claim_is_run_failed(tmp_path: Path) -> None:
    from research_os.benchmark.baseline_runner import run_baseline_batch

    tasks = _tasks()
    bodies = _corpus_bodies(tasks)
    transport = httpx.MockTransport(_handler(bodies, "schema_one_claim"))

    entries = run_baseline_batch(
        tasks,
        ["baseline_a"],
        out=tmp_path / "reports",
        model="test-model",
        base_url="https://example.invalid",
        api_key=FAKE_KEY,
        transport=transport,
    )

    assert entries
    for entry in entries:
        assert _scorecard(entry)["status"] == "RUN_FAILED"


def test_cli_without_key_exits_3_and_writes_not_measured_summary(tmp_path: Path) -> None:
    env = {
        key: value
        for key, value in os.environ.items()
        if key not in ("RESEARCHOS_LLM_API_KEY", "DEEPSEEK_API_KEY")
    }
    out = tmp_path / "reports"
    script = REPO_ROOT / "scripts" / "run_baseline_api.py"

    proc = subprocess.run(
        [sys.executable, str(script), "--out", str(out)],
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )

    assert proc.returncode == 3, proc.stdout + proc.stderr
    assert "NO_CREDENTIAL" in proc.stdout

    summary = json.loads((out / "scorecards.json").read_text(encoding="utf-8"))
    results = summary["results"]
    assert results
    for entry in results:
        assert entry["status"] == "NOT_MEASURED"
        card = entry.get("scorecard")
        if card is not None:
            assert card["status"] == "NOT_MEASURED"

def test_each_call_records_its_tokens_and_wall_time(tmp_path: Path) -> None:
    """The panel compares answer quality; section 36 also asks what each arm
    cost. A provider that reports usage must land in the scorecard cost, and a
    provider that omits it must not be given a guessed token count."""
    from research_os.benchmark.baseline_runner import run_baseline_batch

    tasks = _tasks()
    bodies = _corpus_bodies(tasks)
    transport = httpx.MockTransport(_handler(bodies, "ok"))

    entries = run_baseline_batch(
        tasks[:1],
        ["baseline_a"],
        out=tmp_path / "reports",
        model="test-model",
        base_url="https://example.invalid",
        api_key=FAKE_KEY,
        transport=transport,
    )

    cost = _scorecard(entries[0])["cost"]
    assert cost["prompt_tokens"] == 10
    assert cost["completion_tokens"] == 10
    assert cost["elapsed_ms"] >= 0
    assert cost["model"] == "test-model"

    summary = json.loads((tmp_path / "reports" / "scorecards.json").read_text(encoding="utf-8"))
    assert summary["totals"]["calls"] == 1
    assert summary["totals"]["prompt_tokens"] == 10


def test_multirun_merge_keeps_the_totals_block() -> None:
    """`--runs 3` writes its own merged scorecards.json; a merge that dropped
    `totals` would report a cost table with an empty denominator."""
    from research_os.benchmark.baseline_runner import summarize_totals

    entries = [
        {"scorecard": {"cost": {"prompt_tokens": 7, "completion_tokens": 2, "elapsed_ms": 100}}},
        {"scorecard": {"cost": {"prompt_tokens": 5, "completion_tokens": 3, "elapsed_ms": 250}}},
        {"scorecard": {"cost": None}},
    ]

    assert summarize_totals(entries) == {
        "calls": 3,
        "prompt_tokens": 12,
        "completion_tokens": 5,
        "elapsed_ms": 350,
    }

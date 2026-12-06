"""Offline regression tests for the ``--max-claims`` passthrough in
``scripts/render_p8_reports.py``.

Discipline
----------
* 0 API: no provider key is read, no model call, no network; only local
  ``bench.db`` / task corpus inputs are opened.
* Re-rendered reports go to pytest's ``tmp_path`` (inside the ignored
  ``.pytest_tmp`` dir, outside ``docs/evaluation/p3c_heldout/``). The preserved
  corpus under ``corpus/`` is read only.
* Golden hashes come from ``corpus/manifest.json``; no synthetic expectations
  are invented.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
from conftest import require_artifacts  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "scripts" / "render_p8_reports.py"
CORPUS_DIR = REPO_ROOT / "docs" / "evaluation" / "p3c_heldout" / "corpus"
MANIFEST = CORPUS_DIR / "manifest.json"
TASKS_DIR = REPO_ROOT / "benchmarks" / "tasks"

FINDING_LINE = re.compile(r"^(\d+)\. ", re.MULTILINE)
STATED_COUNT = re.compile(r"states (\d+) eligible claim")

# Runs whose ledger pool is large enough to exercise a 25-claim render
# (per manifest / inventory: 182 and 243 ledger claims respectively).
REGRESSION_RUNS = [
    "run_06f37fb4ef51",  # bench-p8-round2, aioir_002, ledger 182
    "run_07a02126c1ae",  # bench-p8-round2, aioir_001, ledger 217
    "run_0ef4872760a6",  # round3/final-a, aioir_003, ledger 243
]
LARGE_POOL_RUNS = ["run_06f37fb4ef51", "run_0ef4872760a6"]


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture(scope="module")
def manifest() -> dict:
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def _run_by_id(manifest: dict, run_id: str) -> dict:
    return next(r for r in manifest["runs"] if r["run_id"] == run_id)


def _render(run: dict, out_dir: Path, *, max_claims: int | None) -> subprocess.CompletedProcess:
    """Run the renderer for one manifest run into ``out_dir`` (filtered scorecard)."""
    db_dir = REPO_ROOT / run["db"]
    require_artifacts(db_dir)
    task_id = run["tasks"][0]
    card = json.loads((db_dir / "scorecard.json").read_text(encoding="utf-8"))
    card["results"] = [
        row
        for row in card["results"]
        if row.get("task_id") == task_id and row.get("run_id") == run["run_id"]
    ]
    out_dir.mkdir(parents=True, exist_ok=True)
    card_path = out_dir / "scorecard.json"
    card_path.write_text(
        json.dumps(card, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    cmd = [
        sys.executable,
        str(SCRIPT),
        "--db",
        str(db_dir / "bench.db"),
        "--tasks",
        str(TASKS_DIR),
        "--scorecard",
        str(card_path),
        "--out",
        str(out_dir / "out"),
    ]
    if max_claims is not None:
        cmd += ["--max-claims", str(max_claims)]

    env = dict(os.environ)
    env["PYTHONPATH"] = str(REPO_ROOT / "src")
    return subprocess.run(
        cmd, capture_output=True, text=True, env=env, cwd=REPO_ROOT
    )


def _rendered_summary(out_dir: Path, task_id: str) -> dict:
    return json.loads(
        (out_dir / "out" / "summary.json").read_text(encoding="utf-8")
    )[task_id]


# --- 1. invalid values are rejected (non-zero exit, clear error) -----------


@pytest.mark.parametrize("bad", ["0", "-3", "abc"])
def test_invalid_max_claims_rejected(bad: str) -> None:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(REPO_ROOT / "src")
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "--max-claims", bad],
        capture_output=True,
        text=True,
        env=env,
        cwd=REPO_ROOT,
    )
    assert proc.returncode != 0
    combined = (proc.stderr + proc.stdout).lower()
    assert "max-claims" in combined


# --- 2. default path is byte-for-byte regression against the corpus --------


@pytest.mark.xfail(
    strict=True,
    reason="Report selection became section-aware on 2026-12-04; the corpus is "
    "frozen for the P3c review and must not be regenerated to match new code.",
)
@pytest.mark.parametrize("run_id", REGRESSION_RUNS)
def test_default_render_matches_corpus_sha256(
    manifest: dict, tmp_path: Path, run_id: str
) -> None:
    run = _run_by_id(manifest, run_id)
    proc = _render(run, tmp_path / run_id, max_claims=None)
    assert proc.returncode == 0, proc.stderr

    for entry in run["files"]:
        produced = tmp_path / run_id / "out" / entry["file"]
        assert produced.exists(), entry["file"]
        assert _sha256(produced) == entry["sha256"], entry["file"]


@pytest.mark.parametrize("run_id", REGRESSION_RUNS[:1])
def test_default_render_selects_twelve_findings_after_policy_change(
    manifest: dict, tmp_path: Path, run_id: str
) -> None:
    """The frozen corpus no longer reproduces byte-for-byte, but the default
    render still has to state a bounded, numbered set of findings."""
    run = _run_by_id(manifest, run_id)
    task_id = run["tasks"][0]
    proc = _render(run, tmp_path / run_id, max_claims=None)
    assert proc.returncode == 0, proc.stderr

    rendered = (tmp_path / run_id / "out" / f"{task_id}.md").read_text(encoding="utf-8")
    findings = FINDING_LINE.findall(rendered)

    assert len(findings) == 12
    assert [int(n) for n in findings] == list(range(1, 13))
    assert int(STATED_COUNT.search(rendered).group(1)) == 12


# --- 3. --max-claims 25 raises the rendered finding count -------------------


@pytest.mark.parametrize("run_id", LARGE_POOL_RUNS)
def test_max_claims_25_renders_more_findings(
    manifest: dict, tmp_path: Path, run_id: str
) -> None:
    run = _run_by_id(manifest, run_id)
    task_id = run["tasks"][0]

    baseline = _render(run, tmp_path / f"{run_id}-default", max_claims=None)
    capped = _render(run, tmp_path / f"{run_id}-25", max_claims=25)
    assert baseline.returncode == 0, baseline.stderr
    assert capped.returncode == 0, capped.stderr

    baseline_md = (
        tmp_path / f"{run_id}-default" / "out" / f"{task_id}.md"
    ).read_text(encoding="utf-8")
    capped_md = (
        tmp_path / f"{run_id}-25" / "out" / f"{task_id}.md"
    ).read_text(encoding="utf-8")

    baseline_findings = FINDING_LINE.findall(baseline_md)
    capped_findings = FINDING_LINE.findall(capped_md)
    stated = int(STATED_COUNT.search(capped_md).group(1))

    assert len(baseline_findings) == 12
    assert len(capped_findings) == 25
    assert len(capped_findings) > len(baseline_findings)
    # Numbered findings run 1..N with no gaps, and the Summary line agrees.
    assert [int(n) for n in capped_findings] == list(range(1, 26))
    assert stated == len(capped_findings)

    summary = _rendered_summary(tmp_path / f"{run_id}-25", task_id)
    assert summary["status"] == "RENDERED"


# --- 4. deterministic: same args twice -> identical md and summary ---------


def test_render_is_deterministic(manifest: dict, tmp_path: Path) -> None:
    run = _run_by_id(manifest, LARGE_POOL_RUNS[0])
    snapshots: list[dict[str, str]] = []
    for stamp in ("a", "b"):
        proc = _render(run, tmp_path / f"det-{stamp}", max_claims=25)
        assert proc.returncode == 0, proc.stderr
        out_dir = tmp_path / f"det-{stamp}" / "out"
        snapshots.append(
            {p.name: _sha256(p) for p in sorted(out_dir.iterdir()) if p.is_file()}
        )
    assert snapshots[0] == snapshots[1]

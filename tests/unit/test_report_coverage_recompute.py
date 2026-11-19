"""P3c T3: offline report-coverage recompute script (no DB, no network)."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from research_os.benchmark.tasks import REPO_ROOT

PACKET = REPO_ROOT / "docs" / "evaluation" / "report-support-full" / "judge_A.json"
TASKS_DIR = REPO_ROOT / "benchmarks" / "tasks"

# Shared per-fact detail keys emitted by `loose_fact_details` (contract §2 / §4.1).
DETAIL_KEYS = {
    "fact_id",
    "covered",
    "matched_claim_ids",
    "numbers_required",
    "numbers_found",
    "numbers_missing",
    "any_of",
    "any_of_found",
    "source_matched",
    "reason",
}

EXPECTED_TASKS = {"aioir_001", "aioir_002", "aioir_003", "aioir_004", "aioir_005"}


def _run_recompute(packet: Path, out_dir: Path) -> int:
    from scripts import recompute_report_coverage as script

    return script.main(
        ["--packet", str(packet), "--tasks", str(TASKS_DIR), "--out", str(out_dir)]
    )


def test_recompute_writes_coverage_over_five_tasks_and_35_claims(tmp_path: Path) -> None:
    packet = tmp_path / "judge_A.json"
    shutil.copyfile(PACKET, packet)
    out_dir = tmp_path / "coverage"

    code = _run_recompute(packet, out_dir)
    assert code == 0

    data = json.loads((out_dir / "coverage.json").read_text(encoding="utf-8"))
    assert data["schema"] == "p3c-report-coverage-v1"
    assert data["totals"]["tasks"] == 5
    assert data["totals"]["claims"] == 35
    assert data["totals"]["facts"] == 15

    by_task = {task["task_id"]: task for task in data["tasks"]}
    assert set(by_task) == EXPECTED_TASKS
    assert sum(task["claim_count"] for task in data["tasks"]) == 35

    for task in data["tasks"]:
        assert len(task["facts"]) == 3
        for row in task["facts"]:
            assert DETAIL_KEYS <= set(row.keys()), (task["task_id"], row.get("fact_id"))
            assert "exact" in row
            assert "loose" in row

    assert data["totals"]["exact"]["total"] == 15
    assert data["totals"]["loose"]["total"] == 15
    assert (out_dir / "coverage.md").exists()


def test_recompute_number_token_boundary_is_not_a_loose_hit() -> None:
    from research_os.benchmark.metrics import fact_matches_loose
    from research_os.benchmark.tasks import CriticalFact, LooseMatch

    fact = CriticalFact(
        id="cf1",
        statement="A variant drops to 24.75 dB PSNR.",
        source_key="p",
        must_match=["24.75 dB"],
        loose_match=LooseMatch(numbers=["24.75"], any_of=["PSNR"]),
    )
    # 124.75 must not satisfy the 24.75 whole-number token.
    ok, details = fact_matches_loose(fact, "The PSNR reaches 124.75 dB.")
    assert ok is False
    assert details["numbers_missing"] == ["24.75"]

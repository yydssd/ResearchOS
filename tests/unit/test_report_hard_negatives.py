"""P3c T6: hard-negative candidate pack contract (read-only DB, no API)."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from research_os.benchmark.tasks import REPO_ROOT

PACKET = REPO_ROOT / "docs" / "evaluation" / "report-support-full" / "judge_A.json"
DB = REPO_ROOT / "reports" / "bench-p8-round4" / "bench.db"

ITEM_KEYS = {
    "claim_id",
    "claim_text",
    "claimed_evidence",
    "hard_negative_evidence",
    "hard_negative_evidence_id",
    "shared_terms",
    "selection_rule",
    "expected",
    "needs_adjudication",
}


def _collect_items(data: dict) -> list[dict]:
    items: list[dict] = []
    for bucket in data.get("by_task", {}).values():
        if isinstance(bucket, list):
            items.extend(bucket)
    for key in ("hard_negatives", "items", "negatives"):
        if isinstance(data.get(key), list):
            items.extend(data[key])
    return items


def test_hard_negatives_flag_adjudication_and_share_at_least_two_terms(tmp_path: Path) -> None:
    from scripts import build_report_hard_negatives as script

    packet = tmp_path / "judge_A.json"
    shutil.copyfile(PACKET, packet)
    out_file = tmp_path / "hard_negatives.json"

    code = script.main(
        ["--packet", str(packet), "--db", str(DB), "--out", str(out_file)]
    )
    assert code == 0

    data = json.loads(out_file.read_text(encoding="utf-8"))
    assert data["schema"] == "p3c-hard-negatives-v1"
    assert isinstance(data["no_candidate"], list)
    assert "stats" in data
    assert "shared_terms_min" in data["stats"]
    assert "shared_terms_max" in data["stats"]

    for item in _collect_items(data):
        assert ITEM_KEYS <= set(item.keys()), item
        assert item["needs_adjudication"] is True
        assert item["expected"] == "insufficient"
        assert len(item["shared_terms"]) >= 2
        assert item["claimed_evidence"] != item["hard_negative_evidence"]

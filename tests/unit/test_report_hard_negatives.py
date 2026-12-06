"""P3c T6: hard-negative candidate pack contract (read-only DB, no API)."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from research_os.benchmark.tasks import REPO_ROOT
from conftest import require_artifacts  # noqa: E402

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


def _run_script(tmp_path: Path) -> dict:
    from scripts import build_report_hard_negatives as script

    packet = tmp_path / "judge_A.json"
    shutil.copyfile(PACKET, packet)
    out_file = tmp_path / "hard_negatives.json"

    code = script.main(
        ["--packet", str(packet), "--db", str(DB), "--out", str(out_file)]
    )
    assert code == 0
    return json.loads(out_file.read_text(encoding="utf-8"))


def test_tokens_count_three_letter_uppercase_abbreviations() -> None:
    """v3 §10: len==3 uppercase tokens (DND/SIDD) count as content terms."""
    from scripts.build_report_hard_negatives import _tokens

    claim = _tokens("DND and SIDD denoising benchmarks")
    candidate = _tokens("DND SIDD evaluation set")
    shared = claim & candidate
    assert {"dnd", "sidd"} <= shared
    assert len(shared) >= 2
    # Lowercase three-letter tokens are still dropped.
    assert "dog" not in _tokens("the dog")


def test_hard_negatives_flag_adjudication_and_share_at_least_two_terms(
    tmp_path: Path,
) -> None:
    require_artifacts(PACKET, DB)
    data = _run_script(tmp_path)
    items = data["items"]
    assert data["schema"] == "p3c-hard-negatives-v1"
    assert isinstance(data["no_candidate"], list)
    assert "stats" in data
    assert "shared_terms_min" in data["stats"]
    assert "shared_terms_max" in data["stats"]

    for item in items:
        assert ITEM_KEYS <= set(item.keys()), item
        assert item["needs_adjudication"] is True
        assert item["expected"] == "insufficient"
        assert len(item["shared_terms"]) >= 2
        assert item["claimed_evidence"] != item["hard_negative_evidence"]


def test_real_pack_locks_zero_zero_four_zero_two_and_full_coverage(
    tmp_path: Path,
) -> None:
    """v3 §10 locks: n=35, empty no_candidate, 004:02 keeps its same-run candidate."""
    require_artifacts(PACKET, DB)
    data = _run_script(tmp_path)
    items = data["items"]

    assert data["n"] == 35
    assert len(items) == 35
    assert data["no_candidate"] == []

    by_id = {item["claim_id"]: item for item in items}
    entry = by_id["report:aioir_004:02"]
    assert entry["hard_negative_evidence_id"] == "e_1f17bc10356e"
    assert entry["hard_negative_evidence"] != entry["claimed_evidence"]



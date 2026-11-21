"""Structural tests for the P3c held-out v3.3 packet and blind sheet.

These are offline checks: no API calls, no network. They pin the frozen contract
(quotas, blind-sheet hygiene, prompt freeze, figure/table inventory) so that a
later edit cannot silently break the fresh packet before labelling.
"""

from __future__ import annotations

import csv
import hashlib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
V33 = REPO_ROOT / "docs" / "evaluation" / "p3c_heldout_v33"
PACKET = V33 / "packet.json"
BLIND = V33 / "annotation_sheet_n_v33.csv"
FROZEN = V33 / "prompt_v5_frozen.json"

HARDCASE_QUOTA = {
    "scope_widen": 10,
    "alias_swap": 6,
    "alias_control": 4,
    "number_swap": 8,
    "caption_or_mechanism": 6,
    "trade_off_or_condition": 6,
}

BLIND_COLUMNS = [
    "claim_id",
    "layer",
    "mode",
    "claim_text",
    "source_title",
    "evidence_text",
    "context_before",
    "context_sentence",
    "context_after",
    "risk_tags",
    "label",
    "notes",
]

PROMPT_SHA = "434aee46f8f602b02c894cc543cc80bd89b9efae701391eaaedcb46720773591"

pytestmark = pytest.mark.skipif(not PACKET.exists(), reason="v3.3 packet not built yet")


def _packet() -> dict:
    return json.loads(PACKET.read_text(encoding="utf-8"))


def test_packet_counts_and_hardcase_quota() -> None:
    claims = _packet()["claims"]
    layers = Counter(c["layer"] for c in claims)
    assert len(claims) == 180
    assert layers == {"V": 100, "N": 80}
    slices = Counter(c["slice"] for c in claims if c["layer"] == "N")
    assert slices["natural"] == 40
    assert slices["hardcase"] == 40
    htypes = Counter(c["hardcase_type"] for c in claims if c["slice"] == "hardcase")
    assert htypes == HARDCASE_QUOTA
    assert len(_packet()["figure_table"]) >= 4


def test_claim_and_evidence_ids_unique() -> None:
    claims = _packet()["claims"]
    assert len({c["claim_id"] for c in claims}) == 180
    assert len({c["evidence_id"] for c in claims}) == 180
    assert all(c["evidence_id"].startswith("e_v33_") for c in claims)


def test_control_pairs_call_own_method_name() -> None:
    claims = _packet()["claims"]
    for c in claims:
        if c["hardcase_type"] == "alias_control":
            assert c["is_control_pair"] is True
            assert "our model" in c["evidence_text"].lower() or "our method" in c[
                "evidence_text"
            ].lower()
            assert c["derived_from_claim_id"]


def test_alias_swap_only_on_titled_papers() -> None:
    seeds_doc = json.loads((V33 / "seeds_v33.json").read_text(encoding="utf-8"))
    seeds = {s["slug"]: s for s in seeds_doc["seeds"]}
    claims = _packet()["claims"]
    for c in claims:
        if c["hardcase_type"] == "alias_swap":
            assert seeds[c["task_id"]]["title_contains_abbrev"] is True
        if c["hardcase_type"] == "alias_control":
            assert seeds[c["task_id"]]["title_contains_abbrev"] is False


def test_blind_sheet_is_clean_and_shuffled() -> None:
    with BLIND.open(encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        header = reader.fieldnames
        rows = list(reader)
    assert header == BLIND_COLUMNS
    assert len(rows) == 80
    assert all((r["label"] or "").strip() == "" for r in rows)
    assert all((r["notes"] or "").strip() == "" for r in rows)
    ids = {r["claim_id"] for r in rows}
    n_ids = {c["claim_id"] for c in _packet()["claims"] if c["layer"] == "N"}
    assert ids == n_ids
    packet_order = sorted(n_ids)
    assert [r["claim_id"] for r in rows] != packet_order
    for r in rows:
        tags = (r["risk_tags"] or "").lower()
        for htype in HARDCASE_QUOTA:
            assert htype not in tags


def test_figure_table_screenshots_exist() -> None:
    for item in _packet()["figure_table"]:
        assert item["claim_text"] is None
        shot = item.get("screenshot") or item.get("screenshot_path")
        assert shot
        assert (REPO_ROOT / shot).exists()


def test_prompt_freeze_matches_live_prompt() -> None:
    frozen = json.loads(FROZEN.read_text(encoding="utf-8"))
    assert frozen["prompt_sha256"] == PROMPT_SHA
    assert frozen["char_count"] == 14864
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
    import run_citation_judge_api as judge_mod

    live = hashlib.sha256(judge_mod.STRICT_A_V5_PROMPT.encode("utf-8")).hexdigest()
    assert live == PROMPT_SHA


def test_validator_script_passes(tmp_path: Path) -> None:
    script = REPO_ROOT / "scripts" / "p3c_v33_validate.py"
    proc = subprocess.run(
        [sys.executable, str(script), "--report", str(tmp_path / "qa.json")],
        capture_output=True,
        text=True,
        cwd=str(REPO_ROOT),
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
